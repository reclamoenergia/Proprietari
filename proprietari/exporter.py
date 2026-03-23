from __future__ import annotations

from pathlib import Path
from typing import Any

from proprietari.models import AnomalyRecord, ParsedVisura
from proprietari.utils import normalize_key_fragment

try:
    import pandas as pd  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - exercised indirectly in this environment
    pd = None


class _SimpleILoc:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self._rows = rows

    def __getitem__(self, index: int) -> dict[str, object]:
        return self._rows[index]


class SimpleDataFrame:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self._rows = rows
        self.iloc = _SimpleILoc(rows)

    @property
    def index(self) -> range:
        return range(len(self._rows))

    @property
    def empty(self) -> bool:
        return not self._rows

    def to_excel(self, *_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("Excel export requires pandas and openpyxl to be installed.")


def _frame(rows: list[dict[str, object]]):
    if pd is not None:
        return pd.DataFrame(rows)
    return SimpleDataFrame(rows)


def build_output_frames(
    parsed_visure: list[ParsedVisura],
    id_parts: dict[tuple[str, str, str], str],
    extra_anomalies: list[AnomalyRecord],
):
    intestatari_rows: list[dict[str, object]] = []
    parcel_rows: dict[tuple[str, str, str], dict[str, object]] = {}
    anomalies_rows: list[dict[str, object]] = []

    for visura in parsed_visure:
        parcel_key = (
            normalize_key_fragment(visura.parcel.comune),
            normalize_key_fragment(visura.parcel.foglio),
            normalize_key_fragment(visura.parcel.particella),
        )
        id_part = id_parts.get(parcel_key)

        owner_names_seen: set[str] = set()
        generated_rows = 0
        for owner in visura.owners:
            owner_names_seen.add(owner.denominazione)
            for right in owner.rights:
                intestatari_rows.append(
                    {
                        "id_part": id_part,
                        "comune": visura.parcel.comune,
                        "foglio": visura.parcel.foglio,
                        "particella": visura.parcel.particella,
                        "denominazione": owner.denominazione,
                        "codice_fiscale": owner.codice_fiscale,
                        "cognome": owner.cognome,
                        "nome": owner.nome,
                        "luogo_nascita": owner.luogo_nascita,
                        "prov_nascita": owner.prov_nascita,
                        "data_nascita": owner.data_nascita,
                        "diritto": right.diritto,
                        "descrizione_diritto": right.descrizione_diritto,
                        "quota_num": right.quota_num,
                        "quota_den": right.quota_den,
                        "regime": right.regime,
                        "ordine_intestatario": owner.ordine_intestatario,
                        "ordine_diritto": right.ordine_diritto,
                        "file_pdf": visura.file_pdf,
                    }
                )
                generated_rows += 1

        parcel_rows[parcel_key] = {
            "id_part": id_part,
            "comune": visura.parcel.comune,
            "foglio": visura.parcel.foglio,
            "particella": visura.parcel.particella,
            "num_intestatari": len(owner_names_seen),
            "num_righe_intestatari": generated_rows,
            "file_pdf": visura.file_pdf,
        }

        anomalies = list(visura.anomalies)
        if visura.filename_warning:
            anomalies.append(
                AnomalyRecord(
                    file_pdf=visura.file_pdf,
                    tipo_anomalia="filename_inconsistency_warning",
                    dettaglio=visura.filename_warning,
                    comune=visura.parcel.comune,
                    foglio=visura.parcel.foglio,
                    particella=visura.parcel.particella,
                )
            )
        for anomaly in anomalies:
            anomalies_rows.append(anomaly.__dict__)

    for anomaly in extra_anomalies:
        anomalies_rows.append(anomaly.__dict__)

    intestatari_df = _frame(intestatari_rows)
    particelle_df = _frame(list(parcel_rows.values()))
    anomalie_df = _frame(anomalies_rows)

    return intestatari_df, particelle_df, anomalie_df


def export_workbook(
    output_file: Path,
    intestatari_df,
    particelle_df,
    anomalie_df,
) -> None:
    if pd is None:
        raise RuntimeError("Workbook export requires pandas and openpyxl to be installed.")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        intestatari_df.to_excel(writer, sheet_name="Intestatari", index=False)
        particelle_df.to_excel(writer, sheet_name="Particelle", index=False)
        anomalie_df.to_excel(writer, sheet_name="Anomalie", index=False)
