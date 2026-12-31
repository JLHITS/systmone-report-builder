# Getting the reports into SystmOne, and checking them

## First: SystmOne may refuse the file

**In our test, SystmOne refused a file made by this skill.** It said reports can't be imported from a different SystmOne environment.

Every file SystmOne exports carries a mark of where it was made. SystmOne compares it with its own on the way in. A file made from nothing has no such mark, and this skill doesn't put one there: the check belongs to TPP, and getting round it isn't a decision for a script or an agent. If you want to import made files, ask TPP, through whoever runs SystmOne for your organisation.

Don't copy the mark from somebody's export to get past the message.

So today there are two uses for what the skill makes:

| You want | Use |
|---|---|
| The reports in SystmOne now | The build-by-hand steps, below |
| To check, share or keep the logic | The plan and the read-back |

## Build them by hand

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

**If a program fills in the window for you**, it must click into each number or date box, type, and click out again. SystmOne doesn't take what was typed until the box loses the focus, and it says nothing: in our tests a script typed an age of 65 and the saved report said 0. Always run the check above.

## If you have a file SystmOne accepts

1. **Clinical Reporting**, then **Import**, then choose the `.rpt` file. The name must end in `.rpt`.
2. If it asks about categories, keep the ones in the file, so that the set stays together.
3. Nothing runs until you run it.

You need the right to change clinical reports. If the button is missing or grey, ask your SystmOne administrator.

## Check before you use it

Do these every time, whoever built it.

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
