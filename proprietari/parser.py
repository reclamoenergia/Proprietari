from __future__ import annotations

import logging
import re
from pathlib import Path

from proprietari.anomalies import build_anomaly
from proprietari.models import OwnerRecord, ParcelMetadata, ParsedVisura, RightRecord
from proprietari.normalizer import normalize_text
from proprietari.utils import split_person_name

LOGGER = logging.getLogger(__name__)

EXPECTED_COUNT_RE = re.compile(
    r"Intestazione attuale dell'immobile\s*-\s*totale intestati:\s*(\d+)",
    re.IGNORECASE,
)
COMUNE_RE = re.compile(r"Comune\s*[:\-]?\s*([A-ZÀ-ÿ' ]{2,})", re.IGNORECASE)
FOGLIO_RE = re.compile(r"Foglio\s*[:\-]?\s*([A-Z0-9/]+)", re.IGNORECASE)
PARTICELLA_RE = re.compile(r"Particella\s*[:\-]?\s*([A-Z0-9/]+)", re.IGNORECASE)
CF_RE = re.compile(r"Codice\s+Fiscale\s*[:\-]?\s*([A-Z0-9]{11,16})", re.IGNORECASE)
BIRTH_RE = re.compile(
    r"Nato\s+a\s+(.+?)\s*\(([^)]+)\)\s+il\s+(\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)
RIGHT_LINE_RE = re.compile(
    r"^(?P<descr>(?P<diritto>[A-Za-zÀ-ÿ' ]+?)(?:\s+per\s+(?P<num>\d+)\/(?P<den>\d+))?)(?:\s*-\s*Regime:\s*(?P<regime>.+))?$",
    re.IGNORECASE,
)
OWNER_START_RE = re.compile(r"^\d+\)\s+|^Soggetto\s+\d+\s*-\s*", re.IGNORECASE)
TERMINATOR_PATTERNS = (
    "Servizi catastali",
    "* Fine visura",
    "Dati derivanti",
    "Visura telematica",
)


def parse_visura_text(text: str, file_pdf: str, source_path: Path) -> ParsedVisura:
    normalized = normalize_text(text)
    parcel = extract_parcel_metadata(normalized.full_text)
    parsed = ParsedVisura(
        file_pdf=file_pdf,
        source_path=source_path,
        text=normalized.full_text,
        lines=normalized.lines,
        parcel=parcel,
        expected_owner_count=extract_expected_owner_count(normalized.full_text),
    )

    if not parcel.comune or not parcel.foglio or not parcel.particella:
        parsed.anomalies.append(
            build_anomaly(
                file_pdf,
                "missing_parcel_metadata",
                "Comune, foglio, or particella could not be fully extracted from PDF text.",
                parcel,
            )
        )

    ownership_lines = extract_ownership_section(normalized.lines)
    if not ownership_lines:
        parsed.anomalies.append(
            build_anomaly(
                file_pdf,
                "missing_ownership_block",
                "Could not locate the 'Intestazione attuale dell'immobile' block.",
                parcel,
            )
        )
        return parsed

    owners = parse_owner_blocks(ownership_lines)
    parsed.owners.extend(owners)

    if parsed.expected_owner_count is not None and parsed.expected_owner_count != parsed.parsed_owner_count:
        parsed.anomalies.append(
            build_anomaly(
                file_pdf,
                "owner_count_mismatch",
                f"Expected {parsed.expected_owner_count} owners but parsed {parsed.parsed_owner_count} owner blocks.",
                parcel,
            )
        )

    if not parsed.owners:
        parsed.anomalies.append(
            build_anomaly(
                file_pdf,
                "parsing_incomplete",
                "Ownership section was found but no owner-right rows were parsed.",
                parcel,
            )
        )

    return parsed


def extract_expected_owner_count(text: str) -> int | None:
    match = EXPECTED_COUNT_RE.search(text)
    return int(match.group(1)) if match else None


def extract_parcel_metadata(text: str) -> ParcelMetadata:
    comune = _search_group(COMUNE_RE, text)
    foglio = _search_group(FOGLIO_RE, text)
    particella = _search_group(PARTICELLA_RE, text)

    if not (comune and foglio and particella):
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if "Immobile di catasto terreni" in line:
                block = " ".join(lines[index : index + 8])
                comune = comune or _search_group(COMUNE_RE, block)
                foglio = foglio or _search_group(FOGLIO_RE, block)
                particella = particella or _search_group(PARTICELLA_RE, block)
                break

    return ParcelMetadata(comune=comune, foglio=foglio, particella=particella)


def extract_ownership_section(lines: list[str]) -> list[str]:
    start_index: int | None = None
    for index, line in enumerate(lines):
        if "Intestazione attuale dell'immobile" in line:
            start_index = index + 1
            break

    if start_index is None:
        return []

    section: list[str] = []
    for line in lines[start_index:]:
        if any(pattern in line for pattern in TERMINATOR_PATTERNS):
            break
        section.append(line)
    return section


def parse_owner_blocks(lines: list[str]) -> list[OwnerRecord]:
    blocks: list[list[str]] = []
    current: list[str] = []

    for line in lines:
        if OWNER_START_RE.match(line) and current:
            blocks.append(current)
            current = [line]
        else:
            current.append(line)
    if current:
        blocks.append(current)

    owners: list[OwnerRecord] = []
    for order, block in enumerate(blocks, start=1):
        owner = parse_owner_block(block, order)
        if owner:
            owners.append(owner)
        else:
            LOGGER.debug("Skipped unparsable owner block: %s", block)
    return owners


def parse_owner_block(block: list[str], ordine_intestatario: int) -> OwnerRecord | None:
    if not block:
        return None

    first_line = OWNER_START_RE.sub("", block[0]).strip(" -")
    denominazione = first_line
    codice_fiscale = None
    luogo_nascita = None
    prov_nascita = None
    data_nascita = None
    rights: list[RightRecord] = []

    for line in block[1:]:
        if codice_fiscale is None:
            cf_match = CF_RE.search(line)
            if cf_match:
                codice_fiscale = cf_match.group(1)
                continue

        if luogo_nascita is None:
            birth_match = BIRTH_RE.search(line)
            if birth_match:
                luogo_nascita = birth_match.group(1).strip()
                prov_nascita = birth_match.group(2).strip()
                data_nascita = birth_match.group(3)
                continue

        parsed_right = parse_right_line(line, len(rights) + 1)
        if parsed_right:
            rights.append(parsed_right)

    if not rights:
        synthetic = parse_right_line("Proprietà", 1)
        if synthetic:
            rights.append(synthetic)

    cognome, nome = split_person_name(denominazione)

    return OwnerRecord(
        denominazione=denominazione,
        codice_fiscale=codice_fiscale,
        cognome=cognome,
        nome=nome,
        luogo_nascita=luogo_nascita,
        prov_nascita=prov_nascita,
        data_nascita=data_nascita,
        rights=rights,
        ordine_intestatario=ordine_intestatario,
    )


def parse_right_line(line: str, ordine_diritto: int) -> RightRecord | None:
    line = line.strip("; ")
    if not line:
        return None
    match = RIGHT_LINE_RE.match(line)
    if not match:
        return None

    diritto = match.group("diritto").strip()
    quota_num = int(match.group("num")) if match.group("num") else None
    quota_den = int(match.group("den")) if match.group("den") else None
    regime = match.group("regime").strip() if match.group("regime") else None

    return RightRecord(
        diritto=diritto,
        descrizione_diritto=match.group("descr").strip(),
        quota_num=quota_num,
        quota_den=quota_den,
        regime=regime,
        ordine_diritto=ordine_diritto,
    )


def _search_group(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return match.group(1).strip() if match else None
