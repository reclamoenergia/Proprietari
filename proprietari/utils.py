from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any


def setup_logging(log_path: Path | None = None) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path, encoding="utf-8"))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=handlers,
        force=True,
    )


def maybe_int(value: str | None) -> int | None:
    if value is None:
        return None
    cleaned = re.sub(r"\s+", "", value)
    return int(cleaned) if cleaned.isdigit() else None


def normalize_key_fragment(value: str | None) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", value.strip().upper())


def sort_key_mixed(value: str | None) -> tuple[int, Any]:
    normalized = normalize_key_fragment(value)
    if not normalized:
        return (2, "")
    if normalized.isdigit():
        return (0, int(normalized))
    match = re.fullmatch(r"(\d+)([A-Z]+)", normalized)
    if match:
        return (1, (int(match.group(1)), match.group(2)))
    return (2, normalized)


def split_person_name(denominazione: str) -> tuple[str | None, str | None]:
    tokens = denominazione.split()
    if len(tokens) >= 2:
        return tokens[0], " ".join(tokens[1:])
    return None, None
