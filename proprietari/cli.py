from __future__ import annotations

import argparse
import logging
from pathlib import Path

from proprietari.exporter import build_output_frames, export_workbook
from proprietari.mapper import assign_id_parts
from proprietari.parser import parse_visura_text
from proprietari.pdf_reader import extract_text_from_pdf
from proprietari.utils import setup_logging

LOGGER = logging.getLogger(__name__)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Extract Sister visure ownership data into Excel.")
    parser.add_argument("--input-folder", required=True, help="Folder containing Sister PDF visure.")
    parser.add_argument("--output-file", help="Output workbook path (.xlsx). Defaults to proprietari.xlsx in the input folder.")
    parser.add_argument("--mapping-file", help="Optional CSV/XLSX file with id_part, comune, foglio, particella columns.")
    parser.add_argument("--log-file", help="Optional explicit log file path. Defaults next to the output workbook.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    input_folder = Path(args.input_folder).expanduser().resolve()
    if not input_folder.is_dir():
        raise SystemExit(f"Input folder does not exist: {input_folder}")

    output_file = (
        Path(args.output_file).expanduser().resolve()
        if args.output_file
        else input_folder / "proprietari.xlsx"
    )
    log_file = Path(args.log_file).expanduser().resolve() if args.log_file else output_file.with_suffix(".log")
    mapping_file = Path(args.mapping_file).expanduser().resolve() if args.mapping_file else None

    setup_logging(log_file)

    pdf_files = sorted(input_folder.glob("*.pdf"))
    LOGGER.info("Found %s PDF files in %s", len(pdf_files), input_folder)

    parsed_visure = []
    for pdf_file in pdf_files:
        LOGGER.info("Processing %s", pdf_file.name)
        try:
            text = extract_text_from_pdf(pdf_file)
            parsed_visure.append(parse_visura_text(text=text, file_pdf=pdf_file.name, source_path=pdf_file))
        except Exception as exc:  # noqa: BLE001 - batch processing must continue
            LOGGER.exception("Failed to process %s", pdf_file.name)
            from proprietari.models import AnomalyRecord, ParcelMetadata, ParsedVisura

            parsed_visure.append(
                ParsedVisura(
                    file_pdf=pdf_file.name,
                    source_path=pdf_file,
                    text="",
                    lines=[],
                    parcel=ParcelMetadata(),
                    expected_owner_count=None,
                    anomalies=[
                        AnomalyRecord(
                            file_pdf=pdf_file.name,
                            tipo_anomalia="pdf_processing_error",
                            dettaglio=str(exc),
                        )
                    ],
                )
            )

    id_parts, mapping_anomalies, mapping_mode = assign_id_parts(parsed_visure, mapping_file)
    intestatari_df, particelle_df, anomalie_df = build_output_frames(parsed_visure, id_parts, mapping_anomalies)
    export_workbook(output_file, intestatari_df, particelle_df, anomalie_df)

    LOGGER.info("Mapping mode: %s", mapping_mode)
    LOGGER.info("Parcels found: %s", len(particelle_df.index))
    LOGGER.info("Owner-right rows generated: %s", len(intestatari_df.index))
    LOGGER.info("Anomalies recorded: %s", len(anomalie_df.index))
    LOGGER.info("Workbook saved to: %s", output_file)
    LOGGER.info("Log saved to: %s", log_file)

    return 0
