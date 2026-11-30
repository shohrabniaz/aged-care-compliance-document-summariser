"""Render a :class:`SummaryResponse` as a human-readable Markdown report."""

from __future__ import annotations

from .models import Category, SummaryResponse

_CATEGORY_HEADINGS = {
    Category.OBLIGATION.value: "Key obligations",
    Category.RISK.value: "Risks",
    Category.DEADLINE.value: "Deadlines",
    Category.RESPONSIBILITY.value: "Responsibilities",
    Category.ACTION.value: "Action items",
}


def render_markdown(result: SummaryResponse) -> str:
    """Produce a Markdown compliance brief from a structured result."""

    lines: list[str] = [f"# Compliance summary: {result.title}", ""]
    lines.append(f"*Engine: {result.engine} · sentences analysed: {result.sentence_count}*")
    lines.append("")

    lines.append("## Summary")
    if result.summary:
        lines.extend(f"- {sentence}" for sentence in result.summary)
    else:
        lines.append("_No content to summarise._")
    lines.append("")

    for category_value, heading in _CATEGORY_HEADINGS.items():
        items = [f for f in result.findings if f.category == category_value]
        count = result.counts.get(category_value, 0)
        lines.append(f"## {heading} ({count})")
        if not items:
            lines.append("_None detected._")
        else:
            for finding in items:
                suffix = f" _(deadline: {finding.evidence})_" if finding.evidence else ""
                lines.append(f"- {finding.text}{suffix}")
        lines.append("")

    lines.append("---")
    lines.append(f"> {result.disclaimer}")
    lines.append("")
    return "\n".join(lines)
