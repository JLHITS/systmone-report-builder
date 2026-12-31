# How SystmOne clinical reports behave

Read this before turning a clinical question into reports. Most wrong reports come from one of the traps below, and a wrong report still runs and still gives a believable number.

## Contents

1. What one report can hold
2. Who is counted
3. Dates
4. Ages
5. Codes and clusters
6. Readings and blood pressure
7. Medication
8. Running, results and history

## 1. What one report can hold

- A report is a list of conditions, all of which must be true, plus joins to other reports.
- It can ask about **one kind of clinical item at a time**: one coded entry, one reading, one vaccination, one medication. "Has COPD and is a current smoker" is two coded entries, so it needs two reports and a third that joins them.
- Conditions about the patient (age now, sex, registration) can sit in the same report as the clinical item.
- Conditions about the item (its date, the age when it happened, who recorded it, how many times) describe the clinical item in that same report. They mean nothing without one.
- In 3,749 exported reports, not one used the same kind of condition twice. If you need two, you need two reports.
- Free text can't be searched.

## 2. Who is counted

- **Deducted patients are left out by default.** To include them, set the registration status.
- **Test patients are never counted.** You can't prove a report by looking for your test patient in it.
- Patients waiting for a record merge are left out.
- **A new report counts people registered for GMS and people who have applied for GMS**, until you change it. The national rules want GMS only, so set it every time.
- Registration type matters. National QOF reports count only patients registered for GMS. Many local reports use "any type", which also counts temporary residents and people registered for another service, so the two totals differ even when the clinical logic is the same.
- Items marked as relevant to safeguarding children can stop a patient being shown in the results.
- **A hub or PCN unit may have no active patients of its own.** Then every ordinary report there counts 0, whatever the registration type. Two settings change that, and they answer different questions:
  - **Registration > Organisation Group** counts the patients of the practices in the group you choose. GMS works as usual with it. **It has to be on every report.** On the last report alone the count was still 0. A report that should leave people out finds nobody without it, so everyone who should be left out stays in.
  - **Registration > Registration Status** with deceased and deducted ticked counts everyone the hub itself has ever registered. That includes people who have died or left, so don't use it for a work list.
- At a unit that shares data with others (a hub, or a primary care network), the same report counts a different set of patients from the one a practice sees. Always say which unit a number came from.

## 3. Dates

- **After** and **before** leave out the day you type. **Between** counts both ends. "On or after 1 April 2026" therefore has to be written as after 31 March 2026, or as between 1 April and a later day.
- Fixed dates never move. For anything run more than once ("in the last 12 months"), use a date worked out from the day the report runs.
- "In the last 12 months" and "since 1 April" are different questions. Ask which one is meant if the request doesn't say.
- SystmOne can also work out a report as it would stand at the end of the financial year. That is what QOF totals use, and it's why a QOF figure can differ from "now".
- An "after today" or "before today" test leaves today out.

## 4. Ages

- **"Over 65" in SystmOne counts people who are 65.** It means "has reached their 65th birthday". "Under 65" leaves them out.
- In everyday English "over 65" often means 66 and up, or 65 and up. Say which one you built.
- Between two ages in years counts both ends. Between two ages in months or weeks leaves out the second.
- "Age now", "age at the time of the event" and "age at registration" are three different conditions.

## 5. Codes and clusters

- A **cluster** is a named list of codes kept up to date nationally. Reports that use one stay correct when codes change. Reports with typed-in codes slowly go out of date.
- Most cluster names in the public NHS England rules end in `_COD`. SystmOne usually shows the same cluster without the ending: `COPDRES_COD` is `COPDRES`. **Not always.** A few have two names: SystmOne holds osteoporosis as both `OSTEO` and `OST`, and palliative care as both `PALCARE` and `PC1`, and its own QOF reports use the second of each. The ethnicity clusters start with `CGPC`. Look the name up in `clusters.tsv`; don't work it out.
- Some older names live on in SystmOne after the rules drop them. A report that uses one still runs, on last year's list.
- "Has a code", "the most recent matching code" and "the earliest matching code" are different questions. With a date condition, the difference matters:
  - *any* code in the last year: at least one falls in the last year;
  - *earliest* code in the last year: the first ever falls in the last year, which is how you find new diagnoses;
  - *most recent* code before a date: the latest one **of all** falls before it. SystmOne finds the latest first and then looks at its date, so anyone with a newer entry drops out. It does not mean "the latest as things stood on that date".
