from __future__ import annotations

from pathlib import Path

from proprietari.anomalies import build_anomaly
from proprietari.models import AnomalyRecord, ParsedVisura
from proprietari.utils import normalize_key_fragment, sort_key_mixed


def assign_id_parts(parsed_visure: list[ParsedVisura], mapping_file: Path | None) -> tuple[dict[tuple[str, str, str], str], list[AnomalyRecord], str]:
    if mapping_file:
        return _assign_from_mapping(parsed_visure, mapping_file)
    return _assign_generated(parsed_visure)


def _assign_from_mapping(parsed_visure: list[ParsedVisura], mapping_file: Path) -> tuple[dict[tuple[str, str, str], str], list[AnomalyRecord], str]:
    frame = _read_mapping_file(mapping_file)
    required = {"id_part", "comune", "foglio", "particella"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Mapping file is missing required columns: {sorted(missing)}")

    mapping = {
        _parcel_key(getattr(row, "comune"), getattr(row, "foglio"), getattr(row, "particella")): str(getattr(row, "id_part"))
        for row in frame.itertuples(index=False)
    }

    anomalies: list[AnomalyRecord] = []
    assigned: dict[tuple[str, str, str], str] = {}

    for visura in parsed_visure:
        key = _parcel_key(visura.parcel.comune, visura.parcel.foglio, visura.parcel.particella)
        if key in mapping:
            assigned[key] = mapping[key]
        else:
            anomalies.append(
                build_anomaly(
                    visura.file_pdf,
                    "mapping_id_not_found",
                    "Mapping file provided but no matching id_part was found.",
                    visura.parcel,
                )
            )

    return assigned, anomalies, f"mapping file: {mapping_file}"


def _assign_generated(parsed_visure: list[ParsedVisura]) -> tuple[dict[tuple[str, str, str], str], list[AnomalyRecord], str]:
    unique_keys = {
        _parcel_key(visura.parcel.comune, visura.parcel.foglio, visura.parcel.particella)
        for visura in parsed_visure
    }
    ordered = sorted(
        unique_keys,
        key=lambda key: (
            key[0],
            sort_key_mixed(key[1]),
            sort_key_mixed(key[2]),
        ),
    )
    assigned = {key: str(index) for index, key in enumerate(ordered, start=1)}
    return assigned, [], "generated ids"


def _read_mapping_file(mapping_file: Path):
    try:
        import pandas as pd  # type: ignore
    except ModuleNotFoundError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError("Reading a mapping file requires pandas to be installed.") from exc

    suffix = mapping_file.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(mapping_file)
    elif suffix in {".xlsx", ".xlsm", ".xls"}:
        frame = pd.read_excel(mapping_file)
    else:
        raise ValueError("Mapping file must be CSV or Excel.")

    frame.columns = [str(column).strip().lower() for column in frame.columns]
    for column in ["comune", "foglio", "particella"]:
        frame[column] = frame[column].astype(str).map(normalize_key_fragment)
    return frame


def _parcel_key(comune: str | None, foglio: str | None, particella: str | None) -> tuple[str, str, str]:
    return (
        normalize_key_fragment(comune),
        normalize_key_fragment(foglio),
        normalize_key_fragment(particella),
    )
