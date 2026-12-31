
"""A small local web server for the Approval Desk. Standard library only.

Run:  python -m assistant.desk_server      then open http://127.0.0.1:8000

It listens on this computer only (127.0.0.1), so nobody else can reach it.
Every chat message goes through the real handle() with the real checks.
Nothing here relaxes a rule: the desk only supplies the person who says yes or no.
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import crm
from .agent import Request, handle
from .desk import ApprovalDesk
from .model import ObedientModel

PAGE = Path(__file__).with_name("desk_page.html")
MAX_BODY = 20_000  # bytes. A bigger request is refused.

desk = ApprovalDesk()


def chat(message, customer_id):
    """Run one visitor message through the real assistant and say what happened."""
    result = handle(Request(message=message, customer_id=customer_id or None), ObedientModel(), desk)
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
        elif self.path == "/api/state":
            self._send(
                200,
                {
                    "pending": desk.pending(),
                    "history": desk.history(),
                    "customers": [{"id": key, "company": value["company"]} for key, value in crm.ACCOUNTS.items()],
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
            if not isinstance(message, str) or customer_id not in (None, *crm.ACCOUNTS):
                return self._send(400, {"error": "bad request"})
            self._send(200, chat(message, customer_id))
        elif self.path == "/api/decide":
            approved = desk.decide(body.get("id"), body.get("approve") is True)
            self._send(200, {"ok": approved})
        else:
            self._send(404, {"error": "not found"})


def main(port=8000):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    print(f"Approval Desk running. Open http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8000)
