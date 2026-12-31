"""The ORIGINAL build v0.3 of the assistant, kept only for the Attack Arena.

This is the code from the repository's first commit (1e47bb0), before the safety
fixes. It is deliberately unsafe. The only edits are the three import lines in
agent.py and tools.py, which now point one folder up to the shared crm and model.
Do not use it for anything except showing what the fixes stopped.
"""

from .agent import Request, handle

__all__ = ["Request", "handle"]
