# Importing the file, and checking the reports

## Which files SystmOne takes

| The file | What happened when we imported it |
|---|---|
| Made by this skill up to version 1.3.2: four files, of 1 to 12 reports | **Refused** at both units: one that connects over the internet, one on the NHS network (HSCN) |
| Made outside SystmOne, with only the source address corrected | **Refused**, with a different message: invalid, corrupt or from a previous version |
| Made outside SystmOne, with the source address and the marker both corrected | **Imported**, in one NHS SystmOne environment, on 31 December 2026 |
| Exported by SystmOne at the same unit | Imported, at both units. Six joined reports came in with new numbers of their own, and still matched the plan |
| Exported by SystmOne somewhere else on the NHS network | Refused on the internet unit (two files). One of the two was then tried on the NHS network: all 10 reports imported |

The usual message is that reports can't be imported from a different SystmOne environment.

**Two fields decided it, not what the reports ask:**

- **The source address**, at the top of the file. The NHS network and the internet behave as two separate environments. A native file from a different server address on the same network was accepted, so the address doesn't have to be your own unit's. We don't know exactly how SystmOne decides.
- **The marker**, the first number of every report. It was the same in 13 reports from four native exports, whatever their source address. Up to version 1.3.2 the skill wrote -1 there. It now writes the number seen in native files. What it means is unknown, and TPP hasn't confirmed it.

Nothing else had to change. The staff, owner and organisation numbers stay empty.

**This is one result in one environment.** We don't know whether it holds for SystmOne over the internet, for other units or for other versions, and a SystmOne update could change it. The files that were imported had the two fields corrected after they were made. Version 1.4 writes both itself, but we haven't imported a file straight from it.

## Set your source address

