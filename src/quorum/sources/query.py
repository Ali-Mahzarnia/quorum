"""Turns a plain-language question into an E-utilities keyword query."""

import re

# Entrez joins terms with AND, so filler words would only shrink the result set.
STOPWORDS = frozenset(
    "a an and are as at be by can do does for from has have how in is it of on or "
    "the their there these this to was what when where which who why will with".split()
)


def keywords(question: str) -> str:
    # Hyphens are kept because terms such as anti-PD-1 lose their meaning without them.
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9-]*", question)
    kept = [word for word in words if word.lower() not in STOPWORDS]
    return " ".join(kept)
