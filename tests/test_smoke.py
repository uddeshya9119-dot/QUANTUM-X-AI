import unittest
import tempfile
from pathlib import Path
from main import app
from agent_workflow import Workflow

class Smoke(unittest.TestCase):
    def test_routes(self):
        paths = {r.path for r in app.routes}
        self.assertTrue({"/health", "/chat", "/team", "/references", "/research"} <= paths)

    def test_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            async def echo(args):
                return args
            w = Workflow(str(Path(tmp) / "test.db"), {"echo": echo})
            tid = w.create([{"name": "echo", "args": {"value": 1}}])
            self.assertEqual(w.inspect(tid)["status"], "awaiting_approval")
            import asyncio
            result = asyncio.run(w.approve_next(tid))
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["results"], [{"value": 1}])
            with self.assertRaises(ValueError):
                w.create([{"name": "unknown"}])
