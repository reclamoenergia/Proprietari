# proprietari

`proprietari` is a standalone Python CLI tool for parsing **text-based Sister cadastral visure PDF reports** and exporting parcel ownership data into a structured Excel workbook.

The project is designed for a Windows-friendly workflow and can later be packaged as a standalone executable. It is **not** a QGIS plugin and does **not** implement OCR.

## What the tool does

The tool:

1. reads every PDF in a user-selected folder;
2. extracts `comune`, `foglio`, and `particella` **from PDF content only**;
3. parses the `Intestazione attuale dell'immobile` section with a line-oriented state machine;
4. creates **one output row for every parcel / owner / right combination**;
5. optionally reuses existing `id_part` values from a CSV/XLSX mapping file;
6. otherwise generates deterministic `id_part` values by sorting parcels;
7. produces an `.xlsx` workbook plus a structured log file.

## Important constraints

- **No OCR**.
- **No image-based extraction**.
- **No filename-driven metadata extraction**.
- Filenames may only be used later for warnings or consistency checks.

## Inputs

### Required

- A folder containing Sister-style visure PDFs.

### Optional mapping file

A CSV or XLSX file with at least these columns:

- `id_part`
- `comune`
- `foglio`
- `particella`

If present, matching rows provide the final `id_part` values.
If absent, the tool auto-generates `id_part = 1..N` after sorting parcels by:

1. `comune` ascending alphabetically;
2. `foglio` ascending, numeric when possible;
3. `particella` ascending, numeric when possible.

## Output workbook

The generated workbook contains at least these sheets:

### 1. `Intestatari`

One row per owner-right combination with columns:

- `id_part`
- `comune`
- `foglio`
- `particella`
- `denominazione`
- `codice_fiscale`
- `cognome`
- `nome`
- `luogo_nascita`
- `prov_nascita`
- `data_nascita`
- `diritto`
- `descrizione_diritto`
- `quota_num`
- `quota_den`
- `regime`
- `ordine_intestatario`
- `ordine_diritto`
- `file_pdf`

### 2. `Particelle`

One row per unique parcel with columns:

- `id_part`
- `comune`
- `foglio`
- `particella`
- `num_intestatari`
- `num_righe_intestatari`
- `file_pdf`

### 3. `Anomalie`

Warnings and parsing anomalies such as:

- missing parcel metadata;
- missing ownership block;
- expected owner count mismatch;
- incomplete parsing;
- missing mapping match;
- per-file processing errors.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```bash
python main.py --input-folder "C:\path\to\pdfs" --output-file "C:\path\to\proprietari.xlsx"
```

With an optional mapping file:

```bash
python main.py \
  --input-folder "C:\path\to\pdfs" \
  --output-file "C:\path\to\proprietari.xlsx" \
  --mapping-file "C:\path\to\mapping.xlsx"
```

If `--output-file` is omitted, the tool writes `proprietari.xlsx` inside the input folder.
A `.log` file is also written next to the workbook by default.

## Project structure

```text
proprietari/
  README.md
  requirements.txt
  main.py
  proprietari/
    __init__.py
    anomalies.py
    cli.py
    exporter.py
    mapper.py
    models.py
    normalizer.py
    parser.py
    pdf_reader.py
    utils.py
  tests/
    test_mapper.py
    test_normalizer.py
    test_parser.py
```

## Parser design

The first implementation follows a robust staged pipeline:

1. native PDF text extraction with `pypdf`;
2. line-preserving normalization;
3. metadata extraction with focused regular expressions;
4. owner-count extraction from the Sister heading;
5. ownership block isolation;
6. owner parsing using a state-machine-like block splitter;
7. right/quota explosion into normalized output rows;
8. Excel export with separate anomaly reporting.

This keeps the code modular and easy to improve as more real-world Sister samples are collected.

## Packaging as a Windows executable later

The code is already organized as a CLI-first application, which makes PyInstaller packaging straightforward. A typical next step would be:

```bash
pyinstaller --onefile --name proprietari main.py
```

For a production Windows release, consider adding:

- an application icon;
- a sample configuration file;
- better filename consistency warnings;
- broader parsing coverage for additional Sister layout variants.

## Testing

Minimal tests are included for:

- text normalization;
- parcel metadata extraction;
- owner-count extraction;
- row explosion for multiple rights;
- deterministic auto-assignment of `id_part`.
