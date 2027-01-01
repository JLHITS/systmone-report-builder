# What was tested, and what wasn't

Done in December 2026 on one live SystmOne unit in England: a hub shared by several practices, which connects over the internet. The import tests were then repeated by hand at a second unit, on the NHS network. Only report definitions and totals were looked at. No patient record was opened or changed.

## OpenCodelists in 1.5

Codex used the public CTV3 catalogue and reviewed a published asthma attack list. A new synthetic request asked for active GMS patients aged 23 to 61 with a matching entry in the past 19 months. The practice file read back with all 13 distinct codes, the age limits and both date boundaries. The hub plan produced manual steps with an organisation group and no file. A documentation address was used in testing.

These checks cover translation into a report definition. They do not establish clinical suitability, completeness of a list or import into any unit. No patients were involved. This release has not been tested with other agents.

## Current offline checks

The original client trials below describe the earlier release. The revised builder checks linked targets, organisation-group consistency and the raw criteria before reporting a match. It also validates the handover against the files on disk. These tests do not demonstrate import or clinical accuracy.

Version 1.4 changed two values in the file: the marker at the start of each report, and the source address when the operator sets one. We built every example and register, 50 plans holding 163 definitions, with versions 1.3.2 and 1.4. With those two values put into the 1.3.2 files, both versions gave the same bytes. The conditions, joins, IDs, read-back and manual steps were identical. The code that writes the file (`rptfile.py`) wasn't touched.

The revised COPD register uses seven reports, so the smoking and age example now has ten. An exhaustive date-only test examines 4,096 synthetic combinations of diagnosis, administrative coding and resolution. The explicitly dated exclusions match the strict-after rule in that model. Equal dates, future entries and the administrative window still need confirmation locally.

An additional comparison of 21 archived national exports found repeated titles in four files. Strict mode refuses ambiguous bindings. Criterion 302 was the most frequent unexplained setting and remains unsupported pending direct confirmation of its meaning. No native exports are distributed.

## Importing

At the hub, over the internet:

| Tested | Result |
|---|---|
| A file this skill wrote | **Refused.** SystmOne said reports can't be imported from a different SystmOne environment. See `import-and-check.md` |
| One report exported by SystmOne on the same unit | Imported, as a second copy |
| The original COPD example's six reports, made in SystmOne's Create Report window to the same plan, exported, imported to another category, and exported again | Imported. All six matched the plan both times, and the joins in the copy pointed at the copies |
| Two files exported by SystmOne elsewhere, on the NHS network | **Refused**, with the same message |

At a unit on the NHS network, on 31 December 2026:

| Tested | Result |
|---|---|
| Three files this skill wrote: the original COPD example (6 reports), a diabetes register (1) and diabetes case finding (12). The last two came from version 1.3, run by Codex | **All refused**, with the environment message again |
| One of the two files the hub had refused. Its server address wasn't this unit's | Imported, all 10 reports |
| A new report made at the unit, exported and imported again | Imported |

Later that day, in an NHS SystmOne environment:

| Tested | Result |
|---|---|
| A generated file with only its source address corrected | **Refused**, with a different message: invalid, corrupt or from a previous version |
| A generated file with its source address and the marker corrected | **Imported** |

The marker had been compared first across 13 native reports in four exports, some with different source addresses. It was the same in all of them. A separate binary comparison confirmed that no other byte of the contents had changed. So those two fields were enough, in that environment. The two fields were corrected after the files were made. No file straight from version 1.4 has been imported yet, and what was imported shows nothing about whether the patients found are right.

The six original definitions matched the earlier English comparison. One moving-date criterion had different internal calendar fields. The revised checker reports such differences.

## The file

| Tested | Result |
|---|---|
| Reading real exports and writing them back, byte for byte | 26 files, all identical. The largest of our own holds 111 reports |
| Files damaged on purpose | Refused, or the damage was kept exactly. Never quietly "repaired" |
| Every claim in `rpt-format.md` marked *certain*, held against every report we had | 3,749 different reports, no exceptions |

## The meaning of each setting

Each setting was matched to the words SystmOne shows for it in Report Information or on its Create Report pages, using more than 60 reports. Then:

| Tested | Result |
|---|---|
| Lines the read-back can't explain, in about 900 reports written by NHS staff | 5 of 3,380 |

## Made in SystmOne, then compared

Small test reports were built in SystmOne's own Create Report window, exported by SystmOne, and compared with what the script writes for the same question.

| Tested | Result |
|---|---|
| Reports with a matching plan | 26 |
| The same, line for line | 19. Five of these were second tries at the ones typed wrongly |
| The same but for a start day SystmOne keeps with a moving date | 2. The script writes the start day that SystmOne's own reports use |
| Typed wrongly | 5. In each, SystmOne had not taken an age or a date we typed, because the cursor was still in the box |
| Moving dates | SystmOne's page read back "24 months ago", "90 days ago" and "1st of April, this year" for the clicks the steps give. "6 months ago" also works when it is set up on the 31st |
| The steps for a blood pressure, a count of entries and a reading | Followed on screen, and the exported reports matched the script's |

This compares what the reports *ask*. It doesn't show that the patients found are the right ones.

## Run, and the counts compared

38 reports of the same kind were then built with the practices' group set, and run on their current GMS patients. Each question was asked two ways, with a report for the people one way found and the other didn't. We looked only at totals. They belong to the practices, so they aren't given here.

