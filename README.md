# NHS Waiting Times Intelligence Platform

[![CI](https://github.com/iamkritika6/nhs-waiting-times-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/iamkritika6/nhs-waiting-times-intelligence/actions/workflows/ci.yml)

An end-to-end data pipeline that turns NHS England's monthly A&E statistics into a
tested star schema in PostgreSQL, using Python for ingestion and dbt for
transformation, then answers real questions about four-hour performance with SQL,
a Power BI dashboard and a Streamlit app.

**Phase 1 of 5**: data pipeline and dbt (complete).  
**Phase 2 of 5**: Power BI dashboard (complete, see [Dashboard](#dashboard-power-bi)).  
**Phase 3 of 5**: Streamlit app (built and tested, see [Streamlit app](#streamlit-app);
not yet deployed online).

> This project analyses published NHS performance statistics only. It does not give
> medical advice and should not be used to make decisions about anyone's care.
>
> An independent personal project. Not affiliated with, endorsed by, or connected to
> NHS England or the Department of Health and Social Care.

## The problem

NHS England publishes A&E activity and waiting-time figures every month as one
CSV per month, with occasional revisions to earlier months. To compare providers,
regions and trends across two years you need to collect the files, track which
version you hold, clean them consistently and make sure the totals still add up.
This project does that in a reproducible, tested way.

## Data source and licence

| | |
|---|---|
| Dataset | [A&E Attendances and Emergency Admissions](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/), NHS England |
| Files used | 24 monthly provider-level CSVs, **November 2024 to October 2026** (listed with URLs in [`sources/manifest.csv`](sources/manifest.csv)); 18 of them are revised versions |
| Frequency | Monthly, usually on the second Thursday, covering the previous month |
| Definitions | [docs/definitions.md](docs/definitions.md) (from NHS England's definitions document and the October 2026 statistical commentary) |
| Data licence | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) (the code is MIT, see [Licence](#licence)) |

Contains public sector information licensed under the Open Government Licence v3.0.
Raw data files are not stored in this repository; the pipeline downloads them.

## Architecture

```mermaid
flowchart LR
    A["NHS England<br/>monthly A&E CSVs"] -->|"manifest, SHA-256,<br/>header + month checks"| B["Python ingestion<br/>ingestion/"]
    B -->|"idempotent load<br/>(text only)"| C[("PostgreSQL 16<br/>raw schema")]
    C --> D["dbt staging<br/>typed, trimmed,<br/>TOTAL row split off"]
    D --> E["dbt marts<br/>star schema"]
    E --> F["SQL analysis<br/>analysis/*.sql"]
    E --> P["Power BI<br/>dashboard"]
    E -->|"scripts/export_marts.py"| H["Parquet snapshot<br/>data/marts/"]
    H --> S["Streamlit app<br/>app/"]
    D -. "published TOTAL rows" .-> G{"Reconciliation<br/>tests"}
    E --> G
```

**Raw → staging → marts**

- **raw**: an exact text copy of every file, plus where it came from (URL, download
  time, SHA-256). Re-running the load changes nothing; a revised file for a month
  replaces that month in one transaction.
- **staging** (views): types, trimming, NULL handling for missing-value markers, and
  the national TOTAL row separated out so it can never be double-counted.
- **marts** (tables): a star schema for analysis.

```mermaid
erDiagram
    fact_ae_monthly }o--|| dim_provider : provider_code
    fact_ae_monthly }o--|| dim_region : region_key
    fact_ae_monthly }o--|| dim_date : month_start_date
    dim_provider }o--|| dim_region : region_key
    fact_ae_monthly {
        text provider_code
        text region_key
        date month_start_date
        int attendances_all
        int over4h_all
        int dta_wait_12h_plus
        int emerg_adm_all
    }
    dim_provider {
        text provider_code PK
        text provider_name
        bool name_changed
    }
    dim_region {
        text region_key PK
        text region_name
    }
    dim_date {
        date month_start_date PK
        text financial_year
    }
```

| Table | Grain (one row per) | Rows |
|---|---|---:|
| `fact_ae_monthly` | provider × month (counts only, no percentages) | 4,714 |
| `dim_provider` | provider code (latest name; renames flagged) | 209 |
| `dim_region` | NHS England region | 7 |
| `dim_date` | month (with NHS financial year) | 24 |

Percentages are always calculated from summed counts, never averaged across providers.

## How to run

Prerequisites: Docker Desktop, Python 3.12, Git.

```bash
git clone https://github.com/iamkritika6/nhs-waiting-times-intelligence.git
cd nhs-waiting-times-intelligence
py -3.12 -m venv .venv            # Windows
python3.12 -m venv .venv          # macOS/Linux
.venv\Scripts\activate            # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then set your own POSTGRES_PASSWORD
docker compose up -d              # PostgreSQL 16 on localhost:5433

python -m ingestion.run           # download the 24 files and load raw (re-runnable)
python scripts/run_dbt.py build   # build staging and marts, run all dbt tests
python scripts/run_analysis.py    # run analysis queries, save results
pytest                            # Python tests
```

`scripts/run_dbt.py` loads `.env` and runs dbt from `nhs_dbt/`.

## Results

All figures come from a run on 6 December 2026. Each table names the query that
produced it; full outputs are saved in [`analysis/results/`](analysis/results/).
"Within 4 hours" means admitted, transferred or discharged within 4 hours of arrival
(operational standard: 95%).

**Check against NHS England:** our October 2026 figures reproduce the official
statistical commentary exactly (11 of 11 headline figures, including 2,500,999
attendances and 74.0% within 4 hours) —
[`analysis/quality/verify_against_commentary.sql`](analysis/quality/verify_against_commentary.sql).

### 1. Providers with Type 1 departments furthest from the 95% standard

Query: [`analysis/q1_type1_providers_missing_4h_standard.sql`](analysis/q1_type1_providers_missing_4h_standard.sql)
(providers with Type 1 activity in all 24 months; all types including booked appointments)

| Provider | Region | Months meeting 95% (of 24) | % within 4h, 24 months |
|---|---|---:|---:|
| RJN East Cheshire NHS Trust | North West | 0 | 49.9 |
| RXW The Shrewsbury and Telford Hospital NHS Trust | Midlands | 0 | 52.1 |
| RD1 Royal United Hospitals Bath NHS FT | South West | 0 | 57.7 |
| RTP Surrey and Sussex Healthcare NHS Trust | South East | 0 | 58.8 |
| RWA Hull University Teaching Hospitals NHS Trust | North East and Yorkshire | 0 | 58.9 |

Across all 24 months, a provider with a Type 1 department met 95% only three times
(two in August 2025, one in March 2026); in October 2026 it was 0 of 120 —
[`analysis/q1b_providers_meeting_standard_by_month.sql`](analysis/q1b_providers_meeting_standard_by_month.sql).

### 2. England, month by month (excerpt)

Query: [`analysis/q2_england_monthly_trend.sql`](analysis/q2_england_monthly_trend.sql)
(full 24 months in [`analysis/results/q2_england_monthly_trend.md`](analysis/results/q2_england_monthly_trend.md))

| Month | Attendances | % within 4h, all types | % within 4h, Type 1 | 12h+ waits from decision to admit |
|---|---:|---:|---:|---:|
| 2024-11 | 2,314,998 | 72.2 | 57.0 | 45,791 |
| 2024-12 | 2,345,934 | 71.1 | 55.3 | 54,207 |
| 2025-10 | 2,401,266 | 74.2 | 60.1 | 54,326 |
| 2026-01 | 2,319,296 | 72.5 | 57.3 | 71,517 |
| 2026-03 | 2,432,272 | 77.1 | 64.1 | 46,665 |
| 2026-10 | 2,500,999 | 74.0 | 60.1 | 57,840 |

### 3. Regional differences, November 2025 to October 2026

Query: [`analysis/q3_regional_differences_last_12_months.sql`](analysis/q3_regional_differences_last_12_months.sql)

| Region | Attendances | % within 4h, all types | % within 4h, Type 1 | 12h+ DTA waits per 100 admissions via A&E |
|---|---:|---:|---:|---:|
| South West | 2,540,900 | 71.8 | 56.6 | 10.5 |
| North West | 4,003,246 | 72.8 | 58.5 | 17.7 |
| Midlands | 5,266,564 | 73.3 | 59.1 | 17.4 |
| East of England | 2,890,018 | 74.6 | 62.2 | 10.3 |
| North East and Yorkshire | 4,484,347 | 75.8 | 62.1 | 5.7 |
| South East | 4,351,168 | 76.6 | 63.5 | 11.3 |
| London | 5,027,590 | 77.5 | 63.3 | 17.2 |
| **England** | **28,563,833** | **74.9** | **61.0** | **13.0** |

London had the highest four-hour performance but one of the highest rates of
12-hour waits from decision to admit: the two measures tell different stories.

### 4. Highest rate of 12-hour waits from decision to admit, November 2025 to October 2026

Query: [`analysis/q4_providers_12h_waits_last_12_months.sql`](analysis/q4_providers_12h_waits_last_12_months.sql)
(providers with at least 10,000 emergency admissions via A&E in the period)

| Provider | Region | Admissions via A&E | 12h+ waits | per 100 admissions |
|---|---|---:|---:|---:|
| RJ6 Croydon Health Services NHS Trust | London | 13,218 | 8,085 | 61.2 |
| RWW North Cheshire and Mersey NHS FT | North West | 21,837 | 10,516 | 48.2 |
| RPA Medway NHS FT | South East | 20,963 | 8,682 | 41.4 |
| RMP Tameside and Glossop Integrated Care NHS FT | North West | 19,337 | 7,332 | 37.9 |
| RVR Epsom and St Helier University Hospitals NHS Trust | London | 24,661 | 9,130 | 37.0 |

### 5. Year-on-year change by region

Query: [`analysis/q5_year_on_year_by_region.sql`](analysis/q5_year_on_year_by_region.sql)
(Year 1 = Nov 2024–Oct 2025, Year 2 = Nov 2025–Oct 2026)

| Region | Attendance growth % | % within 4h, Year 1 | % within 4h, Year 2 | Change (pp) |
|---|---:|---:|---:|---:|
| East of England | 2.8 | 73.6 | 74.6 | 1.0 |
| North West | 2.8 | 71.9 | 72.8 | 0.8 |
| Midlands | 2.0 | 72.5 | 73.3 | 0.8 |
| London | 2.8 | 76.7 | 77.5 | 0.8 |
| North East and Yorkshire | 3.3 | 75.2 | 75.8 | 0.7 |
| South East | 2.0 | 76.7 | 76.6 | -0.1 |
| South West | 4.9 | 72.7 | 71.8 | -0.9 |
| **England** | **2.8** | **74.4** | **74.9** | **0.5** |

Changes are calculated from unrounded percentages, so they may differ by 0.1 from the rounded values shown.
Regions with the same rounded change are ordered by the unrounded change (North West 0.83, Midlands 0.78,
London 0.77).
(Check: [`analysis/quality/q5_rounding_check.sql`](analysis/quality/q5_rounding_check.sql).)

## Dashboard (Power BI)

A three-page Power BI report on the marts: England overview, regional comparison and a
provider explorer. Details, measures and the full check against the SQL results:
[`powerbi/README.md`](powerbi/README.md).

![England overview](powerbi/screenshots/1_england_overview.png)

![Regional comparison](powerbi/screenshots/2_regional_comparison.png)

![Provider explorer](powerbi/screenshots/3_provider_explorer.png)

Every figure checked in the dashboard matches the saved SQL results in `analysis/results/`
(for example October 2026: 2,500,999 attendances and 74.0% within 4 hours). The England
chart shows the 95% standard and the 78% interim target for March 2026, both read from the
`nhs_targets` table, which quotes NHS England planning documents (`docs/definitions.md`).

## Streamlit app

A five-page app on the same marts: Overview, England trend, Regional comparison, Provider
explorer and About the data. It reads a Parquet snapshot of the marts (`data/marts/`), so it
needs no database. Every percentage is calculated from summed counts and rounded the same
way as PostgreSQL, and tests check that the app's figures match every file in
`analysis/results/` (rows, order and values).

Every page shows an urgent-help signpost (NHS 111 / 999), a not-medical-advice note, the OGL
attribution and a statement that this is an independent project, not affiliated with NHS
England or DHSC. Provider rankings carry a note that they show past performance only and do
not measure quality of care.

| | |
|---|---|
| ![Overview](docs/screenshots/app/1_overview.png) | ![England trend](docs/screenshots/app/2_england_trend.png) |
| ![Regional comparison](docs/screenshots/app/3_regional.png) | ![Provider explorer](docs/screenshots/app/4_provider.png) |
| ![About the data](docs/screenshots/app/5_about.png) | |

### Running the app locally

No Docker or database needed: the app reads the committed Parquet files. After the
`git clone`, virtual environment and `pip install -r requirements.txt` steps in
[How to run](#how-to-run), from the project folder:

```bash
streamlit run app/streamlit_app.py      # then open http://localhost:8501
```

On Windows without activating the virtual environment:
`.venv\Scripts\streamlit.exe run app/streamlit_app.py`. Stop it with Ctrl+C.

### Refreshing the app's data after a new month

After loading a new month and rebuilding the marts (`python -m ingestion.run`, then
`python scripts/run_dbt.py build`), export a new snapshot and commit `data/marts/`:

```bash
python scripts/export_marts.py          # needs the database running
python scripts/run_analysis.py          # refresh analysis/results/ to match
pytest                                  # app figures must still match the results
```

`tests/test_export.py` fails locally if the row counts in the committed snapshot differ from
the database, so a forgotten export after a new month is caught before it is pushed.

## Data quality

`python scripts/run_dbt.py build` → **PASS=97, WARN=2, ERROR=0**, where PASS counts all 99
dbt nodes: 6 models, 1 seed, **89 data tests** and **3 unit tests** (the 2 warnings are data
tests). `pytest` → **102 passed** on a machine with the database; in CI **100 pass and 2 skip**
(the two export tests that need the loaded marts).
Details: [docs/data_quality.md](docs/data_quality.md).

| Check | Result |
|---|---|
| Keys unique and not null; one row per provider per month; all foreign keys valid | pass |
| All 26 count columns ≥ 0; over-4-hours ≤ attendances (9 pairs) | pass |
| % within 4 hours between 0 and 100 at provider, region and England level | pass |
| Rolling-year columns in `dim_date` follow the latest month (unit test with data ending February 2027, plus a data test on the real data) | pass |
| `nhs_targets` seed: unique codes, values between 0 and 100, a source link on every row | pass |
| **National totals: sum of providers = NHS England's TOTAL row, 18 columns × 24 months** | **pass, 0 differences** |
| **Row counts: file = raw; fact = file − 1 (TOTAL row), every month** | **pass** |
| Admissions via A&E ≤ attendances (warning) | 64 rows, all from 4 providers that report zero attendances |
| DTA waits over 4h ≤ admissions via A&E (warning) | 1 row (RXF, January 2025) |

The reconciliation tests were also proven to fail: deleting one fact row made both
fail, and rebuilding made them pass again. Revised files are handled by SHA-256
comparison and covered by a database test; our April–August 2026 figures match the
revised figures in NHS England's commentary.

## Limitations

- **Period and snapshot.** Covers November 2024 to October 2026 only, as published
  when the manifest was built on 5–6 December 2026. Revisions or new months published
  later are not included until `sources/manifest.csv` is updated by hand.
- **A&E only.** Referral to Treatment (RTT) waiting times were in the original plan
  but were cut from Phase 1 to keep the scope finishable.
- **Monthly provider aggregates.** No patient-level data: the analysis can describe
  differences but cannot explain their causes.
- **Provider changes are not merged.** 9 provider codes changed name and 29 codes do
  not report in every month. Some patterns look like mergers (for example RVJ North
  Bristol stops after June 2026 when RA7 is renamed "Bristol NHS FT"), but none has
  been verified, so codes are kept separate and trends for these providers may break.
- **Ranking choices.** Q1 ranks only providers with Type 1 activity in all 24 months;
  Q4 excludes providers with fewer than 10,000 admissions via A&E. Both thresholds are
  this project's choices, and Q4's rate divides two separately collected counts.
- **Provider level, not trust footprint.** NHS England also publishes figures with
  Type 3 activity mapped to nearby acute trusts; that mapping is not applied here.
- **12-hour measure.** Only 12-hour waits from decision to admit are included, not
  12 hours from arrival.
- **Known data issues are kept as published:** four providers report admissions via
  A&E with zero attendances, and one provider-month has more DTA waits than admissions
  via A&E (see Data quality). NHS England's 2024-25 page notes a correction to some
  trust-level figures in files revised on 15 May 2025, including November 2024; the
  file used is the one currently listed.
- **Definitions.** The definitions document is version 5.0 (August 2020); later
  guidance would take precedence. Interim targets are taken from NHS England planning
  documents (`docs/definitions.md`); only the 78% target for March 2026 falls inside the data.
- **CI scope.** The GitHub Actions workflow runs ruff and pytest (including database
  tests against a PostgreSQL service, and the Streamlit app tests on the committed
  Parquet snapshot). It does not run dbt, which would need the NHS files downloaded on
  every push.
- **App data is a snapshot.** The Streamlit app reads `data/marts/`, exported from the
  database; it shows new months only after the export is re-run and committed.

## Project structure

```
ingestion/        download, parse and load (Python)
sql/              raw schema DDL
nhs_dbt/          dbt project: staging, marts, macros, tests
analysis/         analysis queries, profiling and quality queries, saved results
scripts/          run_dbt.py, run_analysis.py, export_marts.py
app/              Streamlit app: metrics, charts, five pages (views/), logo (assets/)
data/marts/       Parquet snapshot of the marts that the app reads (NHS data, OGL v3.0)
.streamlit/       app theme
tests/            pytest suite
docs/             definitions, data quality write-ups, app screenshots
sources/          manifest of source files (URLs)
powerbi/          Power BI report (.pbix), measures, guides, screenshots
```

## Roadmap

| Phase | Adds |
|---|---|
| 1 | Data pipeline and dbt star schema with tests (complete) |
| 2 | Power BI dashboard (complete) |
| 3 | Streamlit app on the marts (complete; deployment to Streamlit Community Cloud not done yet) |
| 4 | FastAPI service (optional) |
| 5 | "Ask the data" LLM and AWS deployment (optional) |

## Tech stack

Python 3.12 · PostgreSQL 16 (Docker) · dbt Core 1.12 with dbt-postgres · pandas · Parquet
(pyarrow) · Streamlit 1.68 · Altair · pytest · ruff · GitHub Actions · Power BI Desktop.
All free to use.

## Licence

- **Code** (Python, SQL, dbt models, tests, the Streamlit app and the Power BI report): MIT,
  see [LICENSE](LICENSE).
- **NHS data** is not covered by the MIT licence. The source files and the figures derived from
  them (`data/marts/`, `analysis/results/`, the dashboard and app) are NHS England data used under
  the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
  Contains public sector information licensed under the Open Government Licence v3.0.
