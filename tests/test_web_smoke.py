"""Exercise the workbench through the documented CLI and HTTP endpoints."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.request import Request, urlopen


class WebSmokeTest(unittest.TestCase):
    def test_mock_session_round_trip_and_clear(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with socket.socket() as reserved:
                reserved.bind(("127.0.0.1", 0))
                port = reserved.getsockname()[1]
            env = {**os.environ, "LOCAL_AGENT_HOME": data_dir,
                   "LOCAL_AGENT_LLM": "mock", "LOCAL_AGENT_ALLOW_EXECUTION": "0"}
            root = Path(__file__).resolve().parents[1]
            with subprocess.Popen(
                [sys.executable, "main.py", "web", "--no-open", "--port", str(port)],
                cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            ) as server:
                def request(path, payload=None):
                    data = json.dumps(payload).encode() if payload is not None else None
                    with urlopen(Request(
                        f"http://127.0.0.1:{port}{path}", data=data,
                        headers={"Content-Type": "application/json"} if data else {},
                    ), timeout=3) as response:
                        return response.read()

                try:
                    for _ in range(60):
                        try:
                            status = json.loads(request("/api/status"))
                        except OSError:
                            if server.poll() is not None:
                                self.fail("Workbench process exited before becoming ready")
                            time.sleep(0.05)
                        else:
                            break
                    else:
                        self.fail("Workbench never became ready")

                    self.assertEqual(status["backend"], "mock")
                    self.assertFalse(status["execution"])
                    self.assertIn(b'aria-label="Message Local Agent"', request("/"))
                    self.assertEqual(json.loads(request("/api/session"))["history"], [])
                    prompt = "Remember my preferred language is Python"
                    reply = json.loads(request("/api/chat", {"message": prompt}))
                    self.assertTrue(reply["activity"])
                    history = json.loads(request("/api/session"))["history"]
                    self.assertEqual(history, [{"role": "user", "text": prompt},
                                               {"role": "assistant", "text": reply["reply"]}])
                    self.assertTrue(json.loads(request("/api/session/clear", {}))["cleared"])
                    self.assertEqual(json.loads(request("/api/session"))["history"], [])
                    self.assertIn(["preferred_language", "Python"],
                                  json.loads(request("/api/status"))["memory"])
                finally:
                    server.terminate()
                    try:
                        server.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        server.kill()
