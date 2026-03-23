from __future__ import annotations

from pathlib import Path


def extract_text_from_pdf(path: Path) -> str:
    """Extract text from all PDF pages using native text extraction only."""
    try:
        from pypdf import PdfReader  # type: ignore
    except ModuleNotFoundError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError("PDF extraction requires pypdf to be installed.") from exc

    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages)
