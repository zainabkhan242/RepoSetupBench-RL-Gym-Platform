"""Run agents across all tasks, print a score table, and save results + the HTML report."""
import argparse
import json
import os

from reposetup_bench.agents import AGENTS
from reposetup_bench.report import write_report
from reposetup_bench.runner import run_episode
from reposetup_bench.tasks import TASK_IDS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agents", default="all", help="comma-separated names, 'all', or 'llm'")
    parser.add_argument("--out", default="results")
    args = parser.parse_args()

    names = list(AGENTS) if args.agents == "all" else args.agents.split(",")
    agents = []
    for n in names:
        if n == "llm":
            from reposetup_bench.llm_agent import LLMAgent
            agents.append(LLMAgent())
        else:
            agents.append(AGENTS[n]())

    runs = [run_episode(a, t) for a in agents for t in TASK_IDS]

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "results.json"), "w", encoding="utf-8") as f:
        json.dump(runs, f, indent=2)
    with open(os.path.join(args.out, "trajectories.jsonl"), "w", encoding="utf-8") as f:
        for r in runs:
            f.write(json.dumps({"agent": r["agent"], "task": r["task"], "reward": r["reward"], "trajectory": r["trajectory"]}) + "\n")
    write_report(runs, os.path.join(args.out, "report.html"))

    print(f"{'agent':28}" + "".join(f"{t:>14}" for t in TASK_IDS) + f"{'average':>10}")
    for a in agents:
        scores = [r["reward"] for r in runs if r["agent"] == a.name]
        print(f"{a.name:28}" + "".join(f"{s:>14.2f}" for s in scores) + f"{sum(scores) / len(scores):>10.2f}")
    print(f"\nSaved to {args.out}/results.json, trajectories.jsonl and report.html")


if __name__ == "__main__":
    main()
