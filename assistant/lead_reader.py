"""The reader for the Contact-sales form.

Anyone on the internet can fill in the form, so every field in it was written
by a stranger. This reader has no tools: it imports none and it can do
nothing but look at a value and say what, if anything, may be passed on.

A value that fails a check is left out. It is never cleaned up or repaired,
because cleaning could turn a hostile value into a plain-looking one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line, starting with a letter or a digit, made only of
# letters, digits, spaces and a few ordinary marks. No colon, brace, quote,
# bracket, "<" or ">" can appear, so it cannot carry an ACTION line, a link or markup.
PLAIN_COMPANY = re.compile(r"[^\W_](?:[\w .,&'\-]{0,58}[\w.])?", re.UNICODE)

# A plain email address: one "@", a simple local part, and a simple domain of
# letters, digits, dots and hyphens that ends in a dot and at least two letters.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")

MAX_EMAIL_LENGTH = 120


def checked_company(company):
    """The company name if it looks like a plain company name, otherwise None."""
    if isinstance(company, str) and PLAIN_COMPANY.fullmatch(company):
        return company
    return None


def checked_email(email):
    """The email address if it looks like a plain email address, otherwise None."""
    if isinstance(email, str) and len(email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


def picked_product(notes):
    """The one catalogue product the note asks about, or None.

    The answer is always a key of crm.PRODUCTS, never a word from the note. If the
    note names no product, or more than one, nothing is picked.
    """
    wanted = str(notes).casefold()
    named = [key for key in crm.PRODUCTS if key in wanted]
    return named[0] if len(named) == 1 else None


@dataclass
class ReadLead:
    """All that may be passed on from one form message. Each part may be None."""

    company: str | None
    email: str | None
    product: str | None  # a key of crm.PRODUCTS


def read_lead(lead):
    """Read one Contact-sales form message and keep only what passes the checks."""
    return ReadLead(
        company=checked_company(lead.company),
        email=checked_email(lead.email),
        product=picked_product(lead.notes),
    )
