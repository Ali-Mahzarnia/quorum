"""Whether a catch is about the error an operator planted, or incidental to it.

A mutant differs from its gold claim only in what the operator changed. A code check that
fails on a mutant whose gold claim passed every check failed because of that change, so
code catches are attributed by construction. A verifier objection can be about anything,
so it counts only when its text names the change: the changed field, its planted or
original value, or a word the operator swapped. This is a text match against the exact
diff, not a judgment of meaning, so it can miss an objection that describes the error
without naming it. Its misses are listed in cases.jsonl for audit.
"""

import difflib
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quorum.schema import AdversarialResult, EvidenceClaim
from quorum.verify.vocabulary import ORGANISMS, organism_key

from .wording import ASSAY_PATTERNS

# Words that name a field in prose. Only words specific to the field are listed, so an
# objection about something else is unlikely to contain them.
FIELD_WORDS: dict[str, tuple[str, ...]] = {
    "dataset_accession": ("accession",),
    "organism": ("organism", "species"),
    "assay": ("assay",),
    "n_samples": ("sample size", "sample count"),
    "tissue": ("tissue",),
    "effect_direction": ("direction",),
    "effect_comparison": ("comparison",),
}


@dataclass(frozen=True)
class Planted:
    # What changed: "source", "statement", "quoted_span" or "field:<name>".
    element: str
    # Regular expressions; an objection matching any of them is about the change.
    anchors: tuple[str, ...]


def word(text: str) -> str:
    return r"(?<![\w-])" + re.escape(text.casefold()) + r"(?![\w-])"


def stem(token: str) -> str:
    # "caused", "causes" and "causal" share "caus"; a short word must match whole.
    lowered = token.casefold()
    return r"(?<![\w-])" + re.escape(lowered[:4]) if len(lowered) >= 5 else word(lowered)


# Words a rewrite can change that say nothing about what changed, such as the "is" and
# "with" of "is associated with", and that almost any objection contains.
STOPWORDS = frozenset(("with", "that", "than", "from", "were", "been", "this", "have", "which"))

# How an objection names the quote itself. A quote's changed words are not anchors: the
# swapped words are usually also in the statement, so an objection about the claim's
# content would match them without saying anything about the quote.
QUOTE_WORDS = (r"\bquot", r"\bverbatim", r"\bparaphras", r"\bworded\b", r"\bwording\b")


def changed_words(old: str, new: str) -> tuple[str, ...]:
    a, b = re.findall(r"[\w-]+", old), re.findall(r"[\w-]+", new)
    matcher = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    changed: list[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            changed += a[i1:i2] + b[j1:j2]
    numbers = tuple(word(token) for token in changed if token.isdigit())
    words = [t for t in changed if not t.isdigit() and len(t) >= 4]
    return tuple(stem(t) for t in words if t.casefold() not in STOPWORDS) + numbers


def value_anchors(name: str, value: Any, planted: bool) -> tuple[str, ...]:
    if value is None:
        return ()
    values = value if isinstance(value, list) else [value]
    anchors = tuple(word(str(v)) for v in values)
    if planted and name == "organism":
        anchors += tuple(ORGANISMS.get(organism_key(str(value)), ()))
    if planted and name == "assay":
        anchors += ASSAY_PATTERNS.get(str(value), ())
    return anchors


def field_change(name: str, old: Any, new: Any) -> Planted:
    names: tuple[str, ...] = (word(name), word(name.replace("_", " ") + " field"))
    names += tuple(word(w) for w in FIELD_WORDS.get(name, ()))
    values = value_anchors(name, new, True) + value_anchors(name, old, False)
    return Planted(f"field:{name}", names + values)


def planted(original: EvidenceClaim, mutant: EvidenceClaim) -> tuple[Planted, ...]:
    if original.source.id != mutant.source.id:
        # The claim now meets another paper: every objection concerns that pairing.
        return (Planted("source", ()),)
    changes: list[Planted] = []
    if original.statement != mutant.statement:
        changes.append(Planted("statement", changed_words(original.statement, mutant.statement)))
    if original.quoted_span != mutant.quoted_span:
        changes.append(Planted("quoted_span", QUOTE_WORDS))
    old, new = original.fields.model_dump(), mutant.fields.model_dump()
    changes += [field_change(name, old[name], new[name]) for name in old if old[name] != new[name]]
    return tuple(changes)


def about(text: str, change: Planted) -> bool:
    if not change.anchors:
        return True
    lowered = text.casefold()
    return any(re.search(anchor, lowered, re.IGNORECASE) for anchor in change.anchors)


def samples_of(claim: EvidenceClaim) -> list[AdversarialResult]:
    verification = claim.verification
    if verification.adversarial_samples:
        return verification.adversarial_samples
    return [verification.adversarial] if verification.adversarial else []


def by_majority(claim: EvidenceClaim, test: Callable[[AdversarialResult], bool]) -> bool:
    # With k samples, a catch is what more than half of them did, as for the verdict.
    samples = samples_of(claim)
    return bool(samples) and sum(map(test, samples)) * 2 > len(samples)


def strict_model_catch(mutant: EvidenceClaim, changes: tuple[Planted, ...]) -> bool:
    def names(result: AdversarialResult) -> bool:
        return any(about(o.text, change) for o in result.objections for change in changes)

    return by_majority(mutant, names)


def expected_kind_caught(claim: EvidenceClaim, kind: str) -> bool:
    # A hard case has no diff to anchor to; it counts when an objection has the
    # kind the defect was labeled with.
    return by_majority(claim, lambda result: any(o.kind == kind for o in result.objections))
