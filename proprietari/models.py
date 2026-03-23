from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(slots=True)
class ParcelMetadata:
    comune: Optional[str] = None
    foglio: Optional[str] = None
    particella: Optional[str] = None


@dataclass(slots=True)
class RightRecord:
    diritto: Optional[str]
    descrizione_diritto: str
    quota_num: Optional[int]
    quota_den: Optional[int]
    regime: Optional[str] = None
    ordine_diritto: int = 1


@dataclass(slots=True)
class OwnerRecord:
    denominazione: str
    codice_fiscale: Optional[str] = None
    cognome: Optional[str] = None
    nome: Optional[str] = None
    luogo_nascita: Optional[str] = None
    prov_nascita: Optional[str] = None
    data_nascita: Optional[str] = None
    rights: list[RightRecord] = field(default_factory=list)
    ordine_intestatario: int = 1


@dataclass(slots=True)
class AnomalyRecord:
    file_pdf: str
    tipo_anomalia: str
    dettaglio: str
    comune: Optional[str] = None
    foglio: Optional[str] = None
    particella: Optional[str] = None


@dataclass(slots=True)
class ParsedVisura:
    file_pdf: str
    source_path: Path
    text: str
    lines: list[str]
    parcel: ParcelMetadata
    expected_owner_count: Optional[int]
    owners: list[OwnerRecord] = field(default_factory=list)
    anomalies: list[AnomalyRecord] = field(default_factory=list)
    filename_warning: Optional[str] = None

    @property
    def parsed_owner_count(self) -> int:
        return len(self.owners)
