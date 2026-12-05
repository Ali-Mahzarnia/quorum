"""The single whitespace normalization applied to source text, and its hash."""

import hashlib
import re

# In a str pattern \s also matches non-breaking and thin spaces, which PubMed
# abstracts contain and which would otherwise survive as invisible differences.
WHITESPACE_RUN = re.compile(r"\s+")


def canonical(text: str) -> str:
    return WHITESPACE_RUN.sub(" ", text).strip()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
