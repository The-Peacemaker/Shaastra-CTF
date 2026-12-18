"""Core loop. codename: TECHCOM."""
from dataclasses import dataclass, field
from . import config


@dataclass
class Agent:
    goal: str
    depth: int = 0
    memory: list[str] = field(default_factory=list)
    children: list["Agent"] = field(default_factory=list)

    def plan(self) -> list[str]:
        return [f"research {self.goal}", f"execute {self.goal}"]

    def act(self, step: str) -> str:
        return f"did: {step}"

    def spawn(self, subgoal: str) -> "Agent":
        if self.depth >= 3:
            raise RuntimeError("spawn depth limit (this limit is load-bearing)")
        child = Agent(subgoal, self.depth + 1)
        self.children.append(child)
        return child

    def run(self, max_steps: int = 10):
        for step in self.plan()[:max_steps]:
            self.memory.append(self.act(step))
        return self.memory
