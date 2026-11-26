"""Runs one agent on one task and returns the full record (score, breakdown, trajectory)."""
import json

from .env import RepoSetupEnv


def run_episode(agent, task_id, max_steps=40):
    env = RepoSetupEnv(max_steps=max_steps)
    obs, _ = env.reset(options={"task_id": task_id})
    agent.reset()
    while True:
        action = agent.act(obs)
        obs, reward, terminated, truncated, info = env.step(json.dumps(action))
        if terminated or truncated:
            break
    return {"agent": agent.name, "task": task_id, "reward": reward, "steps": env.steps,
            "truncated": truncated, "breakdown": info["breakdown"], "trajectory": env.trajectory}
