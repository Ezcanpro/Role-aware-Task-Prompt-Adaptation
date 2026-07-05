from __future__ import annotations

import json


def render_value(value) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, indent=2)
    return "" if value is None else str(value)


def render_units(units: dict, selected: list[str]) -> str:
    lines = []
    for key in selected:
        value = units.get(key)
        if value in (None, "", [], {}):
            continue
        lines.append(f"- {key.replace('_', ' ').title()}: {render_value(value)}")
    return "\n".join(lines) if lines else "- No additional context available."


def summarize_prompt(prompt: str, max_chars: int = 220) -> str:
    compact = " ".join(prompt.split())
    return compact if len(compact) <= max_chars else compact[: max_chars - 3] + "..."
