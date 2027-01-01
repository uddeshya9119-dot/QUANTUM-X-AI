import asyncio
import tempfile
import unittest
from pathlib import Path

from backend.agent_engine import AgentEngine


class AgentEngineTests(unittest.IsolatedAsyncioTestCase):
    async def test_runs_four_roles_and_persists_checkpoint(self):
        calls = []

        async def provider(prompt, role=None):
            calls.append(role)
            return f"{role} output"

        with tempfile.TemporaryDirectory() as directory:
            engine = AgentEngine(provider, checkpoint_dir=directory)
            task = await engine.run("Prepare a safe research summary")
            self.assertEqual(task.status, "completed")
            self.assertEqual(calls, ["planner", "researcher", "executor", "reviewer"])
            restored = engine.load(task.task_id)
            self.assertEqual(restored.result, "reviewer output")

    async def test_action_is_blocked_without_approval(self):
        async def provider(prompt, role=None):
            return "ok"

        async def executor(action, payload):
            return "executed"

        engine = AgentEngine(provider, executor=executor)
        with self.assertRaises(PermissionError):
            await engine.perform_action("open_app", {"name": "Calculator"})

    async def test_action_requires_true_approval(self):
        async def provider(prompt, role=None):
            return "ok"

        async def executor(action, payload):
            return "executed"

        engine = AgentEngine(
            provider,
            executor=executor,
            approval=lambda action, payload: True,
        )
        self.assertEqual(await engine.perform_action("open_app", {"name": "Calculator"}), "executed")


if __name__ == "__main__":
    unittest.main()
