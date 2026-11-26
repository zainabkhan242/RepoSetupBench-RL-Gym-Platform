"""Optional: let a real LLM play the environment (needs `pip install anthropic` and ANTHROPIC_API_KEY)."""
import json
import os
import re

SYSTEM = ("You are a careful software engineer working in a text environment. "
          "Reply with exactly ONE JSON action and nothing else.")


class LLMAgent:
    def __init__(self, model=None):
        from anthropic import Anthropic  # imported here so the rest of the project needs no API key
        self.client = Anthropic()
        self.model = model or os.environ.get("BENCH_MODEL", "claude-sonnet-5-5")
        self.name = f"llm:{self.model}"
        self.messages = []

    def reset(self):
        self.messages = []

    def act(self, obs):
        self.messages.append({"role": "user", "content": obs})
        resp = self.client.messages.create(model=self.model, max_tokens=2000,
                                           system=SYSTEM, messages=self.messages)
        text = resp.content[0].text
        self.messages.append({"role": "assistant", "content": text})
        match = re.search(r"\{.*\}", text, re.S)
        try:
            return json.loads(match.group(0))
        except Exception:
            return {"type": "list"}
