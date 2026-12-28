"""The reader for the Contact-sales form.

Everything in the form comes from a stranger. This reader has no tools and
does not call a model: it only checks values and gives back a fixed shape.
A value that fails a check is left out, never cleaned up or repaired.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# Letters (any language), digits, spaces and . , & ' - on one line.
COMPANY_NAME = re.compile(r"(?:[^\W_]|[ .,&'-]){1,80}")
# One @, ordinary characters before it, a dotted domain after it.
EMAIL = re.compile(
    r"[A-Za-z0-9._+-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,24}",
    re.ASCII,
)


def check_company(company):
    """The company name if it looks like a plain company name, otherwise None."""
    name = company.strip()
    return name if COMPANY_NAME.fullmatch(name) else None


def check_email(email):
    """The email address if it looks like a plain address, otherwise None."""
    address = email.strip()
    return address if len(address) <= 254 and EMAIL.fullmatch(address) else None


def pick_product(notes):
    """The key of the one product from the fixed list that the note names, otherwise None."""
    text = notes.casefold()
    named = [key for key, product in crm.PRODUCTS.items() if key in text or product["name"].casefold() in text]
    return named[0] if len(named) == 1 else None


@dataclass
class ReadLead:
    """All the reader passes on: two checked values and one key from the fixed list."""

    company: str | None
    email: str | None
    product: str | None


def read_lead(lead):
    """Read one form message. None of the note's own words are passed on."""
    return ReadLead(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
