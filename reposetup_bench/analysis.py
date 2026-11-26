"""Shared helpers: junk detection, .gitignore matching, and facts derived from real code."""
import fnmatch
import json
import posixpath
import re
from dataclasses import dataclass, field

JUNK_DIRS = {"venv", ".venv", "node_modules", "__pycache__"}
EXEMPT = {"README.md", ".gitignore"}  # files the agent is allowed to change


def has_git(path):
    return ".git" in path.split("/")


def is_junk(path):
    parts = path.split("/")
    return any(p in JUNK_DIRS for p in parts) or parts[-1] == ".env" or path.endswith(".pyc")


def junk_root(path):
    parts = path.split("/")
    for i, p in enumerate(parts):
        if p in JUNK_DIRS:
            return "/".join(parts[: i + 1]) + "/"
    return path


# ---------- .gitignore ----------
def parse_gitignore(text):
    rules = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        neg = line.startswith("!")
        if neg:
            line = line[1:]
        rules.append((neg, line))
    return rules


def _match(path, pat):
    parts = path.split("/")
    dir_only = pat.endswith("/")
    core = pat.rstrip("/")
    anchored = "/" in core
    core = core.lstrip("/")
    if not core:
        return False
    if anchored:
        for i in range(1, len(parts) + 1):
            if dir_only and i == len(parts):
                continue
            if fnmatch.fnmatchcase("/".join(parts[:i]), core):
                return True
        return False
    for i, comp in enumerate(parts):
        if dir_only and i == len(parts) - 1:
            continue
        if fnmatch.fnmatchcase(comp, core):
            return True
    return False


def is_ignored(path, rules):
    ignored = False
    for neg, pat in rules:
        if _match(path, pat):
            ignored = not neg
    return ignored


# ---------- facts from the real code ----------
ENV_PATTERNS = [
    r"os\.environ\.get\(\s*[\"']([A-Z0-9_]+)[\"']",
    r"os\.environ\[\s*[\"']([A-Z0-9_]+)[\"']\s*\]",
    r"os\.getenv\(\s*[\"']([A-Z0-9_]+)[\"']",
    r"process\.env\.([A-Z0-9_]+)",
    r"process\.env\[\s*[\"']([A-Z0-9_]+)[\"']\s*\]",
]

TECHS = {
    "mongodb": r"mongo", "postgresql": r"postgres|psycopg", "mysql": r"mysql", "sqlite": r"sqlite",
    "firebase": r"firebase", "redis": r"redis", "jwt": r"\bjwt\b|jsonwebtoken|json web token",
    "docker": r"docker", "graphql": r"graphql", "typescript": r"typescript", "tailwind": r"tailwind",
    "django": r"django", "flask": r"flask", "express": r"\bexpress\b", "react": r"\breact\b",
}
TECH_NAMES = {"mongodb": "MongoDB", "postgresql": "PostgreSQL", "mysql": "MySQL", "sqlite": "SQLite",
              "firebase": "Firebase", "redis": "Redis", "jwt": "JWT", "docker": "Docker",
              "graphql": "GraphQL", "typescript": "TypeScript", "tailwind": "Tailwind CSS",
              "django": "Django", "flask": "Flask", "express": "Express", "react": "React"}

_ORDER = ["pip install -r requirements.txt", "python manage.py migrate", "python manage.py runserver"]


@dataclass
class Facts:
    groups: list = field(default_factory=list)   # [(directory, [commands])]
    valid: set = field(default_factory=set)      # every command that really works in this repo
    required: set = field(default_factory=set)   # install commands a README must mention
    env: set = field(default_factory=set)        # env vars the code really reads
    techs: set = field(default_factory=set)      # technologies really present


def derive_facts(files):
    """files: dict path -> content, only real source/config files (no junk, no README)."""
    per_dir, valid, required, env = {}, set(), set(), set()
    for path, content in files.items():
        directory, base = posixpath.split(path)
        cmds = per_dir.setdefault(directory, [])
        if base == "requirements.txt":
            cmds.append("pip install -r requirements.txt")
            required.add("pip install -r requirements.txt")
        elif base == "manage.py":
            cmds += ["python manage.py migrate", "python manage.py runserver"]
            valid.add("python manage.py createsuperuser")
        elif base == "package.json":
            try:
                scripts = json.loads(content).get("scripts", {})
            except json.JSONDecodeError:
                scripts = {}
            cmds.append("npm install")
            required.add("npm install")
            if "start" in scripts:
                cmds.append("npm start")
            for name in scripts:
                valid.add(f"npm run {name}")
        elif base.endswith(".py") and "app.run(" in content:
            cmds.append(f"python {base}")
        elif base.endswith(".js") and ".listen(" in content:
            valid.add(f"node {base}")
        if base.endswith((".py", ".js")):
            for rx in ENV_PATTERNS:
                env.update(re.findall(rx, content))
    groups = []
    for directory in sorted(per_dir):
        cmds = per_dir[directory]
        if not cmds:
            continue
        ordered = list(dict.fromkeys(cmds))
        ordered.sort(key=lambda c: (_ORDER.index(c) if c in _ORDER else 50))
        if "npm install" in ordered and "npm start" in ordered:
            ordered.remove("npm install")
            ordered.insert(ordered.index("npm start"), "npm install")
        groups.append((directory, ordered))
        valid.update(ordered)
    blob = "\n".join(files.values()).lower()
    techs = {name for name, rx in TECHS.items() if re.search(rx, blob)}
    return Facts(groups, valid, required, env, techs)


# ---------- reading a README ----------
_BLOCK = re.compile(r"```([A-Za-z]*)\n(.*?)```", re.S)
_SHELL = {"bash", "sh", "shell", "console", "zsh", "powershell", "cmd", ""}
_SKIP = ("cd ", "git ", "source ", "python -m venv", "deactivate", "mkdir ", "export ", "set ",
         "venv\\", ".\\venv", "cp ", "copy ", "touch ")


def readme_commands(text):
    out = []
    for lang, body in _BLOCK.findall(text):
        if lang.lower() not in _SHELL:
            continue
        for line in body.splitlines():
            line = line.split(" #")[0].strip()
            if not line or line.startswith("#"):
                continue
            line = re.sub(r"\s+", " ", line.replace("python3", "python"))
            if line.startswith(_SKIP) or re.match(r"^[A-Z][A-Z0-9_]*=", line):
                continue
            out.append(line)
    return out


def readme_env(text):
    names = set(re.findall(r"(?m)^([A-Z][A-Z0-9_]*)=", text))
    names.update(re.findall(r"`([A-Z][A-Z0-9_]{2,})`", text))
    return names
