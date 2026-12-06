# A&E data definitions used in this project

Source: NHS England and NHS Improvement, *A&E Attendances and Emergency Admissions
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

## Not stated in this document (still to verify from an official source)

- The headline 4-hour performance percentage: exactly which columns form the numerator and
  denominator in NHS England's published figure.
- The current 4-hour operational standard or interim target percentage.

Until these are verified, this project only stores counts and names its derived totals
explicitly (with or without booked appointments).

## Caveat

The definitions document is version 5.0, dated August 2020 (the file on the NHS England
site was uploaded in November 2025). Collection rules may have changed since; any later
guidance would take precedence.
