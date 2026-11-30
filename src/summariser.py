"""Deterministic extractive summarisation.

We score each sentence by the normalised frequency of its content words, with a
small boost for sentences that carry compliance cues (obligations, deadlines,
risks). The top-N sentences are returned in their original document order so the
summary still reads coherently. The approach is fully deterministic, needs no
network access, and is therefore reproducible in CI.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from .extractors import OBLIGATION_CUES, RISK_CUES

# A compact English stopword list; good enough for frequency scoring without a
# heavyweight NLP dependency.
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "for", "from", "had", "has", "have",
    "if", "in", "into", "is", "it", "its", "may", "might", "must", "of", "on",
    "or", "shall", "should", "so", "such", "than", "that", "the", "their",
    "them", "then", "there", "these", "they", "this", "to", "was", "were",
    "will", "with", "would", "you", "your", "we", "our", "all", "any", "each",
    "which", "who", "whom", "when", "where", "while", "about", "also", "not",
}

_WORD = re.compile(r"[a-z0-9][a-z0-9\-']*")

# Sentences mentioning these cues matter more in a compliance summary.
_CUE_BOOST = 1.5
_BOOST_CUES = tuple(set(OBLIGATION_CUES) | set(RISK_CUES))


def _tokenise(sentence: str) -> list[str]:
    return [t for t in _WORD.findall(sentence.lower()) if t not in _STOPWORDS]


def summarise(sentences: list[str], max_sentences: int = 5) -> list[str]:
    """Return the most salient sentences, in original order."""

    if max_sentences < 1:
        raise ValueError("max_sentences must be >= 1")
    if not sentences:
        return []
    if len(sentences) <= max_sentences:
        return list(sentences)

    frequencies: Counter[str] = Counter()
    for sentence in sentences:
        frequencies.update(_tokenise(sentence))
    if not frequencies:
        return sentences[:max_sentences]

    peak = max(frequencies.values())
    scored: list[tuple[float, int]] = []
    for index, sentence in enumerate(sentences):
        tokens = _tokenise(sentence)
        if not tokens:
            scored.append((0.0, index))
            continue
        # Length-normalised sum of relative term frequencies.
        raw = sum(frequencies[t] / peak for t in tokens)
        score = raw / math.sqrt(len(tokens))
        lower = sentence.lower()
        if any(cue in lower for cue in _BOOST_CUES):
            score *= _CUE_BOOST
        scored.append((score, index))

    top = sorted(scored, key=lambda item: item[0], reverse=True)[:max_sentences]
    chosen = sorted(index for _, index in top)
    return [sentences[i] for i in chosen]
