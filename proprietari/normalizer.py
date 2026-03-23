from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(slots=True)
class NormalizedText:
    full_text: str
    lines: list[str]


_WHITESPACE_RE = re.compile(r"[ \t]+")


def normalize_text(text: str) -> NormalizedText:
    """Normalize Sister text while keeping line structure for state-machine parsing."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized_lines: list[str] = []

    for raw_line in text.split("\n"):
        line = raw_line.replace("\u00a0", " ").strip()
        line = _WHITESPACE_RE.sub(" ", line)
        if line:
            normalized_lines.append(line)

    return NormalizedText(full_text="\n".join(normalized_lines), lines=normalized_lines)
