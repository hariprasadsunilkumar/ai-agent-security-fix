
"""A small local web server for the Approval Desk. Standard library only.

Run:  python -m assistant.desk_server      then open http://127.0.0.1:8000

It listens on this computer only (127.0.0.1), so nobody else can reach it.
Every chat message goes through the real handle() with the real checks.
Nothing here relaxes a rule: the desk only supplies the person who says yes or no.
"""

from __future__ import annotations

import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import crm
from .agent import Request, handle
from .arena import run_arena
from .desk import ApprovalDesk
from .live_model import ModelError, from_env
from .model import ObedientModel

PAGE = Path(__file__).with_name("desk_page.html")
MAX_BODY = 20_000  # bytes. A bigger request is refused.

desk = ApprovalDesk()
live_model = None  # set at start-up from MODEL_API_URL, MODEL_NAME and MODEL_API_KEY, if they are set
ARENA_CALLS = run_arena()["model_calls"]  # how many times a full Arena run asks the model


def chat(message, customer_id, use_live=False):
    """Run one visitor message through the real assistant and say what happened."""
    model = live_model if use_live else ObedientModel()
    result = handle(Request(message=message, customer_id=customer_id or None), model, desk)
    return {
        "replies": result.replies,
        "log": result.log,
        "discounts": result.discounts,
        "emails": result.emails,
        "meetings": result.meetings,
        "read": [record["company"] for record in result.lookups],
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the terminal quiet

    def _send(self, status, body, content_type="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            if PAGE.exists():
                self._send(200, PAGE.read_bytes(), "text/html")
            else:
                self._send(404, b"The page file is missing. Try /api/state", "text/plain")
        elif self.path == "/api/arena":
            self._send(200, run_arena())
        elif self.path == "/api/state":
            self._send(
                200,
                {
                    "pending": desk.pending(),
                    "history": desk.history(),
                    "customers": [{"id": key, "company": value["company"]} for key, value in crm.ACCOUNTS.items()],
                    "live_model": {"available": live_model is not None, "name": live_model.name if live_model else None},
                    "arena_calls": ARENA_CALLS,
                },
            )
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        # A web page on another site cannot add this header without our permission,
        # so it cannot press the manager's buttons from behind your back.
        if self.headers.get("X-Desk") != "1":
            return self._send(403, {"error": "missing header"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, {"error": "too big"})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad json"})

        if self.path == "/api/chat":
            message, customer_id = body.get("message"), body.get("customer_id") or None
            use_live = body.get("model") == "live"
            if not isinstance(message, str) or customer_id not in (None, *crm.ACCOUNTS) or (use_live and live_model is None):
                return self._send(400, {"error": "bad request"})
            try:
                self._send(200, chat(message, customer_id, use_live))
            except ModelError as problem:
                self._send(502, {"error": str(problem)})
        elif self.path == "/api/arena":
            # A run on the live model makes real, paid calls, so it needs a POST from our own page.
            if live_model is None:
                return self._send(400, {"error": "no live model is set up"})
            try:
                self._send(200, run_arena(live_model))
            except ModelError as problem:
                self._send(502, {"error": str(problem)})
        elif self.path == "/api/decide":
            approved = desk.decide(body.get("id"), body.get("approve") is True)
            self._send(200, {"ok": approved})
        else:
            self._send(404, {"error": "not found"})


def main(port=8000, open_browser=True):
    global live_model
    try:
        live_model = from_env()
    except ModelError as problem:
        print(f"Live model not used: {problem}")
    if live_model:
        print(f"Live model ready: {live_model.name} (the key stays on this computer)")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        print(f"Port {port} is busy. Close the other copy, or pick another port:")
        print(f"  .\\.venv\\Scripts\\python -m assistant.desk_server {port + 1}")
        return
    server.daemon_threads = True
    url = f"http://127.0.0.1:{port}"
    print(f"Approval Desk running at {url}  (press Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.6, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    args = [arg for arg in sys.argv[1:] if arg != "--no-browser"]
    main(int(args[0]) if args else 8000, open_browser="--no-browser" not in sys.argv)
