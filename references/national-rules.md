# Turning national rules into SystmOne reports

How the public Quality and Outcomes Framework (QOF) business rules are written, how SystmOne's own system-wide reports carry them out, and how to do the same in a small set of reports.

The rules change every April and are often corrected during the year. Before you build anything called "QOF", open the current rules on the NHS England site and check the version number, even when you use the ready-made registers: they follow version 51. If you can't get online, say in your note which version you used and that it should be checked. This page was checked against **version 51 (2026/27)**:
<https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/quality-and-outcomes-framework-qof/business-rules>

## Contents

1. How a rule document is laid out
2. From rule wording to report
3. Worked example: the COPD register
4. Register for payment, or list for care?
5. Traps

## 1. How a rule document is laid out

| Part | What it gives you |
|---|---|
| Dates | The year's start and end (`QSSD`, `QSED`), the end of the payment period (`PPED`, 31 March) and the date the count is taken (`ACHV_DAT`) |
| Registration | Who can be counted: registered for GMS on the achievement date |
| Case registers | Numbered rules. Each says Select, Reject or Next rule. **Order matters**: the first rule that selects or rejects a patient ends it for them |
| Clusters | The named code lists, `SOMETHING_COD` |
| Fields | Named dates and values, for example `COPDRES_DAT` = the latest resolved code. The rules are written in terms of these |
| Indicators | A denominator (who should be counted) and a numerator (who met it), each with its own numbered rules |

Work from the bottom up: clusters, then fields, then rules, then the register or indicator. SystmOne's own reports are built in the same order, with one small report for each field.

## 2. From rule wording to report

| The rules say | Build |
|---|---|
| Latest code in a cluster | A report on the cluster, most recent matching code only |
| Earliest code in a cluster | A report on the cluster, earliest matching code only |
| Date is not null | Joined as IN |
| Date is null | Joined as NOT IN |
| A diagnosis with no later resolved code | One report: most recent code in the diagnosis cluster, and no more recent code in the resolved cluster |
| This date is after that date | A join that compares event dates |
| Within so many days before or after another date | A join that compares event dates with a number of days added |
| Earliest of two or more kinds of code | A report joined to each of them that keeps every entry, then another that takes the earliest |
| Any one of these | An OR join |
| Select, else next rule | One report for each rule, OR-joined. A later rule must not remove anyone an earlier rule selected |
| Reject | NOT IN, applied only to those not already selected by an earlier rule |
| In the last 12 months, for payment | After 31 March of last year up to the end of this year. Not the same as "365 days ago" |

One report can hold only one clinical item, which is why the full national build runs to dozens of reports. That is normal. It isn't a sign of a mistake.

## 3. Worked example: the COPD register

**What the rules say (version 51).** Start with patients registered for GMS. Find the earliest *unresolved* COPD code: one from the disorder cluster at any time, or from the administrative cluster in the last two years, dated after any resolved code. Then:

1. earliest unresolved code before 1 April 2023: on the register;
2. from 1 April 2023, with a ratio under 0.7 from 93 days before to 186 days after: on the register;
3. from 1 April 2023, registered in the last 12 months, with a ratio under 0.7 from 93 days before to 186 days after registering: on the register;
4. from 1 April 2023, anyone left: **on the register**.

**What that comes to.** Rule 4 takes everybody rules 2 and 3 didn't. So the spirometry rules don't remove anyone: they only record how a patient got in. The register is the same people as "has an unresolved COPD code", counted among GMS patients. The text describing the register reads as if spirometry were required. The numbered rules are what gets run, so follow the rules.

**What SystmOne's own version looks like.** 59 reports: one for each named date, separate chains for patients with and without a resolved code, and an OR join of the four rules at the top. Most other registers are much shorter. Hypertension, atrial fibrillation and dementia are one report each.

**A small set that asks the same question.** See `examples/`. It comes to three reports:

- most recent `COPDDIAG` code, with no more recent `COPDRES` code;
- most recent `COPDPROC` code, dated in the last two years, with no more recent `COPDRES` code;
- either of those, registered for GMS.

A small set like this is easier to read and to check. It can't tell you which rule let a patient in, so use the full version if someone needs that.

**Older names.** Before version 51 there was one `COPD_COD` cluster. Local reports that still use `COPD` are asking last year's question.

## 4. Register for payment, or list for care?

The rule documents themselves say that a register built for payment may not be exact enough to run recalls from. Two examples:

- A patient who has been invited twice without replying can leave the *payment* count. The rules ask that prompts for care stay on for them. A work list must not drop them.
- Patients diagnosed or registered in the last three months are left out of some indicators. They still need care.

So ask what the report is for. For recall, the ready-made register is still the usual place to start. It leaves out people under its age limit (diabetes under 17, for example) and those not registered for GMS, so say that. Take out only people there is a clinical reason to leave out, and don't take out those who were invited and didn't reply. For checking a payment figure, follow the rules exactly and use SystmOne's own QOF reports: TPP has them accredited, and yours will not be.

## 5. Traps

- **Same name, different year.** A folder can hold reports for several versions. Check the version in the folder name.
- **A cluster can be renamed or split.** Check each name in `clusters.tsv`.
- **Same day.** "After" means a later day. A diagnosis and a resolved code on the same day is an edge case worth testing. The learning disability register differs from the rest: there, a removal code on the same day does take the patient off.
- **End of year or now.** The rules look at 31 March. SystmOne's own QOF reports hold special dates that stand for the payment year's end, so they can be counted as at now or as at the year end. The dates this skill writes count from today.
- **Age limits are part of the register.** Diabetes counts from 17, CKD from 18, and asthma has a treatment rule and an age limit. A bare diagnosis report will count more people than the register does.
