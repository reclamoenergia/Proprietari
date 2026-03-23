from pathlib import Path

from proprietari.mapper import assign_id_parts
from proprietari.models import ParcelMetadata, ParsedVisura


def _visura(file_name: str, comune: str, foglio: str, particella: str) -> ParsedVisura:
    return ParsedVisura(
        file_pdf=file_name,
        source_path=Path(file_name),
        text="",
        lines=[],
        parcel=ParcelMetadata(comune=comune, foglio=foglio, particella=particella),
        expected_owner_count=None,
    )


def test_auto_assignment_uses_deterministic_sorting() -> None:
    visure = [
        _visura("b.pdf", "Roma", "10", "2"),
        _visura("a.pdf", "Anzio", "2", "11"),
        _visura("c.pdf", "Roma", "2", "10"),
    ]

    assigned, anomalies, mode = assign_id_parts(visure, None)

    assert anomalies == []
    assert mode == "generated ids"
    assert assigned[("ANZIO", "2", "11")] == "1"
    assert assigned[("ROMA", "2", "10")] == "2"
    assert assigned[("ROMA", "10", "2")] == "3"
