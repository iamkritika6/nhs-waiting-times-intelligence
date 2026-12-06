# Phase 2: Power BI dashboard

A three-page Power BI report built on the dbt marts (`marts.fact_ae_monthly` and its
dimensions). Every page shows the disclaimer: *NHS performance statistics only. Not
medical advice.* Source data: NHS England, A&E Attendances and Emergency Admissions,
Open Government Licence v3.0.

| File | What it is |
|---|---|
| `nhs_waiting_times.pbix` | The report (Power BI Desktop, free). Import mode, so it opens without the database. |
| `connection_guide.md` | How the report was connected to PostgreSQL and how the model was set up. |
| `measures.md` | Every DAX measure, explained line by line, with its check value. |
| `screenshots/` | One image per page (below). |

## Pages

### 1. England overview

![England overview](screenshots/1_england_overview.png)

- **Headline table** for the month chosen in the slicer (top right): total attendances,
  % within 4 hours (all types), % within 4 hours (Type 1), 12-hour waits from decision to
  admit.
- **Line chart**: % within 4 hours by month for all types and Type 1, with two target
  lines from the `nhs_targets` table: the **95% standard** and the **78% interim target
  for March 2026** (sources in `docs/definitions.md`).
- **Column chart**: attendances by month.
- The month slicer filters only the headline table (Edit interactions set to "None" for
  both charts), so the charts always show all 24 months.

### 2. Regional comparison

![Regional comparison](screenshots/2_regional_comparison.png)

- **Rolling-year slicer** (top right): "Nov 2025 – Oct 2026" or "Nov 2024 – Oct 2025",
  calculated in dbt from the latest month in the data.
- **Bar charts**: % within 4 hours and 12-hour waits per 100 emergency admissions via A&E,
  by region, for the chosen rolling year.
- **Table**: % within 4 hours in the previous and latest 12 months and the change in
  percentage points. These three columns always compare the two full rolling years
  (`REMOVEFILTERS(dim_date)`), whatever the slicer shows.

### 3. Provider explorer

![Provider explorer](screenshots/3_provider_explorer.png)

- **Slicers**: region, provider (with search), "reported Type 1 attendances", month range.
- **Table**: attendances, % within 4 hours, months meeting 95%, 12-hour waits per 100
  admissions via A&E, and whether the provider's name changed.
- **Line chart**: the selected provider(s) against England (`England % Within 4h` ignores
  provider and region filters). The screenshot shows RJN East Cheshire NHS Trust.

A fourth page, **Verification**, holds the check tables used to compare every measure with
the saved SQL results.

## Model

- Five tables imported from the `marts` schema: `fact_ae_monthly`, `dim_provider`,
  `dim_region`, `dim_date`, `nhs_targets`.
- Three relationships, all many-to-one and single direction, from the fact table to
  `dim_provider`, `dim_region` and `dim_date`. `nhs_targets` is unconnected (reference
  values only).
- Power BI's auto-detect created a `dim_provider → dim_region` relationship, which made
  `fact_ae_monthly → dim_region` inactive (two filter paths are not allowed). It was
  deleted and the fact-to-region relationship made active.
- 17 DAX measures, described in 14 sections of `measures.md`. Every percentage is calculated from summed counts with
  `DIVIDE`, never by averaging percentages.

## How to open

1. Install Power BI Desktop (free, Windows; Microsoft Store).
2. Open `powerbi/nhs_waiting_times.pbix`. The data is stored in the file (Import mode), so
   the database does not need to be running.
3. To refresh after a new monthly load: start the database (`docker compose up -d`), run
   the pipeline and `python scripts/run_dbt.py build`, then **Home → Refresh**. Power BI asks
   for the database password once and keeps it in its own settings, not in the file
   (checked: the password does not appear in any part of the saved `.pbix`).

## Verification against the saved SQL results (Step B4)

Checked on 6 December 2026 by reading the values in Power BI and comparing them with
`analysis/results/`. All values matched; one measure was fixed on the way (below).

| Page / visual | Figure checked | Power BI | Saved result | Source file |
|---|---|---:|---:|---|
| England overview, headline table (Oct 2026) | Total attendances | 2,500,999 | 2,500,999 | `q2_england_monthly_trend.md` |
| | % within 4 hours, all types | 74.0% | 74.0 | `q2` |
| | % within 4 hours, Type 1 | 60.1% | 60.1 | `q2` |
| | 12-hour waits from decision to admit | 57,840 | 57,840 | `q2` |
| England overview, headline table (Nov 2024) | Attendances / % all / % Type 1 / 12h waits | 2,314,998 / 72.2% / 57.0% / 45,791 | same | `q2` |
| England overview, line chart | 95% and 78% target lines | 95% / 78% | 95 / 78 | `nhs_targets` seed, `docs/definitions.md` |
| Verification page | Attendances, % all types, % Type 1, 12h waits, emergency admissions, all 24 months | every month | every month | `q2` |
| Regional comparison, bar chart (Nov 2025 – Oct 2026) | % within 4 hours: London, South East, NE & Yorkshire, East of England, Midlands, North West, South West | 77.5, 76.6, 75.8, 74.6, 73.3, 72.8, 71.8 | same | `q3_regional_differences_last_12_months.md` |
| Regional comparison, bar chart | 12h waits per 100 admissions: North West, Midlands, London, South East, South West, East of England, NE & Yorkshire | 17.7, 17.4, 17.2, 11.3, 10.5, 10.3, 5.7 | same | `q3` |
| Regional comparison, table | England: previous 12m / latest 12m / change | 74.4% / 74.9% / 0.5 | 74.4 / 74.9 / 0.5 | `q5_year_on_year_by_region.md` |
| | All 7 regions, same three columns | every row | every row | `q5` |
| | Attendances by region and England (28,563,833) | every row | every row | `q3` |
| Provider explorer (RJN East Cheshire) | % within 4 hours, 24 months | 49.9% | 49.9 | `q1_type1_providers_missing_4h_standard.md` |
| | Months meeting 95% | 0 | 0 | `q1` |

**Fixed during checking:** `Months Meeting 95%` first showed a blank for RJN instead of 0,
because `COUNTROWS` of an empty table returns BLANK. Wrapping it in `COALESCE(…, 0)` fixed it
(see `measures.md`).

## Limitations of the dashboard

- Headline figures use a one-row table instead of card visuals: the card visual in this
  Power BI version abbreviated large numbers (e.g. "2M") and the exact figures matter here.
- Values shown that are not in `analysis/results/` (for example a provider's total
  attendances over 24 months) were not separately checked against SQL.
- The 78% interim target applies to March 2026 only. It is drawn across the whole chart as a
  reference line, so its legend entry reads "78% interim target (March 2026 only)" to make
  clear it is not a target for every month.
- All limitations of the underlying data apply (main `README.md`, Limitations).
