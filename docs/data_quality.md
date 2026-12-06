# Data quality results

All figures below come from a real run on 6 December 2026 against the 24 monthly
A&E files (November 2024 to October 2026) listed in `sources/manifest.csv`.

## dbt build

`python scripts/run_dbt.py build` → **PASS=82, WARN=2, ERROR=0** (84 nodes: 2 views,
4 tables, 76 data tests, 2 unit tests).

| Test group | What it checks | Result |
|---|---|---|
| Keys | `unique` / `not_null` on every primary key; one row per provider per month | pass |
| Relationships | every fact row joins to `dim_provider`, `dim_region`, `dim_date` | pass |
| Accepted values | 7 NHS England regions; financial quarter 1–4 | pass |
| Ranges | all 26 count columns in the fact table are ≥ 0 | pass |
| Consistency | over-4-hours ≤ attendances, for each of the 6 type/booked pairs and the 3 totals | pass |
| Percentage | share within 4 hours is between 0 and 100 at provider, region and England level | pass |
| Unit tests | staging cleaning rules; derived totals and NULL handling | pass |
| **Reconciliation: national totals** | sum of providers = published TOTAL row, all 18 columns × 24 months | **pass (0 differences)** |
| **Reconciliation: row counts** | file rows = raw rows; fact rows = file rows − 1 (TOTAL) for every month | **pass** |
| Admissions vs attendances | admissions via A&E ≤ attendances (warn only) | **warn: 64 rows** |
| DTA waits vs admissions | DTA waits over 4h ≤ admissions via A&E (warn only) | **warn: 1 row** |

Month-by-month reconciliation table: `analysis/quality/reconciliation_table.sql`.

## The two warnings, explained

Query: `analysis/quality/investigate_warnings.sql`.

1. **Admissions via A&E greater than attendances (64 provider-months).** All 64 rows
   report zero attendances of every kind but some emergency admissions via A&E.
   They come from four providers: RJ8 Cornwall Partnership NHS FT (24 months),
   RYG Coventry and Warwickshire Partnership NHS Trust (24), RDY Dorset HealthCare
   University NHS FT (15) and RAN Royal National Orthopaedic Hospital NHS Trust (1).
   The values are as published and are included in NHS England's TOTAL row, so they
   are kept. Any per-provider rate that divides by attendances must exclude providers
   with zero attendances.
2. **DTA waits over 4 hours greater than admissions via A&E (1 provider-month).**
   RXF Mid Yorkshire Teaching NHS Trust, January 2025: 2,437 + 1,191 = 3,628 waits
   versus 3,532 admissions via A&E. Kept as published; the cause is not known.

Both are left as warnings rather than errors because the data is the official
publication and reconciles exactly to its national totals.
