# DAX measures

All measures live in the `fact_ae_monthly` table. Every percentage is calculated from
**summed counts** and **`DIVIDE`**, never by averaging percentages:

- **Summed counts:** a percentage is (sum of patients within 4 hours) ÷ (sum of
  attendances) for whatever is selected (a month, a region, a provider, a year). Big
  providers then count in proportion to their patients, exactly as NHS England calculates
  the headline figure. Averaging each provider's percentage would give a small walk-in
  centre the same weight as a major hospital.
- **`DIVIDE(a, b)`** returns blank instead of an error when `b` is 0 or blank, so
  providers with no attendances in a month (they exist, see `docs/data_quality.md`) show
  nothing rather than breaking the visual.

Each measure lists a **check value** taken from the saved SQL results in
`analysis/results/`. Add one measure at a time and do not move on until it matches.

How to add a measure: **Report view → Data pane → click `fact_ae_monthly` → Table tools
(or Home) → New measure**, paste the formula into the formula bar, press **Enter**, then set
the format in **Measure tools** as stated.

---

## 1. Total Attendances

```dax
Total Attendances =
SUM ( fact_ae_monthly[attendances_all] )
```

- `SUM ( ... )` adds up `attendances_all` for every fact row that the current filters
  leave (for a card filtered to October 2026: all providers in that month).
- `attendances_all` already includes booked appointments, matching NHS England's
  "total attendances".

**Format:** Whole number, thousands separator on. **Check:** October 2026 =
**2,500,999** (`q2_england_monthly_trend.md`).

## 2. Attendances Over 4h

```dax
Attendances Over 4h =
SUM ( fact_ae_monthly[over4h_all] )
```

- Adds up patients whose total time in A&E exceeded 4 hours, all types including booked.
- It is a building block for measure 3; it is not compared directly (the check is in 3).

**Format:** Whole number, thousands separator on.

## 3. % Within 4h

```dax
% Within 4h =
DIVIDE (
    [Total Attendances] - [Attendances Over 4h],
    [Total Attendances]
)
```

- Line 2: the numerator is patients seen within 4 hours = all attendances minus those
  over 4 hours, both summed for the current selection.
- Line 3: the denominator is all attendances for the same selection.
- `DIVIDE` returns blank if there are no attendances.
- Because both parts are sums, this gives the correct figure at any level: month,
  region, provider or England.

**Format:** Percentage, 1 decimal place. **Check:** October 2026 = **74.0%**;
October 2025 = **74.2%** (`q2_england_monthly_trend.md`).

## 4. Type 1 Attendances

```dax
Type 1 Attendances =
SUM ( fact_ae_monthly[att_type1] ) + SUM ( fact_ae_monthly[att_booked_type1] )
```

- Type 1 = major emergency departments. NHS England's Type 1 headline includes booked
  Type 1 appointments, so both columns are added.

**Format:** Whole number.

## 5. Type 1 Over 4h

```dax
Type 1 Over 4h =
SUM ( fact_ae_monthly[over4h_type1] ) + SUM ( fact_ae_monthly[over4h_booked_type1] )
```

**Format:** Whole number.

## 6. % Within 4h Type 1

```dax
% Within 4h Type 1 =
DIVIDE (
    [Type 1 Attendances] - [Type 1 Over 4h],
    [Type 1 Attendances]
)
```

- Same pattern as measure 3, restricted to Type 1 departments.

**Format:** Percentage, 1 decimal place. **Check:** October 2026 = **60.1%**
(`q2_england_monthly_trend.md`).

## 7. 12h+ DTA Waits

```dax
12h+ DTA Waits =
SUM ( fact_ae_monthly[dta_wait_12h_plus] )
```

- Patients who waited over 12 hours from the decision to admit to admission.

**Format:** Whole number. **Check:** October 2026 = **57,840** (`q2_england_monthly_trend.md`).

## 8. Emergency Admissions via A&E

```dax
Emergency Admissions via A&E =
SUM ( fact_ae_monthly[emerg_adm_via_ae] )
```

**Format:** Whole number. (Building block for measure 9.)

## 9. 12h Waits per 100 Admissions

```dax
12h Waits per 100 Admissions =
DIVIDE (
    [12h+ DTA Waits] * 100,
    [Emergency Admissions via A&E]
)
```

- Turns the count into a rate so regions and providers of different sizes can be
  compared: 12-hour waits for every 100 emergency admissions via A&E.
