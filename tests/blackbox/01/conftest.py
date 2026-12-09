import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


class Fake:
    def __init__(self):
        self.requests = []
        self.reply = {"content": "hi", "tool_calls": None}
        self.usage = (10, 5)
        self.delay = 0.0
        self.active = 0
        self.max_active = 0
        self.lock = threading.Lock()

    def body(self):
        msg = {"role": "assistant", **self.reply}
        return {
            "id": "x",
            "object": "chat.completion",
            "created": 0,
            "model": "m",
            "choices": [{"index": 0, "finish_reason": "stop", "message": msg}],
            "usage": {
                "prompt_tokens": self.usage[0],
                "completion_tokens": self.usage[1],
                "total_tokens": sum(self.usage),
            },
        }


@pytest.fixture
def fake(monkeypatch):
    f = Fake()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            n = int(self.headers.get("content-length", 0))
            req = json.loads(self.rfile.read(n) or b"{}")
            with f.lock:
                f.requests.append(
                    {"path": self.path, "json": req, "auth": self.headers.get("authorization")}
                )
                f.active += 1
                f.max_active = max(f.max_active, f.active)
            time.sleep(f.delay)
            with f.lock:
                f.active -= 1
            data = json.dumps(f.body()).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    f.url = f"http://127.0.0.1:{srv.server_address[1]}/v1"
    for k in ("RESEARCHER", "CRITIC"):
        for s in ("MODEL", "BASE_URL", "API_KEY", "TIMEOUT_S", "CONTEXT_LENGTH"):
            monkeypatch.delenv(f"{k}_{s}", raising=False)
    monkeypatch.delenv("LLM_MAX_CONCURRENCY", raising=False)
    yield f
    srv.shutdown()