- "Most recent" picks the latest **matching** code. It doesn't check that nothing later contradicts it. To find people who still have a condition, add "and no more recent code" from the resolved cluster.
- **A code doesn't end by itself.** Someone coded as living in a care home, housebound or on a care register keeps that code after it stops being true. Where there is a "no longer" cluster, use it. Where there isn't, say so in the assumptions, and suggest looking down the list of who was left out.
- A status such as smoking has several answers. The current answer is the latest code **from the whole family** (`SMOK`), checked against the answer you want. The latest "smoker" code alone still counts people who have since stopped.

## 6. Readings and blood pressure

- A reading can be asked for by its code or by cluster, as any reading or the most recent one, compared with a number.
- "Most recent reading under 7" and "any reading under 7" are very different questions. Patients nearly always need the first.
- Units aren't checked. A ratio can be stored as 0.65 or as 65, and laboratories have changed units over the years.
- **HbA1c has two cluster names.** The national `IFCCHBAM_COD` reference set in the [8 December 2026 NHS Primary Care Domain files](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/primary-care-business-rules/quality-and-outcome-framework-qof-business-rules/primary-care-domain-reference-set-portal./) contains three IFCC concepts covering diagnostic ranges, monitoring ranges and a general result. The national description alone understates its membership. Use `IFCCHBAM`, for QOF and for "the last HbA1c" or "has had an HbA1c". SystmOne also offers `IFCCHBAMD`. When it was last published nationally, in 2021, it held only the general result. In our one test the two found the same people. Check the units locally. A supplier may implement updates later. Use a numeric reading for a result and never infer a diagnosis from a threshold alone.
- **A code isn't always a reading.** A few people have a blood pressure code with no figures behind it. The cluster `BP` counts them; the Blood Pressure page doesn't.
- Blood pressure is its own kind of item. "More than 140/90" is true if **either** number is over. "Less than 140/90" is true only if **both** are under.

## 7. Medication

"On a statin" has no single meaning. Say which of these you built:

| You mean | Ask for | Who it misses |
|---|---|---|
| Has been given it lately | A medicine cluster under Coded Entries with an event date, or Medication with a start date | Someone whose supply is longer than your time limit |
| Is on repeat | Repeat Templates, current ones, best with a "last issued" date | People who only get it as an acute prescription |

- **If the medicine has a cluster in `clusters.tsv`, use it.** It works like any other cluster. SystmOne's own QOF reports do this for asthma treatment in the last 12 months and lithium in the last 6.
- With no cluster, the person fills in the Medication or Repeat Templates page. Those pages have their own date boxes ("Report on start date", "Last issued"), so use those, not Event Dates.
- A current repeat template can sit unused for years. Add "last issued" unless the question is about the template itself.
- If the person doesn't say how recent, six months is a fair starting point for something taken every day. State it, because it changes the number.
- **"Not on it" hides people who stopped lately.** With a six month limit, someone who stopped four months ago still looks treated. When that is the person who matters most, offer a second list: had it in the last six months, but not in the last three.
- A medicine supplied by a hospital or clinic may be missing, or entered once and never again. Either way that person looks untreated.
- Clusters and action groups last longer than lists of named products.

**Two medicine clusters people often need.** Read on OpenCodelists in December 2026, version of 30 June 2026:

- `ORANTICOAGDRUG`: warfarin, acenocoumarol, phenindione, apixaban, dabigatran, edoxaban and rivaroxaban. It has 418 codes, the same as `VITKANTAGDRUG` (161) and `DIRECTORANTICOAGDRUG` (257) together, so it is the one to use for "on a blood thinner". It has no heparins, aspirin or clopidogrel.
- `NCDALLSABA`, short acting relievers: not published there, so we can't say whether it includes nebuliser liquid or syrup. Ask the person to check.

**Counting medicines.** "More than 6 inhalers" can't be asked directly: SystmOne counts entries, not the number of items on each. Someone given two at a time has 8 inhalers from 4 entries, and is missed. When that matters, give two lists:

1. more than 6 entries: everyone here is over the limit;
2. fewer entries, but enough to get there two at a time (for more than 6, that is 4 to 6): a person adds these up from the record.

We haven't tested how SystmOne counts batches of repeat dispensing. Have the person count two or three patients they know by hand.

## 8. Running, results and history

- Reports read a copy of the data built overnight. The screen says what it is up to. Something recorded this morning isn't in today's figure.
- Running a joined report runs the reports it joins to.
- Changing a report clears the results of reports joined to it.
- Report Information shows a report as a diagram with SystmOne's own wording for each condition. It is the best check of an imported report: read it, don't trust the title.
- With a patient open, Report Information can run the report for that one patient and show which conditions they met. This also takes in what was recorded today.
- Report Information keeps earlier versions of a report, and one can be put back.
- The percentage column compares with either everyone at the organisation or the joined report, depending on a setting in the report. Check which before quoting it.
