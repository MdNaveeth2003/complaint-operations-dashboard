"""Runs the pipeline on five invented complaints where we know every answer."""
import csv
import io
import zipfile

import pytest

from src.checks import run_checks
from src.db import connect, run_sql_file
from src.load_raw import COLUMNS, load

CARD, REPORT = "Credit card", "Credit reporting or other personal consumer reports"

# received, product, sub-product, issue, sub-issue, narrative, company, state, tags, sent, response, timely, id
APRIL = [
    ("2026-04-01", CARD, "Store card", "Fees", "", 'Said "no",\nthen hung up', "Big Bank, Inc.", "TX", "Older American, Servicemember", "2026-04-03", "Closed with monetary relief", "Yes", "1"),
    ("2026-04-02", CARD, "Store card", "Fees", "", "", "BIG BANK, INC. ", "", "", "2026-04-02", "Untimely response", "No", "2"),
    ("2026-04-30", REPORT, "Credit reporting", "Wrong information", "Not mine", "", "Bureau", "CA", "", "2026-05-30", "In progress", "Yes", "3"),
]
MAY = [
    ("2026-04-30", REPORT, "Credit reporting", "Wrong information", "Not mine", "", "Bureau", "CA", "", "2026-05-30", "Closed with explanation", "Yes", "3"),
    ("2026-05-02", REPORT, "Credit reporting", "Wrong information", "Not mine", "", "Bureau", "CA", "", "2026-05-02", "Closed with non-monetary relief", "No", "4"),
]


def make_zip(folder, name, rows):
    text = io.StringIO()
    writer = csv.writer(text)
    writer.writerow(COLUMNS)
    for received, product, sub, issue, sub_issue, story, company, state, tags, sent, response, timely, number in rows:
        writer.writerow([received, product, sub, issue, sub_issue, story, "", company, state, "123XX",
                         tags, "Web", sent, response, timely, number])
    path = folder / f"{name}.zip"
    with zipfile.ZipFile(path, "w") as zipped:
        zipped.writestr(f"{name}.csv", text.getvalue())
    return path


@pytest.fixture()
def pipeline(tmp_path):
    archives = [make_zip(tmp_path, "1_april", APRIL), make_zip(tmp_path, "2_may", MAY)]
    with connect("TEST_DATABASE_URL") as conn:
        load(conn, archives)
        run_sql_file(conn, "02_star.sql")
        yield conn, archives


def test_repeated_complaint_keeps_the_later_copy(pipeline):
    conn, _ = pipeline
    assert conn.execute("SELECT COUNT(*) FROM mart.fact_complaint").fetchone()[0] == 4
    assert conn.execute("SELECT is_finished FROM mart.fact_complaint WHERE complaint_id = 3").fetchone()[0] is True


def test_company_spellings_are_merged(pipeline):
    conn, _ = pipeline
    assert [r[0] for r in conn.execute("SELECT company FROM mart.dim_company ORDER BY 1")] == ["BIG BANK, INC.", "BUREAU"]


def test_flags(pipeline):
    conn, _ = pipeline
    rows = conn.execute("""SELECT complaint_id, is_late, got_relief, days_to_company, is_older_american,
        is_servicemember, has_narrative, state FROM mart.fact_complaint ORDER BY 1""").fetchall()
    assert rows == [
        (1, False, True, 2, True, True, True, "TX"),
        (2, True, False, 0, False, False, False, "Not given"),
        (3, False, False, 30, False, False, False, "CA"),
        (4, True, True, 0, False, False, False, "CA"),
    ]


def test_credit_reporting_is_marked(pipeline):
    conn, _ = pipeline
    assert dict(conn.execute("SELECT product, is_credit_reporting FROM mart.dim_product")) == {CARD: False, REPORT: True}


def test_calendar_has_no_gaps(pipeline):
    conn, _ = pipeline
    assert conn.execute("SELECT COUNT(*) FROM mart.dim_date").fetchone()[0] == 32  # 1 April to 2 May


def test_checks_warn_about_repeats_and_fail_nothing(pipeline):
    conn, archives = pipeline
    status = {name: s for s, name, _ in run_checks(conn, archives)}
    assert status.pop("No complaint appears twice") == "WARN"
    assert set(status.values()) == {"PASS"}


def test_checks_catch_a_lost_row(pipeline):
    conn, archives = pipeline
    conn.execute("DELETE FROM mart.fact_complaint WHERE complaint_id = 1")
    assert "Fact table has each complaint once" in {n for s, n, _ in run_checks(conn, archives) if s == "FAIL"}
