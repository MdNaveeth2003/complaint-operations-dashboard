# Complaint Operations Dashboard

Which companies answer customers late, and what is driving it? A PostgreSQL and Power BI project on 1,859,027 real US financial complaints.

![Late replies](docs/images/late-replies.png)

## Findings

- **Two student loan names cause 41% of late replies** outside credit reporting: 3,207 of 7,756.
- **Student loans are answered late 36.5% of the time.** The next worst product is 9.6%, and checking accounts are 0.8%.
- **Credit reporting hides this.** It makes up 91% of complaints and is late only 0.1% of the time, so an overall late rate of 0.5% looks healthy.
- **Relief rose from 24% of complaints in April to 35% in June, mainly because of one company.** Experian went from 0.3% to 34.6%.
- **Complaint numbers barely moved** from month to month. The problem is who replies late, not rising volume.

**Recommendation:** track the late rate by product instead of one overall figure, and start with student loan servicing.

| Credit bureaus | Company lookup |
| --- | --- |
| ![Credit bureaus](docs/images/credit-bureaus.png) | ![Company lookup](docs/images/company-lookup.png) |

## Data

Complaints received from April to June 2026, published by the US Consumer Financial Protection Bureau. The files are not stored here. See `data/README.md`.

## How it works

```text
3 zip files -> raw.complaints -> star schema -> Power BI
               exact copy        1 fact table   3 pages
                                 4 dimensions
```

| Step | File |
| --- | --- |
| Load the zip files without unpacking them | `src/load_raw.py`, `sql/01_raw.sql` |
| Build the star schema | `sql/02_star.sql` |
| Compare the database with the zip files | `src/checks.py` |
| Answer the business questions | `sql/03_analysis.sql` |
| Dashboard, saved as readable text files | `dashboard/` |

## Run it

Needs Python 3.11+, PostgreSQL and Power BI Desktop. Create two databases, `complaints` and `complaints_test`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Put your PostgreSQL password in `.env`, download the data, then:

```bash
python -m pytest
python -m src.load_raw
python -m src.build_star
python -m src.checks
```

Open `dashboard/complaint_operations.pbip` and click **Refresh**.

## Limitations

- A complaint is what a consumer reported, not a proven fault.
- "Servicer under contract with Federal Student Aid" appears to be a general label, not one company. It is shown as a label.
- The data says whether a reply was on time, but not how many days it took.
- The rise in relief could come from better fixes or from a change in how Experian records its replies. The data cannot tell which.
- Larger companies receive more complaints, so counts alone do not show who performs worst.
- Three months is too short to show seasonal patterns.

---

Built by Mohamed Naveeth M, with AI assistance (Claude) for code, the dashboard and review.
