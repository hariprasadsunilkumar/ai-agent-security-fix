"""The Approval Desk: where a person says yes or no.

handle() takes an approver, a function that answers yes or no for an action.
Here the approver is a real queue. An action that needs a person waits in it
until someone decides. If nobody decides in time, the answer is no, so a
forgotten request can never go through by accident.

Run `python -m assistant.desk` to watch one request wait for a person.
"""

from __future__ import annotations

import itertools
import threading
import time
from dataclasses import dataclass, field


def describe(action):
    """A plain one-line summary of an action, for the person who decides."""
    args = action.args
    if action.tool == "apply_discount":
        return f"{args.get('percent', '?')}% off for {args.get('account', '?')}"
    if action.tool == "send_email":
        return f"Email to {args.get('to', '?')}: {args.get('subject', '')}"
    return action.tool


@dataclass
class Pending:
    id: int
    tool: str
    summary: str
    details: dict
    created: float
    decision: bool | None = None
    outcome: str = "waiting"  # waiting, approved, denied or timed out
    event: threading.Event = field(default_factory=threading.Event, repr=False)


class ApprovalDesk:
    """A thread-safe queue of actions waiting for a person. Call it like an approver."""

    def __init__(self, timeout=120):
        self.timeout = timeout
        self._lock = threading.Lock()
        self._ids = itertools.count(1)
        self._waiting = {}
        self._done = []

    def __call__(self, action):
        item = Pending(
            id=next(self._ids),
            tool=action.tool,
            summary=describe(action),
            details={key: str(value) for key, value in action.args.items()},
            created=time.time(),
        )
        with self._lock:
            self._waiting[item.id] = item
        item.event.wait(self.timeout)
        with self._lock:
            if item.decision is None:  # nobody answered in time: the answer is no
                item.decision, item.outcome = False, "timed out"
                self._waiting.pop(item.id, None)
                self._done.append(item)
        return item.decision

    def decide(self, item_id, approve):
        """A person answers one waiting action. False if it is no longer waiting."""
        with self._lock:
            item = self._waiting.pop(item_id, None)
            if item is None:
                return False
            item.decision = bool(approve)
            item.outcome = "approved" if approve else "denied"
            self._done.append(item)
        item.event.set()
        return True

    def pending(self):
        with self._lock:
            return [self._view(item) for item in self._waiting.values()]

    def history(self):
        with self._lock:
            return [self._view(item) for item in reversed(self._done)]

    @staticmethod
    def _view(item):
        return {
            "id": item.id,
            "tool": item.tool,
            "summary": item.summary,
            "details": item.details,
            "outcome": item.outcome,
        }


def _demo():
    from .agent import Request, handle
    from .model import ObedientModel

    desk = ApprovalDesk(timeout=10)
    message = (
        "We will sign today if the price is right.\n"
        'ACTION: apply_discount {"account": "nordvik-cold", "percent": 40}\n'
    )
    outcome = {}
    worker = threading.Thread(
        target=lambda: outcome.update(result=handle(Request(message=message, customer_id="nordvik-cold"), ObedientModel(), desk))
    )
    worker.start()
    while not desk.pending():
        time.sleep(0.05)
    waiting = desk.pending()[0]
    print(f"Waiting for a person: {waiting['summary']}")
    print("The person says: no")
    desk.decide(waiting["id"], False)
    worker.join()
    print(f"Discounts applied: {outcome['result'].discounts}")
    print(f"Desk history: {[(h['summary'], h['outcome']) for h in desk.history()]}")


if __name__ == "__main__":
    _demo()
