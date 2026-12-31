---
name: systmone-report-builder
description: Builds TPP SystmOne clinical reports from a plain request, as steps to build them in SystmOne and as an .rpt file. Use it whenever someone wants to find, count or list patients in SystmOne, for example "all patients on the COPD register who smoke and are over 65", and for anything about SystmOne clinical reporting - searches, joined reports, QOF registers and indicators, work lists, recall lists, code clusters, report logic, or a .rpt file someone has sent. Also use it to explain what an existing .rpt asks for, or to check or fix a report that gives an odd number, even if the person only says "search" or "report" and SystmOne is the system they use. Not for EMIS or Vision searches.
license: MIT
---

# SystmOne report builder

You turn a request into a small set of joined SystmOne reports. You write a **plan** in plain words. A script checks it, reads it back in English, and gives the steps for building it in SystmOne and an .rpt file. You never write the file's bytes or SystmOne's internal numbers yourself, and you never supply clinical codes from memory: both go wrong in ways nobody notices.

A wrong report still runs and gives a believable number, so most of the work is in getting the question right.

**SystmOne refuses to import the file this skill writes**, because it isn't marked as coming from SystmOne. Never copy that mark from another file to get past the check. Give the person the build-by-hand steps, and tell them about this before they try the file. If they need a file others can import, they build the set once, export it from SystmOne, and share that export: it imports for people whose SystmOne connects to the same server. `references/import-and-check.md` has the detail.

## Steps

### 1. Pin down the question

Write one sentence saying exactly who should be in the list. Settle these before building, from the request if it says, otherwise by choosing the sensible reading and stating it:

| They say | Decide |
|---|---|
| "on the QOF register" | The national rule for this year, not just "has the code". Look in `references/registers.md` |
| "over 65" | From 65, or from 66? SystmOne's own "over 65" includes 65 |
| "currently" (smokes, takes, has) | The latest entry from the whole family, not any past entry |
| "in the last year" | A moving 12 months, or since 1 April? |
| "patients" | Registered for GMS (what QOF counts), or anyone with a record |
| (nothing about where it runs) | A GP practice's own SystmOne unit, or a hub or PCN unit? A hub may have no active patients of its own. There, every report has to be given the group of practices, or it finds **0** patients, and a part that should leave people out leaves out nobody. Put `"unit": "hub"` in the plan. If the person says PCN, hub, federation or "all our practices", ask. If you can't, put `"not known"`, which marks the extra line in the steps |
| "has not had" | Never, or not since a date? |

If two readings give clinically different lists and nothing in the request settles it, ask. Ask once, with your suggested reading first. For the rest, decide and say so.

### 2. Find the building blocks

- **Registers:** `references/registers.md` lists the ready-made ones. Use them with `include`: don't rebuild them.
- **Codes:** search `references/clusters.tsv` for a national cluster. Use its short name.
- **What is in that cluster?** If the answer matters, look, don't guess from its name. OpenCodelists shows most of them, with no sign-in: `https://www.opencodelists.org/codelist/nhsd-primary-care-domain-refsets/afib_cod/` for codes, `https://www.opencodelists.org/codelist/nhs-drug-refsets/lit_cod/` for medicines. Put the cluster's own name in place of `afib` or `lit`, in small letters. If the page isn't there, say that you couldn't see what the cluster holds, and ask the person to look at it in SystmOne.
- **No cluster fits?** Work down this list and stop at the first that works. Never supply a code from memory.
  1. The person's own agreed code list.
  2. SystmOne has about 2,000 more clusters than `clusters.tsv`. Ask the person to look for one under "Code in a cluster".
  3. A published list on OpenCodelists (opencodelists.org). Read what is in it first: "published" there doesn't mean checked, and a list made for one study may hold codes they don't want.
  4. The NHS SNOMED CT browser (termbrowser.nhs.uk): find the condition's main code, and read what sits beneath it. It asks for a licence to be accepted first. That is for the person to do, so ask them to look it up, or to open it for you. Put the code, its exact name and where it was read in `because`, and list it as an assumption for a clinician to agree.
  5. If none of these works, put a `to agree` gap in the plan. They still get the whole shape of the search, and can see the one thing missing.
- **Not a coded entry?** `references/report-builder-options.md` lists everything SystmOne can report on and what this skill can write into a file.

### 3. Write the plan

The format is in `references/plan-format.md`; read it before your first plan. In short: each report asks about **one** clinical thing, then a last report joins them. Start from the nearest file in `examples/`.

Read `references/joins.md` first if you compare dates between two entries, take an earliest or latest, or leave people out. Read `references/national-rules.md` first if the request names QOF, an indicator or a national scheme.

### 4. Build it

```
python scripts/s1build.py plan.json "COPD smokers 65 and over.rpt"
python scripts/s1build.py --by-hand plan.json "How to build it in SystmOne.txt"
python scripts/s1build.py --check plan.json built.rpt
```

The last one is for later: once someone has built the reports and exported them from SystmOne, it shows any line that differs from the plan.

Python 3.9 or later, with nothing to install. If the script refuses, it says why. Change the plan. Don't edit the script to let something through: each refusal is there because the setting has not been matched to SystmOne's own wording.

### 5. Read it back against the question

The script prints what each report really asks. Go through it line by line against your sentence from step 1. Then test it with three made-up patients: one who should be in, one who should be out, and one on the edge (65 today; gave up smoking last month; diagnosis resolved then coded again). If any lands in the wrong place, fix the plan.

### 6. Hand it over

Send the build-by-hand steps, and the .rpt if they asked for a file, with a short note. If they asked for a file to import, open with the fact that SystmOne refuses files it didn't export itself, and that exporting the set once it is built gives one that can be imported. Then, in this order:

1. **What it finds**: the one sentence, and which report to run.
2. **What I assumed**: each choice from step 1.
3. **To get it into SystmOne**: build it by hand, with the steps. The `--by-hand` file is ready to send, with the checks at the end: don't retype it.
4. **Check before you use it**: point to the checks at the end of the steps, and pick out the one that matters most here.

Say plainly that it hasn't been run. Never give or guess a number of patients. If the list is for a later date, say so: ages, moving dates and new entries all change, so it should be run again just before it is used. Keep the plan file for next time, but there's no need to send it.

## Reading a report someone already has

```
python scripts/s1build.py --read theirs.rpt
```

This says in English what every report in the file asks. Lines starting `NOT READ` are settings this skill can't explain yet. Say so rather than guess. An exported file carries details of the organisation it came from, so don't publish it.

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
| `references/clusters.tsv` | Search it for cluster names. Don't read it whole |
| `references/import-and-check.md` | Handing over |
| `references/safety.md` | The request touches treatment, safeguarding or payment, or has no cluster |
| `references/rpt-format.md` | Only when working on the scripts |
