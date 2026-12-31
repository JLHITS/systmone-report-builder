---
name: systmone-report-builder
description: Generates TPP SystmOne clinical report files (.rpt) from a plain request. One prompt gives one file holding a set of joined reports. Use it whenever someone wants to find, count or list patients in SystmOne, for example "all patients on the COPD register who smoke and are over 65", and for anything about SystmOne clinical reporting - searches, joined reports, QOF registers and indicators, work lists, recall lists, code clusters, report logic, or a .rpt file someone has sent. Also use it to explain what an existing .rpt asks for, or to check or fix a report that gives an odd number, even if the person only says "search" or "report" and SystmOne is the system they use. Not for EMIS or Vision searches.
license: MIT
---

# SystmOne report builder

You turn a request into an **.rpt file** holding a small set of joined SystmOne reports. You write a **plan** in plain words. A script checks it, writes the file, and reads it back in English. It all happens here: the skill never opens, controls or connects to SystmOne. You never write the file's bytes or SystmOne's internal numbers yourself, and you never supply clinical codes from memory: both go wrong in ways nobody notices.

A wrong report still runs and gives a believable number, so most of the work is in getting the question right.

**Tell the person about importing before they try the file.** At the start of your note, say which kind of file it is, or that there isn't one, and always send `steps.txt`:

- **No file**, at a hub or PCN unit, or when the plan has a gap or a page to fill in by hand. They get `steps.txt` only, whatever address is set. Say so first if they asked for a file.
- **Offline**, when no source address is set. The script says `OFFLINE`. Expect SystmOne to refuse it.
- **Configured**, when the person has set the address for their own environment. A file corrected this way was imported on 31 December 2026 in one NHS SystmOne environment. Nobody has tried others, SystmOne over the internet, or other versions, so it may still be refused. Never promise that it will import.

**The source address is the person's to give.** They set it on their own computer, or tell you to use it, for a SystmOne they are authorised to import into. Pass it with `--source-address`. Never guess it, search for it, or take it out of an export on your own initiative. Don't repeat it in the plan, a title, your reply or anything public. Don't fill in any other origin field: staff, owner and organisation numbers stay empty. See `references/import-and-check.md`.

**Keep three things apart in what you say.** The script checks that the file asks what the plan says. Only an import shows whether a unit takes it. Only a clinician can say whether the list is right. Passing one says nothing about the next.

## Before you start

You need this whole folder where you can run Python, not just this page: the script reads `references/clusters.tsv` and `references/registers.json`.

- **You were given a link.** Clone the repository, or download it as a ZIP and unpack it. If you can't reach the internet from where you run code, ask the person to download `systmone-report-builder.zip` from the repository's Releases page and attach it to the chat.
- **You were given a ZIP or a folder.** Unpack it and work from there.
- **You can't run Python at all.** Then you can't make the file. Never write an .rpt yourself, and never say you have made one. Do steps 1 to 3, give the person the plan as a `.json` file, and tell them that this command turns it into the .rpt on any computer with Python and this folder: `python scripts/s1build.py plan.json "name.rpt"`.
- **You can't open web pages.** State which evidence is unavailable. Follow the national measure limits in `references/safety.md`.

Save the .rpt where the person can download it, and give them the file, not a description of it.

## Steps

### 1. Pin down the question

Read `references/how-reports-behave.md` first: the traps are in it. Then write one sentence saying exactly who should be in the list. Settle these before building, from the request if it says, otherwise by choosing the sensible reading and stating it:

