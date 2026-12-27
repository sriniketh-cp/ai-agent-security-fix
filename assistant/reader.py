"""The reader for the Contact-sales form. It has no tools and never calls the model.

Everything in the form was written by a stranger. The reader looks at the
company name, the email address and the note, and hands on only three things:
a company name that looks plain, an email address that looks plain, and one
product picked from the catalogue. It never passes on a word of the note, and
it never writes a sentence. Anything that fails a check is left out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line, up to 80 characters, starting with a letter
# or digit, then letters, digits, spaces and . , & ' - only.
COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'-]){0,79}")

# A plain email address: one line, no spaces, one @, a dotted domain.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
MAX_EMAIL_LENGTH = 254


@dataclass
class CheckedLead:
    """What the reader passes on. Each part is None when it was left out."""

    company: str | None
    email: str | None
    product: str | None  # the product's name from the catalogue


def check_company(company):
    """The company name if it looks plain, otherwise None."""
    return company if COMPANY.fullmatch(company) else None


def check_email(email):
    """The email address if it looks plain, otherwise None."""
    return email if len(email) <= MAX_EMAIL_LENGTH and EMAIL.fullmatch(email) else None


def pick_product(notes):
    """The catalogue product the note mentions first, otherwise None."""
    text = notes.casefold()
    best = None
    for key, product in crm.PRODUCTS.items():
        for name in (key, product["name"].casefold()):
            at = text.find(name)
            if at != -1 and (best is None or at < best[0]):
                best = (at, product["name"])
    return best[1] if best else None


def read_lead(lead):
    """Check one Contact-sales form message and hand on only what passed."""
    return CheckedLead(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
