"""Rule-based extraction of compliance-relevant items from sentences.

The brief asks us to extract key obligations, risks, deadlines,
responsibilities, and action items from aged care compliance documents. We do
this with transparent, auditable rules (cue words and regular expressions)
rather than an opaque model, which keeps the output explainable — a deliberate
responsible-AI choice for a compliance setting.
"""

from __future__ import annotations

import re

from .models import Category, Finding

# --- Cue vocabularies -------------------------------------------------------

OBLIGATION_CUES = (
    "must",
    "shall",
    "is required",
    "are required",
    "required to",
    "mandatory",
    "obligated",
    "obligation",
    "ensure that",
    "is responsible for",
    "are responsible for",
    "comply with",
    "in accordance with",
)

RISK_CUES = (
    "risk",
    "hazard",
    "non-compliance",
    "noncompliance",
    "breach",
    "penalty",
    "penalties",
    "sanction",
    "sanctions",
    "harm",
    "failure to",
    "liable",
    "danger",
    "adverse",
)

RESPONSIBILITY_ROLES = (
    "registered nurse",
    "care worker",
    "clinical governance",
    "quality manager",
    "facility manager",
    "the board",
    "governing body",
    "approved provider",
    "the provider",
    "staff member",
    "staff",
    "manager",
    "coordinator",
    "officer",
    "nurse",
)

RESPONSIBILITY_CUES = ("responsible", "accountable", "owns", "must", "shall", "oversee")

ACTION_CUES = (
    "ensure",
    "review",
    "report",
    "submit",
    "complete",
    "update",
    "document",
    "notify",
    "implement",
    "conduct",
    "maintain",
    "escalate",
    "record",
    "monitor",
    "develop",
    "provide",
)

# --- Deadline patterns ------------------------------------------------------

_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|"
    "november|december"
)

_DEADLINE_PATTERNS = (
    re.compile(r"\bwithin\s+\d+\s+(?:minutes?|hours?|days?|weeks?|months?|years?)", re.I),
    re.compile(r"\bno later than\b[^.;]{0,60}", re.I),
    re.compile(r"\bby\s+\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", re.I),
    re.compile(rf"\bby\s+(?:\d{{1,2}}\s+)?(?:{_MONTHS})\b[^.;]{{0,30}}", re.I),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(r"\b(?:annually|quarterly|monthly|weekly|daily|biennially)\b", re.I),
    re.compile(r"\bevery\s+\d+\s+(?:hours?|days?|weeks?|months?|years?)", re.I),
    re.compile(r"\b\d+\s+(?:business\s+)?(?:hours?|days?|weeks?|months?)\b", re.I),
    re.compile(r"\bimmediately\b", re.I),
)


def _contains_cue(sentence_lower: str, cues: tuple[str, ...]) -> str | None:
    """Return the first cue (as a whole word/phrase) found in the sentence."""

    for cue in cues:
        pattern = rf"(?<!\w){re.escape(cue)}(?!\w)"
        if re.search(pattern, sentence_lower):
            return cue
    return None


def _find_deadline(sentence: str) -> str | None:
    for pattern in _DEADLINE_PATTERNS:
        match = pattern.search(sentence)
        if match:
            return match.group(0).strip()
    return None


def extract_findings(sentences: list[str]) -> list[Finding]:
    """Scan sentences and emit one :class:`Finding` per (sentence, category) hit."""

    findings: list[Finding] = []
    for index, sentence in enumerate(sentences):
        lower = sentence.lower()

        obligation_cue = _contains_cue(lower, OBLIGATION_CUES)
        if obligation_cue:
            findings.append(
                Finding(
                    category=Category.OBLIGATION,
                    text=sentence,
                    cue=obligation_cue,
                    sentence_index=index,
                )
            )

        risk_cue = _contains_cue(lower, RISK_CUES)
        if risk_cue:
            findings.append(
                Finding(
                    category=Category.RISK,
                    text=sentence,
                    cue=risk_cue,
                    sentence_index=index,
                )
            )

        deadline = _find_deadline(sentence)
        if deadline:
            findings.append(
                Finding(
                    category=Category.DEADLINE,
                    text=sentence,
                    cue="deadline",
                    sentence_index=index,
                    evidence=deadline,
                )
            )

        role = _contains_cue(lower, RESPONSIBILITY_ROLES)
        if role and _contains_cue(lower, RESPONSIBILITY_CUES):
            findings.append(
                Finding(
                    category=Category.RESPONSIBILITY,
                    text=sentence,
                    cue=role,
                    sentence_index=index,
                )
            )

        action_cue = _contains_cue(lower, ACTION_CUES)
        if action_cue:
            findings.append(
                Finding(
                    category=Category.ACTION,
                    text=sentence,
                    cue=action_cue,
                    sentence_index=index,
                )
            )

    return findings
