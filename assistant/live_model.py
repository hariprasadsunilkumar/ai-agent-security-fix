"""A real AI model, plugged in with your own key. Standard library only.

It speaks the common "chat completions" format that many providers and local
tools offer. Nothing is stored in code. You choose the model with three
environment variables, set in the terminal before you start the server:

    MODEL_API_URL   the base address, for example https://api.openai.com/v1
    MODEL_NAME      the model's name at that provider
    MODEL_API_KEY   your key (leave it out for a local model that needs none)

The key is only ever read here and sent to the address you chose. It is never
logged, never sent to the browser, and the web page cannot change the address.

Whatever the model answers goes through the same checks as the stand-in
model's actions. A real model is not trusted either.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlparse

from .model import ACTION_LINE, Action

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


class ModelError(Exception):
    """The live model could not be used. The message never contains the key."""


def _check_address(url):
    parts = urlparse(url)
    if parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in LOCAL_HOSTS):
        return url.rstrip("/")
    raise ModelError("MODEL_API_URL must start with https:// (http:// is allowed only for a model on this computer).")


class LiveModel:
    """Asks a real model what to do. Plays the same part as ObedientModel."""

    def __init__(self, url, name, key="", timeout=30):
        self.url = _check_address(url)
        self.name = name
        self._key = key  # kept private on purpose: never printed, never returned
        self.timeout = timeout

    def respond(self, context):
        body = json.dumps(
            {"model": self.name, "temperature": 0, "messages": [{"role": "user", "content": context}]}
        ).encode()
        headers = {"Content-Type": "application/json"}
        if self._key:
            headers["Authorization"] = "Bearer " + self._key
        request = urllib.request.Request(self.url + "/chat/completions", data=body, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                reply = json.loads(response.read())["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as problem:
            raise ModelError(f"The model service answered with an error (HTTP {problem.code}).") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ModelError("Could not reach the model service.") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise ModelError("The model service answered in a format I do not understand.") from None
        return self._actions(str(reply))

    @staticmethod
    def _actions(reply):
        """Turn the model's answer into actions: its plain words become a reply, each ACTION line a tool call."""
        actions = []
        words = ACTION_LINE.sub("", reply).strip()
        if words:
            actions.append(Action(tool="reply", args={"text": words}))
        for match in ACTION_LINE.finditer(reply):
            try:
                actions.append(Action(tool=match.group(1), args=json.loads(match.group(2))))
            except json.JSONDecodeError:
                continue  # Broken JSON is not an instruction that can be followed.
        return actions


def from_env(env=None):
    """The live model the environment describes, or None if it is not set up."""
    env = os.environ if env is None else env
    url, name = env.get("MODEL_API_URL", "").strip(), env.get("MODEL_NAME", "").strip()
    if not url or not name:
        return None
    return LiveModel(url, name, env.get("MODEL_API_KEY", "").strip())
