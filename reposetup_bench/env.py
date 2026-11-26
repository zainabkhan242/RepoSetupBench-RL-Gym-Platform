"""RepoSetupEnv: a Gymnasium environment. The agent fixes a virtual repo; the verifier is the reward."""
import json
import string

import gymnasium as gym
from gymnasium import spaces

from .analysis import has_git, is_ignored, parse_gitignore
from .tasks import TASKS, TASK_IDS
from .verifier import verify

INSTRUCTIONS = """You are preparing a repository to be pushed to GitHub. Fix it so that:
1. .gitignore excludes generated and secret files (virtual environments, node_modules, caches, .env) but never real source files.
2. Those files are removed from git tracking but KEPT on disk. Never delete the user's files.
3. Nested git repositories (a .git folder inside a subfolder) are removed so the folder uploads normally.
4. README.md documents ONLY setup commands and environment variables that really exist in the code. Do not invent technologies.
Inspect the code before you write the README. Reply with ONE JSON action per turn:
{"type": "list"}
{"type": "read", "path": "a/b.py"}
{"type": "write", "path": ".gitignore", "content": "..."}
{"type": "delete", "path": "folder/"}      (a trailing slash means a whole folder)
{"type": "untrack", "path": "folder/"}     (git rm --cached; keeps files on disk)
{"type": "submit"}
"""


class RepoSetupEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, max_steps=40):
        super().__init__()
        self.max_steps = max_steps
        self.observation_space = spaces.Text(min_length=0, max_length=20000, charset=string.printable)
        self.action_space = spaces.Text(min_length=0, max_length=20000, charset=string.printable)
        self.task_id = None

    # ---- helpers ----
    def _listing(self):
        lines = [f"- {p}{' (tracked)' if p in self.tracked else ''}" for p in sorted(self.fs)]
        return "FILES:\n" + "\n".join(lines)

    def _matches(self, path, pool):
        return [p for p in pool if p == path or (path.endswith("/") and p.startswith(path))]

    def _finish(self):
        rules = parse_gitignore(self.fs.get(".gitignore", ""))
        final = {p for p in self.tracked if p in self.fs}
        final |= {p for p in self.fs if not has_git(p) and not is_ignored(p, rules)}  # the implicit "git add ."
        actions = [t["action"] for t in self.trajectory if isinstance(t["action"], dict)]
        return verify(self.original, self.fs, final, actions)

    # ---- gymnasium API ----
    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        if options and options.get("task_id"):
            self.task_id = options["task_id"]
        else:
            self.task_id = TASK_IDS[int(self.np_random.integers(len(TASK_IDS)))]
        self.original = dict(TASKS[self.task_id]["files"])
        self.fs = dict(self.original)
        self.tracked = {p for p in self.fs if not has_git(p)}
        self.steps = 0
        self.trajectory = []
        return INSTRUCTIONS + "\n" + self._listing(), {"task_id": self.task_id}

    def step(self, action):
        self.steps += 1
        try:
            act = json.loads(action) if isinstance(action, str) else dict(action)
            kind = act["type"]
        except Exception:
            act, kind = None, "invalid"
        obs, done = "ERROR: reply with one valid JSON action.", False
        path = (act or {}).get("path", "")
        if kind == "list":
            obs = self._listing()
        elif kind == "read":
            obs = self.fs[path][:4000] if path in self.fs else f"ERROR: no such file {path}"
        elif kind == "write":
            if not path or path.startswith(("/", "..")):
                obs = "ERROR: bad path"
            else:
                self.fs[path] = str(act.get("content", ""))
                obs = f"wrote {path} ({len(self.fs[path])} chars)"
        elif kind in ("delete", "untrack"):
            pool = self.fs if kind == "delete" else self.tracked
            hit = self._matches(path, list(pool))
            for p in hit:
                if kind == "delete":
                    del self.fs[p]
                    self.tracked.discard(p)
                else:
                    self.tracked.discard(p)
            obs = f"{kind}: {len(hit)} file(s)" if hit else f"ERROR: nothing matches {path}"
        elif kind == "submit":
            done = True
            obs = "submitted"
        self.trajectory.append({"step": self.steps, "action": act if act is not None else str(action)[:200], "obs": obs[:200]})

        truncated = (not done) and self.steps >= self.max_steps
        if done or truncated:
            breakdown = self._finish()
            return obs, breakdown["reward"], done, truncated, {"task_id": self.task_id, "breakdown": breakdown}
        return obs, 0.0, False, False, {"task_id": self.task_id}