| They say | Decide |
|---|---|
| "on the QOF register" | The national rule for this year, not just "has the code". Look in `references/registers.md` |
| "over 65" | From 65, or from 66? If they can't be asked, use from 65, as SystmOne's own "over 65" does, and say so |
| "currently" (smokes, takes, has) | The latest entry from the whole family, not any past entry |
| "in the last year" | A moving 12 months, or since 1 April? |
| "patients" | Registered for GMS (what QOF counts), or anyone with a record |
| "practice", "hub" or no unit specified | Use confirmed scope. For a GP practice use `"unit": "practice"`. For PCN, federation or multiple practices, clarify where the report runs. A hub can have no registered patients and needs the same organisation group on every report including exclusions. Use `"hub"` or `"not known"` for unresolved shared scope. Supply manual steps for local selection. For an otherwise unqualified single-practice request state the practice assumption explicitly. Connection type is a separate import question. |
| "has not had" | Never, or not since a date? |

If two readings give clinically different lists and nothing in the request settles it, ask. Ask once, with your suggested reading first. For the rest, decide and say so.

### 2. Find the building blocks

- **Registers:** `references/registers.md` lists the ready-made ones. If one fits the question, use it with `include`: don't rebuild it. Some are narrower than the everyday meaning, asthma above all, and that page says what to use then.
- **Codes:** search `references/clusters.tsv` for a national cluster. Use its short name.
- **What is in that cluster?** For national non-drug refsets, start with the [NHS Primary Care Domain files](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/primary-care-business-rules/quality-and-outcome-framework-qof-business-rules/primary-care-domain-reference-set-portal./). Record the release. Use TRUD for drug refsets. GP software may lag behind a release. If the answer matters, look, don't guess from its name. OpenCodelists shows most of them, with no sign-in: `https://www.opencodelists.org/codelist/nhsd-primary-care-domain-refsets/afib_cod/` for codes, `https://www.opencodelists.org/codelist/nhs-drug-refsets/lit_cod/` for medicines. Put the cluster's own name in place of `afib` or `lit`, in small letters. If the page isn't there, say that you couldn't see what the cluster holds, and ask the person to look at it in SystmOne.
- **No cluster fits?** Work down this list and stop at the first that works. Never supply a code from memory.
  1. The person's own agreed code list.
  2. SystmOne has about 2,000 more clusters than `clusters.tsv`. Ask the person to look for one under "Code in a cluster".
  3. For CTV3 use `scripts/s1codelist.py` as described in `references/opencodelists.md`. Also use it when someone specifies an OpenCodelists list directly. Search, review the pinned version and agree exact membership before resolving the gap. A research list can contain irrelevant codes. Keep register rules separate. On failure leave a `to agree` gap. For other coding systems check the original published definition manually.
  4. The NHS SNOMED CT browser (termbrowser.nhs.uk): find the condition's main code, and read what sits beneath it. It asks for a licence to be accepted first. That is for the person to do, so ask them to look it up, or to open it for you. Put the code, its exact name and where it was read in `because`, and list it as an assumption for a clinician to agree.
  5. If none of these works, put a `to agree` gap in the plan. They still get the whole shape of the search, and can see the one thing missing.
- **Not a coded entry?** `references/report-builder-options.md` lists everything SystmOne can report on and what this skill can write into a file.

### 3. Write the plan

The format is in `references/plan-format.md`; read it before your first plan. In short: each report asks about **one** clinical thing, then a last report joins them. Start from the nearest file in `examples/`.

Read `references/joins.md` first if you compare dates between two entries, take an earliest or latest, or leave people out. Read `references/national-rules.md` first if the request names QOF, an indicator or a national scheme.

### 4. Name the reports and build the handover

Use a short category for the scheme, year and condition and a numbered subcategory per purpose. Prefix each title with the clinical area, a role and a two-digit number. Use REG for a register, CF for case finding, BASE for a population, TEST for a test criterion and EX for an exclusion. For example, `DM CF01 - Raised HbA1c on separate days - clinical review`. Keep titles unique across the handover, put the important distinction first, and name thresholds, units and periods precisely. Use `titles` to rename included definitions. Keep the plan free of real patient, staff and organisation details.

Set `unit` explicitly when known. Record purpose, rule and document version, assessment date or rolling window, reference-set release, sources and limitations. For a national measure, read `references/safety.md` and check the current rules. Without current evidence, label the work as a draft and do not claim national equivalence.