| Question | Result |
|---|---|
| Does "after" leave out the day itself? | Yes. "After 1 April" missed those seen only on 1 April. "After 31 March" found them all |
| Most recent entry, before a date: the latest of all, or the latest before it? | The latest of all. The totals fit exactly |
| An exclusion with no organisation group, at a hub | Left out nobody. With the group, it left out exactly the people it should |
| Current smoker: two reports, or one | The one-report way found nobody extra and missed fewer than 1 in 1,000 |
| Does "Over 65" include people who are 65? | Yes, all of them |
| "Either" on the page for two reports, and "any" on the page for more | The same count |
| `LSMOK` (smoker) without `SMOK` (any smoking entry) | Nobody |
| `NCDNURSHOME` or `NCDRESIDHOME` without `NCDCAREHOME` | Nobody, so `NCDCAREHOME` covers both |
| `HOMEAMBBP` without `BP` | Nobody, so `BP` covers home readings |
| The Blood Pressure page against the cluster `BP` | Everyone on the page is in the cluster. Fewer than 1 in 200 are in the cluster only |
| `IFCCHBAM` against `IFCCHBAMD`, since April | The same people |

This was one group of practices on one day. It shows how the settings behave, not that any patient was coded properly.

## Tried by other agents

Fresh agents, who had not seen this work, were given requests with and without the skill. Another agent marked the answers against a fixed list.

| Round | With the skill | Without it |
|---|---|---|
| 1 | 22 of 22 | 11 of 22 |
| 2, after changes | 24 of 24 | 16 of 24 |
| 3, two new requests | 15 of 15 | Not tried |

**Then from the public page alone.** On 31 December 2026 two fresh agents, both Claude, were given a request and either the link or the ZIP, and nothing else. The one with the ZIP had no internet and a request that wasn't in the examples. Both made a file that matched its plan, first time, and both warned that SystmOne might refuse it. The gaps they reported have been put right since. Codex has since made two diabetes files that read back cleanly. ChatGPT and Gemini haven't been tried.

**Version 1.4, from the ZIP alone.** Two fresh agents, both Claude, were given requests that weren't in the examples. For a practice, with a made-up source address, one made a configured file that matched its plan. It kept the address out of its reply, plan and steps, noticed that it was an example address, and said that the import might be refused. For a hub, asked for a file to text people from the same day, the other explained why there was no file and sent steps. It said that each record should be opened before anyone was texted. Nothing they made was tried in SystmOne. The gaps they reported in the import wording have been put right since, so the final wording hasn't been through a round. Codex, ChatGPT and Gemini haven't been tried with this version.

In round 3 the agent doing the marking was also asked what the list had missed. It found faults in work that had passed everything: a final list the closing checks never mentioned, a comparison that could not match, and a step that didn't name its box. Those came from the script's fixed wording and have been put right since, so the version you have hasn't been through a full round.

These are small numbers. The same four requests were used in rounds 1 and 2, the skill was changed after each round, and the lists were written by the skill's author. They show that the instructions can be followed. They don't show that the reports are clinically right.

## What the tests put right

Each of these gave a believable report that was wrong. They show where to look when a number is odd.

- **Date comparisons change direction.** With one join, SystmOne stores a date comparison from the joined report's side. With two, it stores it from this report's side. An earlier version of the builder wrote "after" where it meant "before".
- **Two joins and one date comparison** compares the two joined reports with each other, not with this report.
- **Joins can't be mixed freely.** With three or more, they are all of one kind.
- **"First or new episode"** is part of the national rule for the cancer and depression registers. An earlier version of the registers missed it.
- **Cluster names** differ from the national ones in places. All the names in `clusters.tsv` are in SystmOne's own list.
- **The organisation group at a hub.** Our first 46 test reports all counted 0. We first blamed the registration type, and that was wrong: any type also gave 0. The hub had no active patients of its own. With the organisation group set, the same questions found patients, GMS included. With it on the last report but not the joined one, the count went back to 0.
- **Earliest of the most recent.** SystmOne could not run a report that takes the earliest of a report that already picks one entry. The script now refuses it.
- **The earliest of either.** The script let a report take the earliest date from an "in any". SystmOne refused it, whichever page the "in any" was built on. The script now refuses it too, and `joins.md` gives another way to ask.
- **Readings.** The script accepted any cluster for a reading. SystmOne's Numerics page offers only some of them, and the script now knows which.
- **A new report counts people who have applied for GMS** as well as those registered, unless you change it.

## The registers

The original definitions were reviewed against the QOF v51 reports. A comparison of conditions does not establish patient-level equivalence. SystmOne's own reports count to the end of the payment year, and ours count to today, so the two can differ by a few people.

Version 1.6 added 13, which completes the v51 set. `tests/test_registers.py` holds the national rule for all 34, written again from the rule documents, and compares it with each definition on thousands of made-up patients whose dates, ages and results sit at the cut-offs. Each definition was then changed on purpose, one small part at a time. Every change that alters who is found was noticed. All 34 agree with the rules, but for the one case `registers.md` gives under `NDH_REG`.

That tests the logic as we understand SystmOne to work. The 13 new ones haven't been imported, run or counted in SystmOne.

## Not tested

- Importing a file straight from version 1.4, with nothing corrected afterwards.
- Importing a corrected file over the internet, at a second NHS environment, or with another version of SystmOne.
- Whether the marker changes between versions of SystmOne.
- The counts of an imported generated report against a trusted QOF report.
- Importing on the NHS network a file exported over the internet.
- Running or counting reports at any unit but the one hub, and other versions of SystmOne.
- Any result against patients' notes. That is for the people who use the report: see `import-and-check.md`.
- The counts of a report that takes an earliest or latest from another. It saved and ran, but SystmOne doesn't allow the organisation group on one, so at the hub it could only count 0.
- The way round for "the earliest of either" was checked by logic, on 200,000 made-up histories, and not in SystmOne.
- Anything the options page marks "by hand".
- The 13 registers added in version 1.6, and what the two combined ethnicity clusters hold.
- How "more than so many" counts issues of a medicine, batches of repeat dispensing above all.
