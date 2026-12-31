# Importing the file, and checking the reports

## Which files SystmOne takes

| The file | What happened when we imported it |
|---|---|
| Written by this skill | Refused, at the one unit where we tried it |
| Exported by SystmOne, on the same connection | Imported. Six joined reports came in with new numbers of their own, and still matched the plan line for line |
| Exported by SystmOne somewhere else (two files, both shared publicly for others to import) | Refused |

The message each time was that reports can't be imported from a different SystmOne environment.

Every export carries the address of the SystmOne server the person was connected to. On our unit, SystmOne took the files with the address it was connected to and refused the rest. So a real export can be refused too, at a unit that connects another way.

**The likely reason is the network.** Some units reach SystmOne over the internet, and most practices over the NHS network (HSCN). Our unit uses the internet. The two files it refused have addresses close to each other and nothing like ours, which fits both having been exported on the NHS network. If that is right, a file exported on one network won't import on the other. We haven't tried an import on the NHS network, and we don't know whether files pass between different addresses there.

A file made by this skill didn't come from a SystmOne server, so the script writes `127.0.0.1`, which means "this computer". Don't copy a real address from somebody's export to get past the message: the check belongs to TPP, and getting round it isn't a decision for a script or an agent. TPP can say whether made files can be allowed in, and how. Ask through whoever runs SystmOne for your organisation.

## Import it

1. **Clinical Reporting**, then **Import**, then choose the `.rpt` file. The name must end in `.rpt`.
2. If SystmOne says the reports are from a different SystmOne environment, it has refused the file and nothing was added. See "If it is refused" below.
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

It goes report by report and shows any line that differs. The export holds no patients, but it does carry details of the organisation and staff. The person can give it to you to check if their organisation is happy with that. It must not go anywhere public.

That export can also be imported by others whose SystmOne connects to the same server. Ask your organisation before you share one, and try it at one of the places that will use it first.

**Click out of each number or date box** before you press **Ok**. SystmOne doesn't take what was typed until you do, and it says nothing: in our tests an age of 65 was typed and the saved report said 0.

## Check before you use it

Do these every time, however the reports got there.

1. **Read SystmOne's own account.** Right-click the last report, choose **Report Information**, then **Expand All Joins**. Compare it line by line with the read-back. If a line differs, stop.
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