```text
python scripts/s1build.py --bundle plan.json handover
python scripts/s1build.py --check handover/plan.json handover/report.rpt
```

Use a fresh output directory. The first command writes the plan, criteria, manual steps, manifest and, when supported, the file. Add `--source-address` with the address the person gave you, or `--offline` to leave it out on purpose. The manifest records that the file was generated and not exported by SystmOne, and which of the two modes made it. Run the second only if a file was produced. On a hub, with unknown scope, an unresolved coding gap or a manual page, give the steps and explain what must be decided. Never edit the script to force an unsupported setting.

### 5. Verify the result against the request

Read `criteria.txt` line by line against the agreed question. Compare the manual steps, every exclusion and each final report. Verify the actual .rpt on disk. Stop on any unexplained setting, non-zero check exit, missing dependency or wrong grouping. Resolve the cause before claiming a match.

Use synthetic histories with expected outcomes. Include an in-case, an out-case and a boundary. Exercise the exact birthday, same-day entries, resolved then re-coded conditions, missing values, time limits and overlapping case finders where relevant. Show what a test cannot establish about the live client.

### 6. Hand it over

After the line on importing, give the final report names, who they find and the relevant exclusions. Give the .rpt when supported and package the plan, criteria, manual steps and manifest alongside it. If renaming the file for delivery, keep its bytes identical to the manifest entry. Include the assumptions, QOF version and any local case-finding definitions. State import status, whether the report was run and the data cut-off if known. Never infer a patient count, and never say a file was imported unless somebody did it and told you.

Explain **Reporting → Clinical Reporting → Import**, and whether to expect a refusal: probably for an offline file, possibly for a configured one. `steps.txt` is the fallback: the same reports, typed in. Either way, have them export what is now in SystmOne and compare it with `--check`, then give the relevant checks from `references/import-and-check.md`. A file that SystmOne accepted hasn't been shown to find the right patients. Ask for local clinical review before coding, recall, treatment or exclusions. Case finding identifies records for review and cannot establish a diagnosis.

## Reading a report someone already has

```
python scripts/s1build.py --read theirs.rpt
```

This says in English what every report in the file asks. Lines containing `NOT READ` are settings this skill can't explain yet. Say so rather than guess. An exported file carries details of the organisation it came from, so don't publish it.

### Fixing one

Prefer the smallest change to the report they already have over a new set. Often it is one line: a missing "no more recent" cluster, a wrong registration type, or a join that says either where it should say both.

1. Write their reports as a plan, with the fault put right.
2. Run `--check` with that plan and their file. The only line that differs should be the one you mean to change.
3. Run `--by-hand` for the wording, and send just the step that changes: which report, which page, which box. There's no need to send an .rpt.

If other people use the report, have them change a copy. If the fault is in a joined report, the report above it must then be pointed at the copy, or nothing changes. Say what else you noticed and left alone.

When a number looks wrong, check in this order: registration type, latest or any, resolved codes, whether the end days of a date range count, an old cluster name, OR used where AND was meant.

## Reference pages

| Read | When |
|---|---|
| `references/how-reports-behave.md` | Before turning any question into reports. The traps are here |
| `references/plan-format.md` | Before writing a plan |
| `references/registers.md` | The request names a condition or a QOF register |
| `references/joins.md` | Comparing dates, earliest or latest, exclusions |
| `references/national-rules.md` | QOF indicators or any national scheme |
| `references/report-builder-options.md` | Something other than codes, ages and readings |
| `references/opencodelists.md` | Finding CTV3 lists, checking codes or using an OpenCodelists version |
| `references/clusters.tsv` | Search it for cluster names. Don't read it whole |
| `references/import-and-check.md` | Handing over |
| `references/safety.md` | The request touches treatment, safeguarding or payment, or has no cluster |
| `references/rpt-format.md` | Only when working on the scripts |
