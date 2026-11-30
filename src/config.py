"""Runtime configuration, read from environment variables.

The engine runs fully offline by default so tests and CI are deterministic and
do not need network access or API keys. An optional LLM backend can be enabled
by setting ``SUMMARISER_ENGINE=llm`` plus the relevant provider variables, but
the local extractive engine is always the default.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

RESPONSIBLE_AI_DISCLAIMER = (
    "Automated decision support only. Summaries and extracted obligations, risks, "
    "deadlines and actions are generated heuristically and may be incomplete or "
    "wrong. A qualified staff member must review the source document before relying "
    "on any output for compliance decisions."
)


@dataclass(frozen=True)
class Settings:
    """Immutable settings snapshot resolved from the environment."""

    engine: str = "local"
    default_max_sentences: int = 5
    llm_model: str | None = None
    llm_api_base: str | None = None

    @classmethod
    def from_env(cls) -> Settings:
        engine = os.getenv("SUMMARISER_ENGINE", "local").strip().lower() or "local"
        if engine not in {"local", "llm"}:
            raise ValueError(
                f"SUMMARISER_ENGINE must be 'local' or 'llm', got {engine!r}"
            )
        try:
            max_sentences = int(os.getenv("SUMMARISER_MAX_SENTENCES", "5"))
        except ValueError as exc:  # pragma: no cover - defensive
            raise ValueError("SUMMARISER_MAX_SENTENCES must be an integer") from exc
        if max_sentences < 1:
            raise ValueError("SUMMARISER_MAX_SENTENCES must be >= 1")
        return cls(
            engine=engine,
            default_max_sentences=max_sentences,
            llm_model=os.getenv("SUMMARISER_LLM_MODEL") or None,
            llm_api_base=os.getenv("SUMMARISER_LLM_API_BASE") or None,
        )
