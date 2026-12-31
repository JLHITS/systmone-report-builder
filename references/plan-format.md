# The plan

A plan is one JSON file. It says what you want in words the builder knows. If the builder doesn't know a word, it stops and says so.

## Contents

1. A whole plan
2. The top level
3. Each report
4. Everything a report can ask
5. Joins
6. When the builder says no

## 1. A whole plan

"Patients on the COPD register who currently smoke and are 65 or over":

```json
{
  "question": "Patients on the QOF COPD register, aged 65 or over, whose latest smoking entry says they smoke",
  "basis": "QOF business rules v51 (2026/27)",
  "folder": ["Report builder", "COPD"],
  "assumptions": [
    "\"Over 65\" includes people who are 65",
    "Current smoker means the latest smoking entry of any age, not only one from this year"
  ],
  "include": ["COPD_REG", "CURRENT_SMOKER"],
  "reports": [
    {
      "key": "answer",
      "title": "COPD register, current smoker, 65 and over",
      "patients": "gms",
      "where": [{"ask": "age", "from": 65}],
      "join": {"in all": ["COPD_REG", "CURRENT_SMOKER"]}
    }
  ]
}
```

This example has ten reports including the two explicit resolution exclusions.

## 2. The top level

| Part | Needed | What it is |
|---|---|---|
| `question` | Yes | One sentence saying who should be in the list |
| `folder` | Yes | The SystmOne category, or a category and a sub-category. If the person doesn't say, use `["Report builder", "<the condition>"]` |
| `reports` | Yes | Your own reports, the final one first. Use `[]` for a standalone included register |
| `include` | | Ready-made registers from `registers.md`. Join to them by the same name |
| `assumptions` | | Every choice you made that the person didn't state |
| `unit` | | `"practice"` (the default); `"hub"`, for a hub or PCN unit that reports on its member practices; or `"not known"`, when they mentioned a hub or PCN and can't be asked. `"hub"` puts the organisation group on every report, the ready-made registers included. The person picks the group, so you get steps and no .rpt. `"not known"` gives one set of steps with those lines marked, and no .rpt either. If nobody mentioned a hub, leave `unit` out |
| `basis` | | The rule document and version you followed |
| `main` | | When several outputs exist, list exactly the final keys once each. Omit for a single output. |
| `titles` | | Map known keys to unique display titles, including `DM_REG` or `COPD_REG.admin`. References keep their original keys. |
| `purpose` | | Plain-language intended use, for example local review at run date. |
| `sources` | | List of strings with source URL, issue date, document version, reference-set release and checks performed. |

## 3. Each report

| Part | Needed | What it is |
|---|---|---|
| `key` | Yes | A short name, used only inside the plan |
| `title` | Yes | The title in SystmOne. Up to 140 characters, no semicolon |
| `patients` | | Registration type: `gms`, `private`, `temporary`, `applied`, `walk-in`, `another service`, `no type`, `online user`, a list of these, or `any`. Leave it out and SystmOne uses its default |
| `where` | | A list of things to ask (section 4) |
| `join` | | How it uses other reports (section 5) |

Put `"patients": "gms"` on **every** report when you follow QOF, including the parts. That is right at a hub too, with `"unit": "hub"`.

Each report can ask about **one** clinical thing: one cluster, one code list, one reading or blood pressure. Anything else about that same thing (its date, how many, no later code) goes in the same report. A second clinical thing needs a second report and a join.

## 4. Everything a report can ask

Use a complete catalogue. Empty selections, blank evidence, duplicate JSON fields and reversed rolling ranges cause a refusal. The script validates format and known names. The reviewer must still verify provenance and code membership.

### Clusters and codes

For a published CTV3 list, see [OpenCodelists](opencodelists.md). Use the helper to replace a named gap with exact codes and evidence before building.

```json
{"ask": "cluster", "name": "COPDDIAG", "which": "latest"}
{"ask": "no later cluster", "name": "COPDRES"}
```

`which` is `any`, `latest` or `earliest`. `no later cluster` means that no code from that cluster has a later date. Add `"new episodes": true` to count only entries recorded as a first or new episode. The cancer and depression registers need it; the other QOF registers don't mention it.

```json
{"ask": "codes", "system": "snomed", "which": "any", "with children": ["..."], "because": "The person gave this list"}
{"ask": "no later codes", "system": "snomed", "exactly": ["..."], "because": "..."}
```

`exactly` takes the codes listed. `with children` takes those and every code beneath them. `system` is `snomed` or `ctv3`. `because` is required: say where the list came from, for example `"NHS SNOMED CT browser, UK edition, read on 31 December 2026"`, with the exact name of each code.

### Medicines

A cluster of medicines is asked for like a cluster of codes. "Lithium in the last 6 months" is:

```json
{"ask": "cluster", "name": "LIT", "which": "latest"}
{"ask": "date", "after": {"months ago": 6}}
```

If `clusters.tsv` has none for the medicine, use `by hand`:

```json
{"ask": "by hand", "page": "Clinical > Repeat Templates", "set": "choose allopurinol, leave it on \"Report only current repeat templates\", tick \"Last issued\" and set it to after 6 months ago"}
```

### Readings

```json
{"ask": "reading", "cluster": "FEV1FVC", "which": "latest", "is": "under", "value": 0.7}
{"ask": "measurement", "of": "bmi", "which": "latest", "is": "at least", "value": 30}
{"ask": "blood pressure", "which": "latest", "is": "over", "value": [140, 90]}
```

