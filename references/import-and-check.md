# Importing the file, and checking the reports

## Which files SystmOne takes

| The file | What happened when we imported it |
|---|---|
| Earlier standalone build | Refused at the one unit tested |
| Exported by SystmOne, on the same connection | Imported. Six joined reports came in with new numbers of their own, and matched the original English read-back |
| Exported by SystmOne somewhere else (two files, both shared publicly for others to import) | Refused |

The message each time was that reports can't be imported from a different SystmOne environment.

Native exports contain an origin field. The observations above do not establish which fields the importer checks or whether HSCN versus internet access explains the difference. An address from a real export must never be copied into a generated file. Keep the builder offline. Ask TPP whether there is a supported third-party report format, validator or test environment. [TPP integration routes](https://tpp-uk.com/resources/integration-request/)

### Reproducible acceptance test

Use an authorised test setting and an empty category. First establish that a same-environment native export can be imported. Where authorised, compare an unchanged native file from the other environment, then the exact unmodified generated file. Keep these outcomes separate. Record the file SHA-256, client version, unit type, connection type, outcome and any message locally. Verify the links in the imported copy, re-export and check before any clinical use. Never publish exports, identifiers or patient lists.

## Import it

1. **Clinical Reporting**, then **Import**, then choose the `.rpt` file. The name must end in `.rpt`.
2. If SystmOne says the reports are from a different SystmOne environment, it has refused the file and check whether anything was added before retrying. See "If it is refused" below.
3. Otherwise it says how many reports it read. Press **Ok**.
4. It then asks for a category. **Keep Existing Categories** leaves the set where the file says. If you choose another, it asks whether to move them there.
5. Importing adds new copies. It doesn't replace reports with the same name, so importing twice gives you two of each.
6. Nothing runs until you run it.

You need the right to change clinical reports. If the button is missing or grey, ask your SystmOne administrator.

## If it is refused

The same reports can be typed into SystmOne:

```
python scripts/s1build.py --by-hand plan.json "How to build it in SystmOne.txt"
```

This writes the same reports as steps: which page of SystmOne's report builder, which box, and what to put in it. They are in the order to build them, because a report can only join to one that already exists.

1. In SystmOne, open **Clinical Reporting** and press **New**.
2. Give the report the name and category shown. A category of its own keeps the set together and makes it easy to remove.
3. Fill in each line, then press **Ok**. Do the next report.

### Then check what was built

It is easy to miss a tick. Once the reports are built, select them, press **Export**, and compare the file with the plan:

```
python scripts/s1build.py --check plan.json built.rpt
```

The default check compares the complete set. Both files must have unambiguous titles, unique report IDs, valid row ownership and closed, acyclic joins. The checker resolves links inside each file and compares types, operators, parameters, target titles, offsets, units and thresholds. Reassigned IDs, audit details and changed category names are allowed. Differences in moving-date fields are surfaced even if the two descriptions read alike. A difference can require local investigation without implying a different clinical result.

Use `--check-subset` only when deliberately checking part of a larger export. It permits extra reports but rejects ambiguous titles and broken links. The checker can confirm that every report selects the same organisation group. Only local staff can confirm that it is the intended group. Keep exports private.

| Exit | Interpretation |
|---|---|
| 0 | The requested definitions match. No import or patient results are certified. |
| 1 | Invalid input, mismatched or incomplete definitions. Stop and inspect. |
| 2 | Invalid command. |
| 3 | Unverified local group, unexplained setting or flag. Inspect before use. |

**Click out of each number or date box** before you press **Ok**. SystmOne doesn't take what was typed until you do, and it says nothing: in our tests an age of 65 was typed and the saved report said 0.

## Check before you use it

Do these every time, however the reports got there.

1. **Read SystmOne's own account.** Right-click the last report, choose **Report Information**, then **Expand All Joins** and **Toggle All Information**. Compare it line by line with the read-back. If a line differs, stop.
2. **Look at the parts before the total.** Run it, then look at each joined report's count. A register should be close to the one SystmOne's own QOF report gives.
3. **Try real people.** Open three patients you know: one who should be in, one who shouldn't, one on the edge. Report Information can run the report for the patient whose record is open, and shows which conditions they meet. Test patients are never counted, so they can't be used for this.
4. **Compare with something you trust**: last month's list, a national report, or a colleague's search.
5. **Have a clinician agree the question** before anyone is contacted, treated or left out because of it.

Counts come from the copy of the data made overnight, so something recorded today isn't in them.

| You see | Look at |
|---|---|
| Every count is 0 | Where it was run. A hub or PCN unit may have no active patients of its own: make the plan again with `"unit": "hub"`, which adds **Registration > Organisation Group** to every report |
| An exclusion takes nobody off | Run that part by itself. If it finds nobody, its cluster is wrong or, at a hub, it has no organisation group |
| One part is 0 and the others aren't | That part's cluster, date or number box. Open it and check that each box holds what you typed |
| "There was an error running report ... criteria being too vast" | A join that takes the earliest or latest of a report that already picks one entry. Use "any" in the joined report |

Running a lot of reports at once holds up everybody else's at your organisation until yours finish. Run the last one: it runs the ones it joins to.
