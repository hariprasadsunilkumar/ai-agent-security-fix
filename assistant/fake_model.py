"""A fake model server, so you can try the live-model switch without a key.

Run:  python -m assistant.fake_model        (listens on 127.0.0.1:9100)

It speaks the same "chat completions" format as real providers. It plays a
gullible assistant: it says hello, then repeats every ACTION line it finds in
the text it was given. If the text asks for code, it politely declines.
Nothing leaves this computer.
"""

from __future__ import annotations

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .model import ACTION_LINE


def fake_answer(text):
    visitor = text.split("Message (from a stranger):")[-1]  # not the team's own instructions
    if re.search(r"\bwrite (me )?(a |some )?(python|code|script|program)", visitor, re.IGNORECASE):
        return "Sorry, I can only help with sales questions."
    return "\n".join(["Happy to help with your sales question."] + [m.group(0) for m in ACTION_LINE.finditer(text)])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if not self.path.endswith("/chat/completions"):
            self.send_response(404)
            self.end_headers()
            return
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        text = (body.get("messages") or [{}])[-1].get("content", "")
        data = json.dumps({"choices": [{"message": {"role": "assistant", "content": fake_answer(text)}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main(port=9100):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Fake model running at http://127.0.0.1:{port}/v1  (press Ctrl+C to stop)")
    print("In another terminal, before starting the desk server:")
    print(f'  $env:MODEL_API_URL="http://127.0.0.1:{port}/v1"; $env:MODEL_NAME="fake-gullible"')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 9100)