- It is a ratio of two published counts, not a patient-level probability.

**Format:** Decimal number, 1 decimal place. **Check:** with `rolling_year` =
"Nov 2025 – Oct 2026": England = **13.0**, London = **17.2**
(`q3_regional_differences_last_12_months.md`).

## 10. Total Emergency Admissions

```dax
Total Emergency Admissions =
SUM ( fact_ae_monthly[emerg_adm_all] )
```

**Format:** Whole number. **Check:** October 2026 = **556,247** (`q2_england_monthly_trend.md`).

## 11. Target values (from the `nhs_targets` table)

```dax
Standard 95% =
DIVIDE (
    CALCULATE ( MAX ( nhs_targets[pct_within_4h] ), nhs_targets[target_code] = "standard_95" ),
    100
)

Interim Target Mar 2026 =
DIVIDE (
    CALCULATE ( MAX ( nhs_targets[pct_within_4h] ), nhs_targets[target_code] = "interim_2025_26" ),
    100
)
```

- `CALCULATE ( MAX ( ... ), target_code = "..." )` picks the one row for that target from
  the seed table (MAX of a single value is that value).
- `DIVIDE ( ..., 100 )` turns 95 into 0.95, so it can sit on the same axis as the
  percentage measures.
- The values come from one place (`nhs_targets`, quoted from NHS England documents in
  `docs/definitions.md`), not typed into the report.

**Format:** Percentage, 0 decimal places. **Check:** 95% and 78%.

## 12. % Within 4h Latest 12m, Previous 12m and YoY Change (pp)

```dax
% Within 4h Latest 12m =
CALCULATE ( [% Within 4h], REMOVEFILTERS ( dim_date ), dim_date[rolling_year_number] = 0 )

% Within 4h Previous 12m =
CALCULATE ( [% Within 4h], REMOVEFILTERS ( dim_date ), dim_date[rolling_year_number] = 1 )

YoY Change (pp) =
( [% Within 4h Latest 12m] - [% Within 4h Previous 12m] ) * 100
```

- `REMOVEFILTERS ( dim_date )` ignores any month slicer, so the two years are always the
  full latest and previous 12 months.
- `dim_date[rolling_year_number] = 0` / `= 1` keeps only that rolling year. Because
  `rolling_year_number` is calculated in dbt from the latest month, these move forward
  automatically when new data is loaded.
- Region and provider filters still apply, so in a table by region each row gets its own
  change.
- `* 100` turns the difference of two fractions into percentage points.

**Format:** Latest/Previous as Percentage, 1 dp; YoY Change as Decimal number, 1 dp.
**Check:** England 74.9% vs 74.4%, change **0.5**; London 77.5% vs 76.7%, change **0.8**
(`q5_year_on_year_by_region.md`; the change is calculated from unrounded values).

## 13. Months Meeting 95%

```dax
Months Meeting 95% =
COALESCE (
    COUNTROWS (
        FILTER (
            VALUES ( dim_date[month_start_date] ),
            NOT ISBLANK ( [% Within 4h] ) && [% Within 4h] >= [Standard 95%]
        )
    ),
    0
)
```

- `VALUES ( dim_date[month_start_date] )` lists the months in the current selection.
- `FILTER` keeps the months where the provider (or region) had attendances and reached
  at least 95% within 4 hours; `[% Within 4h]` is recalculated for each month.
- `COUNTROWS` counts them. The 95% comes from measure 11, not a typed number.
- `COALESCE ( ..., 0 )` turns an empty result into 0. Without it, `COUNTROWS` of an empty
  table returns BLANK, so a provider that never met 95% showed a blank instead of 0
  (found while checking RJN against the SQL result, then fixed).

**Format:** Whole number. **Check:** RJN East Cheshire NHS Trust, all 24 months = **0**,
and its `% Within 4h` over 24 months = **49.9%** (`q1_type1_providers_missing_4h_standard.md`).

## 14. England % Within 4h (for comparison lines)

```dax
England % Within 4h =
CALCULATE ( [% Within 4h], REMOVEFILTERS ( dim_provider ), REMOVEFILTERS ( dim_region ) )
```

- Ignores provider and region selections but keeps the month, so a provider's monthly
  line can be drawn against England's.

**Format:** Percentage, 1 decimal place. **Check:** for any provider selected, October 2026
shows **74.0%** (`q2_england_monthly_trend.md`).
