"""Step 1: copy the complaint zip files into raw.complaints without unzipping them."""
import csv
import io
import zipfile
from pathlib import Path

from src.db import ROOT, connect, run_sql_file

RAW_FOLDER = ROOT / "data" / "raw"

COLUMNS = {
    "Date received": "date_received", "Product": "product", "Sub-product": "sub_product",
    "Issue": "issue", "Sub-issue": "sub_issue", "Consumer complaint narrative": "narrative",
    "Company public response": "public_response", "Company": "company", "State": "state",
    "ZIP code": "zip_code", "Tags": "tags", "Submitted via": "submitted_via",
    "Date sent to company": "date_sent", "Company response to consumer": "company_response",
    "Timely response?": "timely_response", "Complaint ID": "complaint_id",
}


def find_archives(folder: Path = RAW_FOLDER) -> list[Path]:
    archives = sorted(folder.glob("*.zip"))
    if not archives:
        raise SystemExit(f"No zip files in {folder}. See data/README.md.")
    return archives


def read_rows(archive: Path):
    """Yield one dictionary per complaint. Reading row by row keeps memory use low."""
    csv.field_size_limit(10_000_000)
    with zipfile.ZipFile(archive) as zipped:
        for name in zipped.namelist():
            if not name.lower().endswith(".csv") or "__MACOSX" in name:
                continue
            with zipped.open(name) as file:
                reader = csv.DictReader(io.TextIOWrapper(file, encoding="utf-8-sig", newline=""))
                missing = set(COLUMNS) - set(reader.fieldnames or [])
                if missing:
                    raise SystemExit(f"{archive.name} is missing columns: {sorted(missing)}")
                yield from reader


def load(conn, archives: list[Path]) -> int:
    run_sql_file(conn, "01_raw.sql")
    statement = f"COPY raw.complaints (source_file, {', '.join(COLUMNS.values())}) FROM STDIN"
    total = 0
    with conn.cursor() as cursor, cursor.copy(statement) as copy:
        for archive in archives:
            count = 0
            for row in read_rows(archive):
                # An empty box in the CSV becomes NULL. NUL characters are not allowed in PostgreSQL text.
                copy.write_row([archive.name] + [row[c].replace("\x00", "").strip() or None for c in COLUMNS])
                count += 1
            print(f"  {archive.name}: {count:,} rows")
            total += count
    return total


def main() -> None:
    archives = find_archives()
    print("Loading into PostgreSQL (this can take a few minutes)...")
    with connect() as conn:
        total = load(conn, archives)
    print(f"Done: raw.complaints has {total:,} rows.")


if __name__ == "__main__":
    main()
