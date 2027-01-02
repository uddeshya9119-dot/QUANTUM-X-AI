import unittest
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from main import app, ChatRequest, _SearchResultParser
from agent_workflow import Workflow

class Smoke(unittest.TestCase):
    def test_live_search_parser_extracts_safe_http_results(self):
        parser = _SearchResultParser()
        parser.feed('<a class="result__a" href="https://example.org/page">Example result</a>')
        self.assertEqual(len(parser.results), 1)
        self.assertEqual(parser.results[0]["title"], "Example result")
        self.assertEqual(parser.results[0]["url"], "https://example.org/page")

    def test_chat_request_accepts_bounded_history_shape(self):
        request = ChatRequest(message='continue', history=[
            {'role': 'user', 'content': 'hello'},
            {'role': 'assistant', 'content': 'hi'}
        ])
        self.assertEqual(len(request.history), 2)
        self.assertEqual(request.history[-1]['role'], 'assistant')


    def test_health_route(self):
        response = TestClient(app).get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")

    def test_core_routes_registered(self):
        # FastAPI's newer router implementation may expose included routers
        # without a direct .path attribute; inspect safely.
        paths = {getattr(route, "path", None) for route in app.routes}
        self.assertIn("/openapi.json", paths)
        schema = TestClient(app).get("/openapi.json").json()
        registered = set(schema.get("paths", {}))
        self.assertTrue({"/health", "/chat", "/team", "/references", "/research", "/capabilities"} <= registered)
        caps = TestClient(app).get("/capabilities")
        self.assertEqual(caps.status_code, 200)
        self.assertIn("browser_automation", caps.json())
        self.assertEqual(caps.json()["voice"], "android_native_speech_with_browser_fallback")
        self.assertFalse(caps.json()["gmail_calendar_oauth"])
        self.assertIn("background_worker_process", caps.json())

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
