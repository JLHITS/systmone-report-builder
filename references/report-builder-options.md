# What SystmOne's report builder can ask about

Every page of the Create Report window, read on 31 December 2026 at a GP unit. Other kinds of unit may see different pages. Names are SystmOne's. The notes are ours.

The last column says what this skill's builder can put in a plan today. **Yes** means the setting was matched to SystmOne's own wording. **By hand** means the skill can't write it: describe that report in words for the person to build, and join to it. Don't try to work around a "by hand".

## Contents

- [About the patient](#about-the-patient)
- [Registration](#registration)
- [Administration](#administration)
- [Child health](#child-health)
- [Risk scores](#risk-scores)
- [Clinical items](#clinical-items)
- [Conditions on the clinical item](#conditions-on-the-clinical-item)
- [Joining](#joining)
- [Other](#other)

## About the patient

| Page | You can ask for | In a file |
|---|---|---|
| Address | Postcode, exact or by its first letters. Current address only | By hand |
| Age | Born on, before or after a date, or in a month; how old they are now, were when they registered, or were when the event happened; child health age bands | Age now, age at the event and date of birth: Yes |
| Ethnicity & Marital Status | The latest recorded ethnicity; the latest marital status | By hand |
| Language | Main language; whether an English speaker | By hand |
| Name | Current surname starting with | By hand |
| Sex | Any mix of male, female, indeterminate, unknown | Yes |
| Place of Birth | An exact match | By hand |
| Telecom | Has a type of contact number | By hand |

## Registration

| Page | You can ask for | In a file |
|---|---|---|
| GP | GMS registered GP; usual GP; registered practice at the time of the event | By hand (staff are specific to a unit) |
| Branch & Residential Institute | Usual branch; care home | By hand (specific to a unit) |
| HA | Health authority | By hand |
| Rural Details | Walking units; mileage | By hand |
| Summary Care Record | Has one; has an update | By hand |
| Registration Type | GMS, applied for GMS, private, temporary, walk-in, another service, no type, online user | Yes |
| Dispensing | Pharmacy, appliance contractor, dispensing doctor, dispensing status | By hand |
| Caseload / Team / Group | On a caseload, team or patient group | By hand (specific to a unit) |
| Registration Status | Active, deceased, deducted; dates of registration, deduction and death; age at death; matched on the national demographics service | Status and registration date: Yes |
| Safeguarding Information | Has safeguarding information. Needs its own access right | By hand, on purpose |
| Organisation Group | Patients in a group of organisations | By hand (specific to a unit) |
| Medical Records | When the latest records arrived | By hand |
| Record Sharing | Consent to share in, and to share out | By hand |
| SMS Messages | Has a text message consent recorded | By hand |
| Online Services | Registered for online services | By hand |
| Special Notes | Has a special note | By hand |
| Communication Methods | Preferred way to be contacted | By hand |
| Responsible LA | Responsible or resident local authority and commissioner | By hand |

## Administration

| Page | You can ask for | In a file |
|---|---|---|
| Appointments | Has an appointment: where, when, how long, waiting time, rota type, status, flags, staff, cancellation | By hand |
| Visits | Has a visit | By hand |
| Cases | Has a case | By hand |
| Referral Allocation | Has a referral allocation | By hand |
| Waiting Lists | On any waiting list, or a named one | By hand |
| DoLS Applications | Has a deprivation of liberty application | By hand |

## Child health

Schools, treatment centres, scheduling suspensions and scheduled events. All by hand: they depend on the unit's own set-up.

## Risk scores

CHA2DS2-VASc and CHADS, QRISK2, FRAX and the Electronic Frailty Index, each as worked out by SystmOne. By hand. A *recorded* score is a reading, and is a different question from one SystmOne works out.

## Clinical items

One of these in each report.

| Page | You can ask for | In a file |
|---|---|---|
| Coded Entries | Any coded entry; listed codes, with or without the codes beneath them; a cluster. Each can be any, most recent or earliest | Yes. Use a later cluster with a cluster and a later list with a list. For mixed sources use a separate dated exclusion. |
| Numerics | Any reading; a reading of a named thing; a reading in a cluster, compared with a number | Cluster, height, weight and BMI: Yes |
| Blood Pressure | Any reading, or compared with a pair of numbers, latest or any, by type of reading | The file writer supports over or under a pair, latest or any. Use manual steps for type filters or the presence of a reading without a threshold. A BP code can lack values. |
| Medication | Any; controlled; exact drugs; action group; name; a drug cluster. Then every issue or the first of each drug; acute, repeat or both; start date and end date | A medicine cluster goes in as a coded entry: Yes. The rest by hand |
| Repeat Templates | Any; exact drugs; action group; name. Then current, past, all or the first one; review date, first and last issued, how many issues made and left | By hand |
| Prescriptions | Has a prescription | By hand |
| Vaccinations | Any; which part; contents; an exact product | By hand |
| Vaccination Consents, Vaccination Refusals | Any; for contents; for a product | By hand |
| Drug Sensitivities, Problem Substances | Any; exact drugs; action group; name | By hand |
| Pathology/Radiology Reports | A report exists | By hand |
| Questionnaires | A questionnaire has been answered | By hand (specific to a unit) |
| Recalls | A recall exists; its type | By hand |
| Referrals In, New Referrals Out, Old Referrals Out | A referral exists, with details | By hand |
| Letters, Care Plans, Goals, Relationships, Reminders | Exists, with details | By hand |
| Child Growth Centiles | The latest centile | By hand |
| Confidential Notes, Consultation Activities, Contraception Claims, Subject Access Requests, SUS Uploads | Exists | By hand |

## Conditions on the clinical item

| Page | You can ask for | In a file |
|---|---|---|
| Event Dates | Day of the week; date; time; in the latest flu season; date entered; within a case; how close to the registration date | Date: Yes |
| Event Counts | How long it took; how many matches | More than so many matches: Yes |
| Event Staff & Location | Who authorised it, who did it, where, location type, how the patient was seen, staff type, referral or team | By hand (specific to a unit) |

## Joining

| Page | You can ask for |
|---|---|
| Join to one report | In it or not in it; compare event dates; take the earliest or latest event; link on the same referral, consultation or coded entry |
| Join to two reports | In both, in either, or in the first but not the second; compare the two event dates |
| Join to more than two reports | In all, in any, in none, or in at least so many; link on coded entries |

Up to 50 reports in one join. For more, join them in groups, then join the groups. See `joins.md`.

Each join page also has the percentage setting: compare with everyone registered, or with a joined report.

## Other

**SystmConnect Requests** (has a request) and **Data Dissemination** (marks a report as used for sending data out). By hand.
