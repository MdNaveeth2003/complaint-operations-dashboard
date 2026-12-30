"""First look at the downloaded complaint files. Uses only built-in Python, so nothing to install."""
import csv
import io
import zipfile
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
SAMPLE_ROWS = 200


def main() -> None:
    csv.field_size_limit(10_000_000)  # some complaints are very long
    archives = sorted((DATA / "raw").glob("*.zip"))
    if not archives:
        raise SystemExit(f"No zip files found in {DATA / 'raw'}")

    for archive in archives:
        with zipfile.ZipFile(archive) as zipped:
            names = [n for n in zipped.namelist() if n.lower().endswith(".csv") and "__MACOSX" not in n]
            print(f"\n{archive.name}: {archive.stat().st_size / 1e6:,.0f} MB, contains {names or zipped.namelist()}")
            for name in names:
                with zipped.open(name) as raw:
                    reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace", newline=""))
                    columns, rows, filled, sample = reader.fieldnames, 0, Counter(), []
                    values = {c: Counter() for c in columns if c.lower() in (
                        "product", "timely response?", "company response to consumer", "submitted via")}
                    dates = {c: [None, None] for c in columns if c.lower().startswith("date")}
                    for row in reader:
                        rows += 1
                        filled.update(c for c in columns if row[c])
                        for c in values:
                            values[c][row[c]] += 1
                        for c, span in dates.items():
                            if row[c]:
                                span[0] = min(span[0] or row[c], row[c])
                                span[1] = max(span[1] or row[c], row[c])
                        if len(sample) < SAMPLE_ROWS:
                            sample.append(row)
                print(f"  {name}: {rows:,} rows")
                for c in columns:
                    print(f"    {c:<32}{100 * filled[c] / max(rows, 1):>6.1f}% filled")
                for c, span in dates.items():
                    print(f"  {c}: first and last as text {span}")
                for c, counts in values.items():
                    print(f"  {c}: {counts.most_common(12)}")
                target = DATA / f"sample_{Path(name).stem}.csv"
                with open(target, "w", encoding="utf-8", newline="") as out:
                    writer = csv.DictWriter(out, fieldnames=columns, extrasaction="ignore")
                    writer.writeheader()
                    writer.writerows(sample)
                print(f"  Saved {len(sample)} rows to data/{target.name}")


if __name__ == "__main__":
    main()