For a latest numeric result with a second numeric exclusion, specify the two criteria together. For example, use the following pair only when the intended question explicitly calls for it and the cluster has been checked locally.

```json
{"ask": "reading", "cluster": "IFCCHBAM", "which": "latest", "is": "at least", "value": 48}
{"ask": "no later reading", "cluster": "IFCCHBAM", "is": "any"}
```

- `is` can be `under`, `over`, `at most`, `at least`, `between` (two values) or `any` (no value).
- `measurement` knows `height`, `weight` and `bmi`.
- A reading needs a cluster with `yes` under `reading` in `clusters.tsv`. SystmOne's Numerics page doesn't offer the others.
- Match a cluster to a cluster, a code list to a code list and a numeric cluster to a numeric cluster. Use explicit date joins for different kinds.
- `no later cluster`, `no later codes` and `no later reading` go with `latest` (or `earliest` for codes), never with `any`.
- For any blood pressure at all, ask for the cluster `BP`. It includes home readings, and the few entries that have a code but no figures.
- **"Has had the test"**: use `reading` with `"is": "any"`, so that an entry with no result doesn't count as tested. Use `cluster` if a declined or unsuccessful entry should count, or if the test has no number.
- Blood pressure `over` means **either** number is over. `under` means **both** are under. So "over 139/89" and "not under 140/90" are the same people, but "over 140/90" leaves out 140/90 itself.

### Dates and counts

These describe the clinical thing in the same report.

```json
{"ask": "date", "after": "2026-03-31"}
{"ask": "date", "before": {"months ago": 12}}
{"ask": "date", "between": ["2026-04-01", "today"]}
{"ask": "date", "financial year": "this"}
{"ask": "more than", "matches": 4}
{"ask": "age at event", "from": 18}
```

- `on`, `after`, `before`, `between` or `financial year` (`this` or `last`, from 1 April to 31 March).
- A day is `"2026-04-01"`, `"today"`, `{"days ago": 90}` or `{"months ago": 12}`.
- `more than` counts entries in the same report: `"matches": 4` is five or more. One prescription for two inhalers is one entry: see "Counting medicines" in `how-reports-behave.md`.
- `after` and `before` leave that day out. `between` counts both ends. For "on or after 1 April" write `"after": "2026-03-31"`.

### About the patient

```json
{"ask": "age", "from": 65}
{"ask": "age", "under": 18}
{"ask": "age", "between": [50, 74]}
{"ask": "sex", "is": "female"}
{"ask": "born", "before": "1961-04-01"}
{"ask": "registered", "after": {"months ago": 12}}
{"ask": "status", "is": ["active", "deceased"]}
```

- `from` counts the age itself: `from 65` is 65 and over. For 66 and over write `from 66`.
- `sex` takes one or a list of `female`, `male`, `indeterminate`, `unknown`.
- `status` is only needed to bring in people who have died or left. SystmOne leaves them out unless told.

### Gaps and pages this skill can't write

```json
{"ask": "to agree", "what": "the codes your practice uses for housebound", "page": "Clinical > Coded Entries"}
{"ask": "by hand", "page": "Clinical > Vaccinations", "set": "influenza vaccination given, any brand"}
```

Use `to agree` when there is no cluster and no agreed code list. `page` is where the answer will go, if you know. Use `by hand` for anything `report-builder-options.md` marks "By hand". Each counts as the report's one clinical thing, so it can have a date. Both show in the read-back and the build-by-hand steps, and the script won't make an .rpt while there is one.

## 5. Joins

```json
"join": {"in all": ["register", "smoker"]}
"join": {"in all": "register", "not in": "declined"}
"join": {"in any": ["stroke", "tia"]}
"join": {"in at least": ["copd", "chd", "diabetes"], "number": 2}
"join": {"earliest in": "any diagnosis code"}
"join": {"dated": {"after": "diagnosis"}}
"join": {"dated": {"around": "diagnosis", "days before": 93, "days after": 186}}
"join": {"dated": [{"on or after": "invite 1"}, {"on or before": "diagnosis", "days": 93}]}
"join": {"compare": {"first": "resolved", "is": "after", "second": "diagnosis"}}
```

Two of two is built as both. Use a minimum-match threshold for three or more joined reports.

One report takes one join, two joins, or three or more **of the same kind**. Two can be `in all` with `not in`, or two `dated`. `compare` sets two reports' dates against each other. `joins.md` has the table and explains each one.

`dated` compares the date of this report's own clinical thing with the date in the other report.

## 6. When the builder says no

| It says | Do this |
|---|---|
| asks about two clinical things | Split it into two reports and join them |
| has a date without the code or reading it is about | Move the date to the report with the code in it |
| is not in clusters.tsv | Search `clusters.tsv` by description. SystmOne's name can differ from the national one |
| needs "because" | Say where the code list came from. If the honest answer is memory, look the code up or ask the person for a list |
| uses the date in a report that has none to give | Join to the report with the code in it. For the earliest or latest of two kinds of code, see `joins.md`, section 3 |
| mixes kinds of join, joins of different kinds, has both 'dated' and 'not in' | Put the odd one in its own report and join to that |
| not joined to anything | A report was left over. Join it, delete it, or list the final ones in `main` |
| Nothing called ... can be asked | Look it up in `report-builder-options.md`. If it has to be built by hand, use `by hand` |
