from __future__ import annotations

import re


def extract_python_code(text: str) -> str:
    if not text:
        return ""
    match = re.search(r"```(?:python|py)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    match = re.search(r"(^|\n)(def\s+\w+\s*\(.*)", text, re.DOTALL)
    if match:
        return match.group(2).strip()
    return text.strip()
