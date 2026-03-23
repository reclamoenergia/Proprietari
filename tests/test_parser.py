from pathlib import Path

from proprietari.exporter import build_output_frames
from proprietari.parser import extract_expected_owner_count, extract_parcel_metadata, parse_visura_text

SAMPLE_TEXT = """
Agenzia delle Entrate
Visura attuale per immobile
Immobile di catasto terreni
Comune: Roma
Foglio: 12
Particella: 34
Intestazione attuale dell'immobile - totale intestati: 2
1) ROSSI MARIO
Codice Fiscale: RSSMRA80A01H501U
Nato a ROMA (RM) il 01/01/1980
Proprietà per 1/2 - Regime: bene personale
Usufrutto per 1/4
2) BIANCHI ANNA
Codice Fiscale: BNCNNA85B41H501T
Nato a MILANO (MI) il 02/02/1985
Proprietà per 1/2
Servizi catastali
"""


def test_extract_parcel_metadata() -> None:
    parcel = extract_parcel_metadata(SAMPLE_TEXT)
    assert parcel.comune == "Roma"
    assert parcel.foglio == "12"
    assert parcel.particella == "34"


def test_extract_expected_owner_count() -> None:
    assert extract_expected_owner_count(SAMPLE_TEXT) == 2


def test_multiple_rights_generate_multiple_rows() -> None:
    parsed = parse_visura_text(SAMPLE_TEXT, "sample.pdf", Path("sample.pdf"))
    intestatari_df, particelle_df, anomalie_df = build_output_frames(
        [parsed], {("ROMA", "12", "34"): "1"}, []
    )

    assert len(parsed.owners) == 2
    assert len(intestatari_df.index) == 3
    assert particelle_df.iloc[0]["num_intestatari"] == 2
    assert particelle_df.iloc[0]["num_righe_intestatari"] == 3
    assert anomalie_df.empty
