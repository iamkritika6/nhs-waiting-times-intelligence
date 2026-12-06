# A&E data definitions used in this project

Main source: NHS England and NHS Improvement, *A&E Attendances and Emergency Admissions
Monthly Return Definitions*, v5.0 (August 2020), linked from the
[A&E Waiting Times and Activity page](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/).
[Direct PDF link](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2025/11/AE-Attendances-Emergency-Definitions-v5.0-final-August-2020.pdf).
Page numbers below are PDF pages. Summaries are paraphrased; read the source for the full wording.
Contains public sector information licensed under the Open Government Licence v3.0.

| Topic | Summary of the official definition | PDF page |
|---|---|---|
| Type 1 department | Consultant-led, 24-hour service with full resuscitation facilities (an Emergency Department). | 3 |
| Type 2 department | Consultant-led single-specialty A&E service (e.g. ophthalmology, dental). | 3 |
| "Other A&E department" columns | Type 3 departments, now Urgent Treatment Centres; MIUs, UCCs and walk-in centres still operating report as Type 3. | 4–5 |
| Attendances (Type 1 / 2 / Other) | All unplanned attendances in the month, admitted or not. **Booked appointments are excluded** from these columns. Planned follow-ups excluded. | 5 |
| Booked appointments (Type 1 / 2 / Other) | Attended booked appointments (e.g. booked via NHS 111). Added to the collection from August 2020. Did-not-attends and planned follow-ups excluded. | 4, 6 |
| Over 4 hours | Patients whose total time in A&E, from arrival to admission, transfer or discharge, was more than 4 hours (04:00:01 or longer). | 7 |
| Ambulance arrivals | Clock starts at handover, or 15 minutes after ambulance arrival, whichever is earlier. | 7 |
| 4–12 hours / 12+ hours from DTA | Wait from the decision to admit (or end of required A&E treatment, whichever is later) to admission. 4–12h means 04:00:01 to 12:00:00; 12+h means 12:00:01 or longer. | 9–10 |
| Emergency admissions via A&E | Emergency admissions (admission method 21) of patients who spent time in that type of A&E at the same provider. | 11–12 |
| Other emergency admissions | Emergency admissions not via the provider's own A&E, e.g. direct GP admissions (methods 22–25, 28, 2A–2D). | 12 |
| Who reports | Emergency care providers averaging more than 200 attendances a month; providers admitting at least 40 emergency patients a month. | 3 |

## Headline measures and the 4-hour standard (verified)

Source: NHS England, *A&E Attendances and Emergency Admissions October 2026 Statistical
Commentary*, published 12 November 2026
([PDF](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/Statistical-commentary-October-2026-DW43tf.pdf)).

| Topic | What the commentary says (paraphrased) | PDF page |
|---|---|---|
| 4-hour operational standard | 95% of patients admitted, transferred or discharged within 4 hours of arrival. | 3, 6 |
| "Total attendances" | Includes booked appointments (October 2026 total 2,500,999 = all six attendance columns). | 1 |
| Headline % within 4 hours, all types | Attendances within 4 hours ÷ total attendances, all types including booked appointments. | 2 |
| Type 1 % within 4 hours | Uses Type 1 attendances including booked Type 1 appointments. | 2 |
| Trust-level standard | Counts trusts with Type 1 departments meeting 95% on all types (0 of 120 in October 2026). | 2 |
| Interim targets | Not stated in this commentary; see "Interim four-hour targets" below. | n/a |

**How this project calculates them** (all from summed counts, never averaged):

- % within 4 hours, all types = (`sum(attendances_all)` − `sum(over4h_all)`) ÷ `sum(attendances_all)`
- % within 4 hours, Type 1 = (`sum(att_type1 + att_booked_type1)` − `sum(over4h_type1 + over4h_booked_type1)`)
  ÷ `sum(att_type1 + att_booked_type1)`

**Check against the commentary:** `analysis/quality/verify_against_commentary.sql` recomputes
11 October 2026 headline figures from `marts.fact_ae_monthly` (total attendances, booked
appointments, within-4-hour counts and percentages for all types, Type 1 and Type 3, DTA delays
and emergency admissions). All 11 match the commentary exactly. Our April–August 2026 totals
and percentages also match the commentary's *revised* figures, confirming the pipeline holds
the revised files.

## Interim four-hour targets (verified)

The 95% operational standard is the constitutional standard. NHS England's planning
documents also set interim targets on the way back to it. Quoted from the pages below.

| Target | Exact wording | Period | Scope | Source |
|---|---|---|---|---|
| 78% | "a minimum of 78% of patients admitted, discharged and transferred from ED within 4 hours in March 2026" | the single month of March 2026 | not stated on the page | [2025/26 priorities and operational planning guidance](https://www.england.nhs.uk/long-read/2025-26-priorities-and-operational-planning-guidance/), table "National priorities and success measures for 2025/26" (published 30 January 2025) |
| 82% | "Every trust to maintain or improve to 82% by March 2027" | by March 2027 | every trust | [Medium Term Planning Framework 2026/27 to 2028/29](https://www.england.nhs.uk/long-read/medium-term-planning-framework-delivering-change-together-2026-27-to-2028-29/), section 3.2, row "4-hour A&E performance", 2026/27 target (published 27 October 2025) |
| 85% | "National target of 85% as the average for the year" | 2028/29, yearly average | England | same document and row, 2028/29 target |

**Used in this project:** the England overview chart shows the 95% standard and the 78%
interim target for March 2026, the only interim target whose date falls inside the data
(November 2024 to October 2026). The 82% target applies to each trust by March 2027, after
the data ends. The values live in the dbt seed `nhs_targets` so that every report reads
them from one place.

## Caveat

The definitions document is version 5.0, dated August 2020 (the file on the NHS England
site was uploaded in November 2025). Collection rules may have changed since; any later
guidance would take precedence.
