# Joining reports

Joins are how SystmOne answers anything with more than one clinical part. They are also where most mistakes are made.

## Contents

1. The kinds of join
2. Comparing dates
3. Earliest and latest
4. Patterns worth copying
5. Mistakes to look for

## 1. The kinds of join

| In a plan | SystmOne shows | Who is left |
|---|---|---|
| `"in all": [a, b]` | IN Report 1 AND IN Report 2 | People in every one |
| `"in any": [a, b]` | IN Report 1 OR IN Report 2 | People in one or more |
| `"not in": [c]` | NOT IN | People who aren't in it |
| `"in at least": [a, b, c], "number": 2` | In at least 2 | People in any two or more |
| `"earliest in": a` | EARLIEST IN | People in it, keeping only the first event's date |
| `"latest in": a` | LATEST IN | People in it, keeping only the last event's date |

A report's own conditions **and** all its joins must be true.

SystmOne has a page for one join, a page for two, and a page for more than two. That limits what one report can hold:

| Joins | What can go together |
|---|---|
| One | Any kind, with or without a date comparison |
| Two | Both `in all`; one `in all` and one `not in`; both `not in`; both `in any`; two date comparisons; or `compare` |
| Three or more | All the same kind, no date comparison |

So "on the register, a smoker, over 65, not housebound and not palliative" takes one report for the people who are in, one for the people to leave out (`in any`), and a last one that takes the first and not the second. The builder refuses the rest.

`not in` a report means "not found by it". If report C is "current smokers", `not in C` keeps ex-smokers, people who never smoked **and people with nothing recorded**. If you want known non-smokers, ask for them directly.

Watch the page for two joins: it starts on "either", not "both".

## 2. Comparing dates

A report about something with a date can be compared with a joined report about something else with a date.

| In a plan | Meaning |
|---|---|
| `{"after": "x"}` | This event is on a later day than x's |
| `{"before": "x"}` | On an earlier day |
| `{"on or after": "x"}`, `{"on or before": "x"}` | The same day counts too |
| `{"same day as": "x"}` | The same day |
| `{"on or after": "x", "days": 93}` | From 93 days before x, onwards |
| `{"on or before": "x", "days": 186}` | Up to 186 days after x |

For a window either side of a date, use `{"around": "x", "days before": 93, "days after": 186}`: from 93 days before x to 186 days after it, both ends counted.

To set two **other** reports' dates against each other, use `{"compare": {"first": "a", "is": "after", "second": "b"}}`. The people left are in both, with a's date after b's.

**A trap in reports you read.** If a report has two joins and only one date comparison, SystmOne compares the two joined reports with each other. It doesn't look at the report's own date, even when the report has a clinical item of its own. The builder refuses `dated` beside any other join for this reason. Put the date comparison in its own report and join to that.

SystmOne's own page for one join offers the same choices, as "X *(on, before, after...)* Y + *(number)* *(years, months, weeks, days, hours)*", where X is this report's date and Y is the joined one's. It also has "not between". The builder writes days only.

The comparison is with **every** event the joined report finds. If x finds five diagnoses, "after x" is true when the event is after any one of them. Nearly always you want one particular event, so make x a "latest" or "earliest" report first.

## 3. Earliest and latest

There are two ways to say "latest", and they aren't the same:

- **In the condition** (`"which": "latest"`): the latest matching code in one list or cluster.
- **In a join** (`latest in`): the latest event of whatever the joined report found. Use this when the thing found comes from more than one report, or when the joined report has conditions of its own to meet first.

Use one or the other. **The report you take the earliest or latest of must find *any* entry**, not the most recent one. When we did both, SystmOne gave up with "criteria being too vast", twice, and none of the 196 joins of this kind in real reports does it. The script refuses.

**A report that takes an earliest or latest from another can hold almost nothing else**: an event date, a registration status and a registration type. SystmOne won't save it with an age, a sex or an organisation group. Put those in a report of their own and join to this one.

**Only some reports have a date to give**: one with a code or reading of its own, or one that takes an earliest or latest itself. A report that only joins others has none. SystmOne refuses it with "You cannot compare event dates if the report you are joining to does not include an event date to compare with". The script refuses it first.

**The earliest or latest of either.** SystmOne's own QOF reports have a special "or" that keeps the dates, and take EARLIEST IN from that. We found no way to make one in the Create Report window: "either" and "any" were both refused. Ask it another way, where A and B are the two kinds of code:

| You want | Build |
|---|---|
| The first of either was since a date | A or B since the date, `not in` A or B before the date |
| The latest of either was since a date | A or B since the date |
| X after the earliest of either | X after the earliest A, or X after the earliest B |
| X after the latest of either | X after the latest A, and X after the latest B. Someone with only one of them needs a report of their own |

Look for a single cluster that holds both kinds first. Then one report does it.

## 4. Patterns worth copying

**Still has the condition.** One report, no join:
most recent code in the diagnosis cluster + no more recent code in the resolved cluster.

**Current status from a family of codes** (smoking, frailty). Two reports:
1. most recent code in the whole family (`SMOK`);
2. most recent code for the answer you want (`LSMOK`, smoker), on the same day as report 1.

This reads "the latest thing recorded about smoking says smoker". If two different answers were recorded on that same day, the person counts. It is how SystmOne's own reports do it.

A shorter way is one report: most recent `LSMOK`, with no more recent `SMOK`. In our test it found nobody extra and missed fewer than 1 in 1,000 of the smokers the two reports found. Those are probably people with two answers on one day, where this way goes by the later one.

**Not done since a date.** One report for the thing done in the period, then a last report: in the register, not in "done". This also finds people it was never done for.

**The last result was high, and it is now overdue.** Three reports, then the group:
1. most recent reading in the cluster, over the limit, at any date;
2. any reading in the cluster since the date;
3. in 1, and not in 2.

Join 3 to the register or group. `examples/diabetes-last-hba1c-high-and-overdue.json` is one. Someone who has never had the test isn't found, because they have no last result: offer them as a second list. One report can ask for "most recent reading, over the limit, before the date" instead. For codes we know that finds the latest of all and then looks at its date, but we haven't tested it on readings.

**New diagnosis in the last year.** *Earliest* code in the cluster + date in the last year. "Any code in the last year" would find every review and repeat entry as well.

To leave out those since resolved, join that report to the register (or to a "still has the condition" report). Don't add "no more recent resolved code" to the *earliest* code: someone diagnosed, resolved and diagnosed again would be dropped. Say in the assumptions that a condition that came back after an old diagnosis isn't counted as new, and that an old diagnosis first coded this year, for example when a new patient's notes are summarised, looks new.

**Two or more long-term conditions.** One report for each, then `in at least` with number 2.

**Leaving people out** (declined, unsuitable, on the palliative care register). One report for each reason, so that people can see how many each one removes. Join the reasons with `in any` in a report called something like "Leave out", then make the last report the group and `not in` that. When leaving somebody out by mistake would matter, add one more report, the group and "Leave out" joined with `in all`, so that a person can look down the list of who was taken off.

## 5. Mistakes to look for

- `in any` where you meant `in all`. The number is far too big.
- "Latest smoker code" without checking that nothing about smoking came later.
- A date condition put on the final report. Dates belong in the report with the clinical item.
- Comparing with a report that finds many events, when you meant one.
- Joining to a report with a different registration type from the rest.
- Using a report that belongs to somebody else. If they change it, your answer changes. Files from this skill carry their own copies.
