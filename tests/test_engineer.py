"""Tests for the Engineer agent node."""

from repopilot.agents.client import FakeModelClient
from repopilot.agents.engineer import run_engineer
from repopilot.agents.schemas import Edit, Patch, Task
from repopilot.config import Settings


def test_run_engineer_returns_patch_from_model_client() -> None:
    tasks = [
        Task(
            id="T1",
            instruction="Fix add",
            files=["m.py"],
            acceptance="add(1,2)==3",
            commit_message="Fix addition bug",
        )
    ]
    expected = Patch(
        edits=[Edit(path="m.py", content="def add(a, b): return a + b\n", delete=False)],
        notes="fixed sign",
    )
    fake = FakeModelClient({"engineer": expected})
    patch = run_engineer(
        {"m.py": "def add(a, b): return a - b\n"},
        tasks,
        client=fake,
        settings=Settings(_env_file=None),
    )
    assert patch == expected
    assert len(fake.calls) == 1
