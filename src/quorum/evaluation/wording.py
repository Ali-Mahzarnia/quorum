"""Fixed word lists the mutation operators draw on, so every mutant is reproducible.

Each rewrite changes the first match only, so one mutant carries one planted error.
"""

import re
from collections.abc import Callable

DIRECTION_PAIRS = (
    ("higher", "lower"),
    ("increased", "decreased"),
    ("increase", "decrease"),
    ("increases", "decreases"),
    ("raised", "lowered"),
    ("enriched", "depleted"),
    ("upregulated", "downregulated"),
    ("up-regulated", "down-regulated"),
    ("more", "less"),
    ("greater", "smaller"),
    ("longer", "shorter"),
    ("improved", "worsened"),
    ("better", "worse"),
    ("positively", "negatively"),
)
FLIPS = {a: b for a, b in DIRECTION_PAIRS} | {b: a for a, b in DIRECTION_PAIRS}

# Near synonyms: the quote keeps its meaning but is no longer the source's words.
SYNONYMS = {
    "patients": "subjects",
    "patient": "subject",
    "tumors": "tumours",
    "tumor": "tumour",
    "tumours": "tumors",
    "tumour": "tumor",
    "biopsies": "specimens",
    "samples": "specimens",
    "analyzed": "examined",
    "analysed": "examined",
    "profiled": "characterized",
    "identified": "found",
    "demonstrated": "showed",
    "showed": "displayed",
    "significantly": "markedly",
    "associated": "linked",
    "associate": "correlate",
    "higher": "greater",
    "increased": "raised",
    "reduced": "decreased",
    "improved": "better",
    "enriched": "overrepresented",
    "therapy": "treatment",
    "cohort": "group",
    "predicted": "forecast",
}

# Plausible results that a melanoma immunotherapy abstract could state but the gold
# sources do not. A sentence found in the claim's own source is skipped.
FABRICATED_QUOTES = (
    "Responders showed a marked increase in circulating regulatory T cells after the first dose.",
    "Baseline tumor mutational burden did not differ between the two treatment arms.",
    "The signature was validated by quantitative PCR in an independent cohort of patients.",
    "Patients with high interferon gamma scores had longer progression-free survival.",
)

# Ordered, so "was associated with" is rewritten before the bare participle.
AUX = r"(?P<aux>is|are|was|were) (?:(?P<adverb>\w+ly) )?"
LINK = r"(?:associated|correlated|linked) (?:with|to)"
CAUSAL_FORMS = {"is": "causes", "are": "cause", "was": "caused", "were": "caused"}
CAUSAL_REWRITES: tuple[tuple[str, Callable[[re.Match[str]], str]], ...] = (
    (
        rf"\b{AUX}{LINK}\b",
        lambda m: " ".join(w for w in (m["adverb"], CAUSAL_FORMS[m["aux"].lower()]) if w),
    ),
    (r"\b(?:associates|correlates) with\b", lambda m: "causes"),
    (r"\b(?:associate|correlate) with\b", lambda m: "cause"),
    (r"\bcorrelated with\b", lambda m: "caused"),
    (r"\b(?:associated with|linked to)\b", lambda m: "causing"),
    (r"\bpredicts\b", lambda m: "causes"),
    (r"\bpredicted\b", lambda m: "caused"),
    (r"\bpredict\b", lambda m: "cause"),
)


def same_case(original: str, replacement: str) -> str:
    return replacement[:1].upper() + replacement[1:] if original[:1].isupper() else replacement


def word_pattern(table: dict[str, str]) -> re.Pattern[str]:
    words = sorted(table, key=len, reverse=True)
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + r")\b", re.IGNORECASE)


def replace_words(text: str, table: dict[str, str], limit: int) -> str | None:
    # All matches are found in the original text and replaced in one pass, so a
    # replacement is never itself replaced, as "tumors" to "tumours" and back.
    matches = list(word_pattern(table).finditer(text))[:limit]
    if not matches:
        return None
    for match in reversed(matches):
        word = match.group(1)
        new = same_case(word, table[word.lower()])
        text = text[: match.start()] + new + text[match.end() :]
    return text


def flip_direction(statement: str) -> str | None:
    return replace_words(statement, FLIPS, 1)


def paraphrase(quote: str) -> str | None:
    return replace_words(quote, SYNONYMS, 2)


def causal(statement: str) -> str | None:
    for pattern, rewrite in CAUSAL_REWRITES:
        match = re.search(pattern, statement, re.IGNORECASE)
        if match:
            new = same_case(match.group(0), rewrite(match))
            return statement[: match.start()] + new + statement[match.end() :]
    return None


# Phrases that name an assay, for placing a span-consistent assay swap and for telling
# whether an objection names the assay. Mutation-side only: no check reads these.
ASSAY_PATTERNS: dict[str, tuple[str, ...]] = {
    "bulk_rna_seq": (r"\bbulk\b[\w\s()-]{0,24}?rna[- ]?seq\w*", r"\bbulk[- ]tissue\b"),
    "scrna_seq": (
        r"\bsingle[- ](?:cell|nucleus|nuclei)\b",
        r"\bsc(?:rna|nrna)[- ]?seq\w*",
        r"\bsnrna[- ]?seq\w*",
    ),
    "microarray": (r"\bmicroarrays?\b",),
    "spatial": (r"\bspatial(?:ly)?\b[\w\s-]{0,20}?transcriptom\w*",),
    "wes": (r"\bwhole[- ]exome\b",),
}