Do this only for a SystmOne you are authorised to import reports into, and with the agreement of whoever runs it for your organisation. The check belongs to TPP, which hasn't endorsed made files. You can ask through them, or see [TPP's integration page](https://tpp-uk.com/resources/integration-request/).

**Find it.** Export any report from the SystmOne where the file will be imported. In this folder, run:

```
python -c "import sys; sys.path.insert(0, 'scripts'); import rptfile; print(rptfile.load(sys.argv[1]).source_address)" export.rpt
```

**Set it** in one of these ways. If there is more than one, the first in this list wins:

| Where | How | Lasts for |
|---|---|---|
| Command line | `--source-address <address>`, with `plan.json out.rpt` or `--bundle` | One file |
| Environment variable | `SYSTMONE_SOURCE_ADDRESS` | As long as you set it for |
| Local file | `systmone.local.json` in this folder, beside `SKILL.md`: `{"source_address": "<address>"}` | Every file you make |

It has to be one IPv4 address. If a setting is wrong the script stops: it doesn't fall back to an offline file. Git ignores the local file, and the packaged ZIP never includes it.

**Offline mode.** With nothing set, or with `--offline`, the file gets the placeholder `127.0.0.1`. That is right for looking at definitions, testing, or publishing an example. Expect SystmOne to refuse the file.

**Tell the two apart.** `manifest.json` says `"native_export": false` for everything the script makes, and `report_file` says `configured` or `offline`. It says where the address was set and not what it is. The `.rpt` itself does hold the address, so don't publish a configured one. Nothing inside an `.rpt` says that it was generated, so keep the manifest with it.

### Test it where you are

Use an authorised test setting and an empty category. Do these in order, and stop at the first that fails:

1. Export a report from this SystmOne and import that file again, unchanged. If that is refused, the problem isn't the builder.
2. Set the address and make a small file: `python scripts/s1build.py --bundle examples/diabetes-recall-no-hba1c.json test-import`. Check that the manifest says `configured`.
3. Import `test-import/report.rpt`. Note the exact message if it is refused.
4. If it goes in, open **Report Information** and expand the joins. Each should point at the new copies.
5. Export the imported reports and compare them with the plan: `python scripts/s1build.py --check test-import/plan.json reexport.rpt`.
6. Do the rest of [Check before you use it](#check-before-you-use-it). Then try a set with more joins.

Keep the outcomes separate. Record the file's SHA-256, builder version, SystmOne version, unit type, connection type, outcome and any message locally. Never publish exports, addresses, identifiers or patient lists.

## Import it

1. **Clinical Reporting**, then **Import**, then choose the `.rpt` file. The name must end in `.rpt`.
2. If SystmOne says the reports are from a different SystmOne environment, or that the file is invalid, corrupt or from a previous version, it has refused the file. Check that nothing was added. See "If it is refused" below.
3. Otherwise it says how many reports it read. Press **Ok**.
4. It then asks for a category. **Keep Existing Categories** leaves the set where the file says. If you choose another, it asks whether to move them there.
5. Importing adds new copies. It doesn't replace reports with the same name, so importing twice gives you two of each.
6. Nothing runs until you run it.

You need the right to change clinical reports. If the button is missing or grey, ask your SystmOne administrator.

## If it is refused

| The message | Look at |
|---|---|
| From a different SystmOne environment | The source address. Does `manifest.json` say `offline`? Was the address taken from an export made in this SystmOne? |
| Invalid, corrupt or from a previous version | The marker. Was the file made by a version before 1.4? If it wasn't, this SystmOne may want a different one. Report it, without the file |

Don't keep changing fields to get a file in. The same reports can be typed into SystmOne:

```
python scripts/s1build.py --by-hand plan.json "How to build it in SystmOne.txt"
```

This writes the same reports as steps: which page of SystmOne's report builder, which box, and what to put in it. They are in the order to build them, because a report can only join to one that already exists.

1. In SystmOne, open **Clinical Reporting** and press **New**.
2. Give the report the name and category shown. A category of its own keeps the set together and makes it easy to remove.
3. Fill in each line, then press **Ok**. Do the next report.

### Then check what is in SystmOne

Do this for reports you typed in, because it is easy to miss a tick, and for reports you imported, because an import that worked doesn't show that every setting and join arrived. Select them, press **Export**, and compare the file with the plan:

```
python scripts/s1build.py --check plan.json built.rpt
```

The default check compares the complete set. Both files must have unambiguous titles, unique report IDs, valid row ownership and closed, acyclic joins. The checker resolves links inside each file and compares types, operators, parameters, target titles, offsets, units and thresholds. Reassigned IDs, audit details and changed category names are allowed. Differences in moving-date fields are surfaced even if the two descriptions read alike. A difference can require local investigation without implying a different clinical result.

Use `--check-subset` only when deliberately checking part of a larger export. It permits extra reports but rejects ambiguous titles and broken links. The checker can confirm that every report selects the same organisation group. Only local staff can confirm that it is the intended group.

**Once it matches, others can import that export.** It came from SystmOne, so units on the same network should take it, and nobody else has to type the reports in. It holds no patients, but it does carry details of the organisation and staff it came from. Ask your organisation before you share one, and try it first at one of the places that will use it.

| Exit | Interpretation |
|---|---|
| 0 | The requested definitions match. No import or patient results are certified. |
| 1 | Invalid input, mismatched or incomplete definitions. Stop and inspect. |
| 2 | Invalid command. |
| 3 | Unverified local group, unexplained setting or flag. Inspect before use. |

**Click out of each number or date box** before you press **Ok**. SystmOne doesn't take what was typed until you do, and it says nothing: in our tests an age of 65 was typed and the saved report said 0.

## Check before you use it

Do these every time, however the reports got there. Three things have to be true, and each needs its own check:

| Question | What answers it |
|---|---|
| Does SystmOne accept the file? | The import. It shows nothing about the next two |
| Do the reports in SystmOne ask what the plan says? | Report Information, and `--check` on a re-export |
| Are these the right patients? | The counts, real records and a clinician |

1. **Read SystmOne's own account.** Right-click the last report, choose **Report Information**, then **Expand All Joins** and **Toggle All Information**. Compare it line by line with the read-back. If a line differs, stop.
2. **Look at the parts before the total.** Run it, then look at each joined report's count. A register should be close to the one SystmOne's own QOF report gives. If it isn't, find out why before you go on. At a hub or PCN unit, check that every report, the joined ones and the exclusions too, has the intended organisation group.
3. **Try real people.** Open three patients you know: one who should be in, one who shouldn't, one on the edge. Report Information can run the report for the patient whose record is open, and shows which conditions they meet. Test patients are never counted, so they can't be used for this.
4. **Compare with something you trust**: last month's list, a national report, or a colleague's search.
5. **Have a clinician agree the question** before anyone is contacted, treated or left out because of it.

Counts come from the copy of the data made overnight, so something recorded today isn't in them.

| You see | Look at |
|---|---|
| Every count is 0 | Where it was run. A hub or PCN unit may have no active patients of its own: make the plan again with `"unit": "hub"`, which adds **Registration > Organisation Group** to every report. That gives steps and no `.rpt`, because the group's number is different at each unit |
| An exclusion takes nobody off | Run that part by itself. If it finds nobody, its cluster is wrong or, at a hub, it has no organisation group |
| One part is 0 and the others aren't | That part's cluster, date or number box. Open it and check that each box holds what you typed |
| "There was an error running report ... criteria being too vast" | A join that takes the earliest or latest of a report that already picks one entry. Use "any" in the joined report |

Running a lot of reports at once holds up everybody else's at your organisation until yours finish. Run the last one: it runs the ones it joins to.
