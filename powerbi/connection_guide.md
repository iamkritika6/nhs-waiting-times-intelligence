# Connecting Power BI Desktop to the marts

Power BI Desktop (free, Windows) connects to the local PostgreSQL database that
Docker runs on port 5433, imports the five `marts` tables and rebuilds the star
schema as relationships.

## Before you start

1. Docker Desktop is running and the database is up:
   ```powershell
   docker compose ps
   ```
   `nhs_postgres` should show `healthy`.
2. The marts are built: `python scripts/run_dbt.py build` has run without errors.
3. You know the password you set as `POSTGRES_PASSWORD` in `.env`. Power BI asks
   for it once and stores it in its own settings on your computer, not in the `.pbix`.

## 1. Connect (Import mode)

1. Open **Power BI Desktop** and choose **Blank report**.
2. **Home → Get data → More…**, search for **PostgreSQL database**, click **Connect**.
3. Fill in:
   - **Server:** `localhost:5433`
   - **Database:** `nhs_waiting_times`
   - **Data Connectivity mode:** **Import**
   - Leave *Advanced options* empty.
4. Click **OK**. In the credentials window choose the **Database** tab:
   - **User name:** `nhs`
   - **Password:** your `POSTGRES_PASSWORD` from `.env`
   - Click **Connect**.
5. If Power BI says it could not connect with an encrypted connection, click **OK**
   to connect without encryption. That is expected here: the database only listens
   on your own computer (`127.0.0.1`), so no traffic leaves the machine.
6. If instead you see an error about a missing PostgreSQL driver (Npgsql), stop and
   tell me the exact message.

## 2. Choose the tables

In the **Navigator**, expand `nhs_waiting_times` and tick these five tables in the
`marts` schema (they appear as `marts.<table>`):

| Table | What it is | Rows to expect |
|---|---|---:|
| `marts.fact_ae_monthly` | one row per provider per month, counts only | 4,714 |
| `marts.dim_provider` | one row per provider code | 209 |
| `marts.dim_region` | one row per NHS England region | 7 |
| `marts.dim_date` | one row per month, with rolling-year columns | 24 |
| `marts.nhs_targets` | 95% standard and interim targets | 4 |

Do **not** tick anything from `raw` or `staging`: reports read only from the marts.

Click **Load**. When it finishes, open **Table view** (left-hand bar), click each
table and check the row count shown at the bottom-left matches the table above.

Then rename the tables to drop the schema prefix (right-click → **Rename**):
`fact_ae_monthly`, `dim_provider`, `dim_region`, `dim_date`, `nhs_targets`.

## 3. Relationships (Model view)

Open **Model view**. Power BI may have created some relationships automatically
from matching column names. Make the model look exactly like this, deleting any
other relationship it created:

| From (many side) | To (one side) | Cardinality | Cross-filter direction |
|---|---|---|---|
| `fact_ae_monthly[provider_code]` | `dim_provider[provider_code]` | Many to one (*:1) | Single |
| `fact_ae_monthly[region_key]` | `dim_region[region_key]` | Many to one (*:1) | Single |
| `fact_ae_monthly[month_start_date]` | `dim_date[month_start_date]` | Many to one (*:1) | Single |

To create one: drag the column from the fact table onto the matching column in the
dimension, then double-click the line to check the settings above.

Two deliberate choices:

- **No relationship between `dim_provider` and `dim_region`.** Both are already
  joined to the fact table. A third link would give Power BI two routes from region
  to the fact table, which it cannot allow (it would make one of them inactive, and
  filters could silently follow the wrong one). The fact table's `region_key` is the
  region at the time of reporting, which is what the analysis uses.
- **`nhs_targets` stays unconnected.** It holds reference values (95%, 78%) for
  target lines and is not filtered by provider, region or month.

## 4. Tidy the model

1. **Sort month labels by date:** in Table view select `dim_date`, click the
   `month_label` column, then **Column tools → Sort by column → month_start_date**.
   Do the same for `rolling_year`, sorting by `rolling_year_number`.
2. **Hide key columns** that users should not drag into visuals: in Model view
   right-click → **Hide in report view** for `fact_ae_monthly[provider_code]`,
   `fact_ae_monthly[region_key]`, `fact_ae_monthly[month_start_date]`,
   `fact_ae_monthly[source_file_sha256]` and `dim_region[region_key]`,
   `dim_provider[region_key]`. Users then pick provider, region and month from the
   dimensions, which is what makes filters behave correctly.
3. **Do not use "Mark as date table".** Power BI requires a date table with one row
   per day, and ours has one row per month. We do not need Power BI's built-in time
   intelligence: rolling years come from `dim_date`'s own columns, which dbt tests.

Save the file as `powerbi/nhs_waiting_times.pbix`.

## Why relationships matter

A relationship tells Power BI how a filter on one table reaches another. When you
pick "London" in a slicer on `dim_region[region_short_name]`, the filter travels
along `dim_region → fact_ae_monthly`, so only London's fact rows are summed.

- **Without the relationship** the filter cannot reach the fact table: every region
  would show the England total, with no error to warn you.
- **With the wrong direction or a second route** filters can arrive by a path you
  did not intend, giving numbers that look plausible but are wrong.
- **Many-to-one, single direction** mirrors the star schema: dimensions filter the
  fact table, never the other way round. That is the same rule the dbt
  `relationships` tests check in the database.

## Refreshing after a new monthly load

After `python -m ingestion.run` and `python scripts/run_dbt.py build`, open the
`.pbix` and click **Home → Refresh**. Import mode keeps a copy of the data inside the
file, so it only changes when you refresh.
