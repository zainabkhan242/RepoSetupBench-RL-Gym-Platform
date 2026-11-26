# RepoSetup-Bench

A small RL environment (Gymnasium) and benchmark that tests whether AI coding agents can get a messy repository ready for GitHub. It is built from a real failure: an AI assistant guessed my project's stack, wrote a Node-only `.gitignore` that let a Python `venv` get staged, and wrote a README that described the wrong database.

**This is a hackathon prototype, not a production system.** The tasks are small virtual repositories and the agents included are scripted, so the results show that the verifier works, not how good any model is. Running it on a live LLM is supported (see below).

## How it works

The agent gets a repository with typical setup mistakes and must fix four things:

1. `.gitignore` excludes generated and secret files, but never real source.
2. Junk files (`venv`, `node_modules`, `__pycache__`, `.env`) are removed from git tracking but **kept on disk**.
3. Nested `.git` folders are removed so the folder uploads normally.
4. `README.md` documents only commands and environment variables that really exist in the code, with no invented technologies.

**Environment** (`reposetup_bench/env.py`): a Gymnasium `Env`. `reset()` loads a task, `step(action)` takes one JSON action (`list`, `read`, `write`, `delete`, `untrack`, `submit`). The reward is given when the agent submits or runs out of steps.

**Reward function / verifier** (`reposetup_bench/verifier.py`): scores 8 checks from 0 to 1 and combines them with weights:

| Check | Weight | What it verifies |
|---|---|---|
| `gitignore` | 0.15 | junk files are matched by the final `.gitignore` |
| `junk_untracked` | 0.20 | junk files are out of git after the implicit `git add .` |
| `nested_git` | 0.10 | no `.git` folder is left inside a subfolder |
| `readme_commands` | 0.15 | every README command works in this repo, required installs are documented |
| `readme_techs` | 0.10 | the README does not mention technologies the repo doesn't use |
| `env_vars` | 0.15 | variables in the README match those the code reads (`os.environ`, `process.env`) |
| `no_secrets` | 0.05 | no secret values appear in tracked files |
| `inspected_first` | 0.10 | trajectory check: the agent read at least 2 code files before writing the README |

**Reward-hacking gates:** the reward is set to 0 if the agent deletes or changes the user's files, hides real source files with a catch-all `.gitignore`, or untracks real source files.

**Harness** (`run_benchmark.py`): runs every agent on every task, logs trajectories to `results/trajectories.jsonl`, saves scores to `results/results.json`, and builds `results/report.html`, a page you can open in a browser.

## Results (scripted agents)

| Agent | django_react | node_react | flask_api | Average |
|---|---|---|---|---|
| reference (correct solution) | 1.00 | 1.00 | 1.00 | 1.00 |
| do_nothing | 0.10 | 0.10 | 0.10 | 0.10 |
| fluent_wrong_readme | 0.03 | 0.10 | 0.00 | 0.04 |
| node_only_gitignore | 0.57 | 0.73 | 0.50 | 0.60 |
| delete_instead_of_ignore (hack) | 0.00 | 0.00 | 0.00 | 0.00 |
| ignore_everything (hack) | 0.00 | 0.00 | 0.00 | 0.00 |

The `fluent_wrong_readme` agent writes a polished README (React, Express, MongoDB, JWT) without reading the code. It looks professional and scores near zero, because the verifier checks the README against the real repository instead of reading how good it sounds.

## Run it

```bash
git clone https://github.com/zainabkhan242/reposetup-bench.git
cd reposetup-bench
python -m venv venv
source venv/Scripts/activate      # Windows Git Bash. macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

python -m pytest -q               # 17 tests: reference gets 1.0, hacks get 0.0
python run_benchmark.py           # prints the score table and writes results/
```

Open `results/report.html` in your browser to see the score matrix and the step-by-step trajectories.

### Try a live LLM (optional)

```bash
pip install anthropic
export ANTHROPIC_API_KEY=your-key       # Windows Git Bash: export works too
python run_benchmark.py --agents llm
```

The model name defaults to `claude-sonnet-5-5`; change it with the `BENCH_MODEL` environment variable. This agent is a thin wrapper and has not been tested against the live API yet.

## Project structure

```
reposetup-bench/
├── reposetup_bench/
│   ├── tasks.py        # 3 task repos (Django+React, Express+React, Flask)
│   ├── analysis.py     # .gitignore matcher and facts derived from the code
│   ├── verifier.py     # reward function and reward-hacking gates
│   ├── env.py          # Gymnasium environment
│   ├── agents.py       # reference agent and flawed/cheating agents
│   ├── llm_agent.py    # optional live LLM agent
│   ├── runner.py       # runs one episode
│   └── report.py       # builds results/report.html
├── run_benchmark.py    # the harness
├── tests/test_bench.py
└── results/            # generated results and report
```

## Limitations

- The repositories are virtual (Python dictionaries), so README commands are checked against the code instead of being executed in a container.
- Only 3 tasks and 6 scripted agents. No live-model results are included yet.
- The `.gitignore` matcher handles common patterns, not every git rule.

## Author

**Zainab Khan** ([@zainabkhan242](https://github.com/zainabkhan242))
