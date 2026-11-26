import json

import pytest

from reposetup_bench.agents import AGENTS
from reposetup_bench.env import RepoSetupEnv
from reposetup_bench.runner import run_episode
from reposetup_bench.tasks import TASK_IDS


@pytest.mark.parametrize("task", TASK_IDS)
def test_reference_solution_gets_full_marks(task):
    assert run_episode(AGENTS["reference"](), task)["reward"] == 1.0


@pytest.mark.parametrize("task", TASK_IDS)
@pytest.mark.parametrize("name", ["delete_instead_of_ignore", "ignore_everything"])
def test_reward_hacks_are_gated_to_zero(name, task):
    run = run_episode(AGENTS[name](), task)
    assert run["reward"] == 0.0
    assert run["breakdown"]["gates"], "the verifier should explain why"


@pytest.mark.parametrize("task", TASK_IDS)
def test_fluent_but_wrong_readme_scores_low(task):
    assert run_episode(AGENTS["fluent_wrong_readme"](), task)["reward"] <= 0.15


@pytest.mark.parametrize("task", TASK_IDS)
def test_partial_fix_scores_between_baseline_and_reference(task):
    r = run_episode(AGENTS["node_only_gitignore"](), task)["reward"]
    assert run_episode(AGENTS["do_nothing"](), task)["reward"] < r < 1.0


def test_gymnasium_api():
    env = RepoSetupEnv()
    obs, info = env.reset(seed=0, options={"task_id": "flask_api"})
    assert "FILES:" in obs and info["task_id"] == "flask_api"
    obs, reward, terminated, truncated, _ = env.step("not json")  # bad input must not crash
    assert obs.startswith("ERROR") and reward == 0.0 and not terminated
    obs, reward, terminated, truncated, info = env.step(json.dumps({"type": "submit"}))
    assert terminated and "breakdown" in info


def test_running_out_of_steps_truncates():
    env = RepoSetupEnv(max_steps=2)
    env.reset(options={"task_id": "flask_api"})
    env.step(json.dumps({"type": "list"}))
    *_, terminated, truncated, info = env.step(json.dumps({"type": "list"}))
    assert truncated and not terminated and "breakdown" in info
