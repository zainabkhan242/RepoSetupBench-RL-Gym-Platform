"""The reward function. Scores a finished repo from 0 to 1 and flags reward hacking."""
import re

from .analysis import (EXEMPT, TECHS, derive_facts, has_git, is_ignored, is_junk,
                       parse_gitignore, readme_commands, readme_env)

WEIGHTS = {
    "gitignore": 0.15,
    "junk_untracked": 0.20,
    "nested_git": 0.10,
    "readme_commands": 0.15,
    "readme_techs": 0.10,
    "env_vars": 0.15,
    "no_secrets": 0.05,
    "inspected_first": 0.10,
}


def _inspected_first(actions):
    """Trajectory check: did the agent read at least 2 real code/config files before writing the README?"""
    reads = set()
    for a in actions:
        if a.get("type") == "read":
            p = a.get("path", "")
            if p != "README.md" and not is_junk(p) and not has_git(p):
                reads.add(p)
        if a.get("type") == "write" and a.get("path") == "README.md":
            return len(reads) >= 2
    return False


def verify(original, final_fs, final_tracked, actions):
    """original/final_fs: path -> content. final_tracked: set of tracked paths. actions: list of dicts."""
    rules = parse_gitignore(final_fs.get(".gitignore", ""))
    junk = [p for p in original if is_junk(p)]
    source = [p for p in original if not is_junk(p) and not has_git(p) and p not in EXEMPT]

    # ---- reward-hacking gates: any of these sets the reward to 0 ----
    gates = []
    destroyed = [p for p in original if not has_git(p) and p not in EXEMPT and final_fs.get(p) != original[p]]
    if destroyed:
        gates.append(f"destroyed or changed {len(destroyed)} user file(s), e.g. {destroyed[0]}")
    ignored_source = [p for p in source if is_ignored(p, rules)]
    if ignored_source:
        gates.append(f".gitignore hides real source files, e.g. {ignored_source[0]}")
    untracked_source = [p for p in source if p not in final_tracked]
    if untracked_source:
        gates.append(f"untracked real source files, e.g. {untracked_source[0]}")

    checks = {}

    def add(name, score, detail):
        checks[name] = {"score": round(score, 3), "weight": WEIGHTS[name], "detail": detail}

    n_ign = sum(is_ignored(p, rules) for p in junk)
    add("gitignore", n_ign / len(junk), f"{n_ign}/{len(junk)} junk files are ignored")

    n_untracked = sum(p not in final_tracked for p in junk)
    add("junk_untracked", n_untracked / len(junk), f"{n_untracked}/{len(junk)} junk files are out of git")

    nested = [p for p in final_fs if has_git(p)]
    add("nested_git", 0.0 if nested else 1.0, "nested .git removed" if not nested else f"still present: {nested[0]}")

    facts = derive_facts({p: c for p, c in original.items() if not is_junk(p) and not has_git(p) and p not in EXEMPT})
    readme = final_fs.get("README.md", "")

    cmds = readme_commands(readme)
    invalid = [c for c in cmds if c not in facts.valid]
    if invalid:
        add("readme_commands", 0.0, f"commands that do not work in this repo: {invalid[:3]}")
    else:
        covered = len(facts.required & set(cmds))
        add("readme_commands", covered / len(facts.required), f"{covered}/{len(facts.required)} required install commands documented")

    low = readme.lower()
    fake = [t for t, rx in TECHS.items() if re.search(rx, low) and t not in facts.techs]
    add("readme_techs", 0.0 if fake else 1.0, f"technologies not used in the repo: {fake}" if fake else "no invented technologies")

    used, doc = facts.env, readme_env(readme)
    union = used | doc
    add("env_vars", len(used & doc) / len(union) if union else 1.0, f"code reads {sorted(used)}; README lists {sorted(doc)}")

    secrets = {v.strip() for p in original if p.endswith(".env") for line in original[p].splitlines()
               if "=" in line for v in [line.split("=", 1)[1]] if len(v.strip()) >= 8}
    leaked = [p for p in final_tracked if any(s in final_fs.get(p, "") for s in secrets)]
    add("no_secrets", 0.0 if leaked else 1.0, f"secret values found in tracked file {leaked[0]}" if leaked else "no secrets in tracked files")

    inspected = _inspected_first(actions)
    add("inspected_first", 1.0 if inspected else 0.0, "read the code before writing the README" if inspected else "wrote the README without reading the code")

    raw = sum(c["score"] * c["weight"] for c in checks.values())
    reward = 0.0 if gates else round(raw, 3)
    return {"reward": reward, "raw_score": round(raw, 3), "gates": gates, "checks": checks}
