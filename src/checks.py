"""Step 3: prove the database still agrees with the zip files."""
import sys
from collections import Counter

from src.db import connect
from src.load_raw import find_archives, read_rows


def run_checks(conn, archives) -> list[tuple]:
    results = []

    def check(name, passed, detail, warn_only=False):
        results.append(("PASS" if passed else "WARN" if warn_only else "FAIL", name, detail))

    def one(sql):
        return conn.execute(sql).fetchone()[0]

    rows, late, products = 0, 0, Counter()
    for archive in archives:
        for row in read_rows(archive):
            rows += 1
            late += row["Timely response?"].strip() == "No"
            products[row["Product"].strip()] += 1

    raw = one("SELECT COUNT(*) FROM raw.complaints")
    unique = one("SELECT COUNT(DISTINCT complaint_id) FROM raw.complaints")
    fact = one("SELECT COUNT(*) FROM mart.fact_complaint")
    raw_late = one("SELECT COUNT(*) FROM raw.complaints WHERE timely_response = 'No'")
    raw_products = dict(conn.execute("SELECT product, COUNT(*) FROM raw.complaints GROUP BY product").fetchall())
    check("Raw rows match the zip files", raw == rows, f"{raw:,} vs {rows:,}")
    check("Late replies match the zip files", raw_late == late, f"{raw_late:,} vs {late:,}")
    check("Every product total matches", raw_products == dict(products), f"{len(products)} products")
    check("No complaint appears twice", raw == unique, f"{raw - unique:,} repeats", warn_only=True)
    check("Fact table has each complaint once", fact == unique, f"{fact:,} vs {unique:,}")
    negative = one("SELECT COUNT(*) FROM mart.fact_complaint WHERE days_to_company < 0")
    check("No complaint was sent before it was received", negative == 0, f"{negative:,} rows", warn_only=True)
    unknown = one("SELECT COUNT(*) FROM mart.fact_complaint WHERE is_late IS NULL OR is_finished IS NULL")
    check("Every complaint has a response status", unknown == 0, f"{unknown:,} missing", warn_only=True)
    return results


def main() -> None:
    print("Re-reading the zip files to compare them with the database...")
    with connect() as conn:
        results = run_checks(conn, find_archives())
        sizes = [(t, conn.execute(f"SELECT COUNT(*) FROM mart.{t}").fetchone()[0])
                 for t in ("fact_complaint", "dim_company", "dim_product", "dim_issue", "dim_date")]
    print()
    for status, name, detail in results:
        print(f"[{status}] {name}: {detail}")
    print()
    for table, count in sizes:
        print(f"{table:<16}{count:>12,} rows")
    if any(status == "FAIL" for status, _, _ in results):
        sys.exit("\nAt least one check failed. Do not continue until it is fixed.")


if __name__ == "__main__":
    main()
