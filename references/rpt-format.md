# The .rpt file, byte by byte

You only need this page to work on the scripts. To make a report, write a plan.

An `.rpt` file holds report definitions: titles, conditions and joins. It holds no patients and no counts.

The layout was worked out from files that SystmOne itself exported, by an agent that was given nothing else. It was then held against the rest of what we could export. `how-tested.md` says how many files that was. TPP has not published the layout or confirmed this one, and can change it at any time. `rptfile.py` keeps every byte it reads, including the parts nobody understands, and stops if a file doesn't fit.

**How sure:** *Certain* fits every row seen and nothing else would. *Strong* also agrees with what SystmOne shows on screen. *Likely* fits, but isn't confirmed. *Unknown* is kept as it is.

## Contents

1. The wrapper
2. The contents
3. Joins
4. Types of condition
5. Dates inside a condition
6. A made-up file
7. What isn't explained

## 1. The wrapper

A Java serialisation stream that holds only blocks of plain data, with no Java objects. *Certain.*

| Bytes | Meaning |
|---|---|
| `AC ED 00 05` | Start of every file |
| `77`, a 1-byte length, then that many bytes | A block of 1 to 255 bytes |
| `7A`, a 4-byte length, then that many bytes | A block of 256 to 1,024 bytes |

Join the contents of the blocks end to end and read section 2 from the result. A block ends at the end of every report. The file heading shares a block with the first report. A report longer than 1,024 bytes is cut every 1,024 bytes.

## 2. The contents

Numbers are signed, highest byte first. A **long** is 8 bytes and an **int** is 4. `-1` in a long means "no value". A **text** is a 2-byte length and then that many bytes of Java's "modified UTF-8". A **date** is a long: milliseconds since 1 January 1970. A **flag** is one byte, 0 or 1.

**File heading**

| Field | Kind | Meaning |
|---|---|---|
| source address | text | Looks like the IPv4 address of the server that made the export. SystmOne refuses a file whose address it doesn't accept, but its exact rule is unknown. The operator sets it. Without that the builder writes `127.0.0.1` and calls the file offline. See `import-and-check.md`. |
| number of reports | int | *Certain* |

**Each report**

| # | Field | Kind | Meaning |
|---|---|---|---|
| 1 | unknown a | long | An observed compatibility marker: 3189015829, or `00 00 00 00 BE 14 85 15`. The same in every export we have looked at, from several organisations and source addresses, so it doesn't identify one. With -1 here and an accepted source address, SystmOne called the file invalid, corrupt or from a previous version. With this number it imported. What it means is *unknown*, and TPP hasn't confirmed it. The script writes it as `REPORT_FORMAT_MARKER` |
| 2 | report id | long | What joins point at. *Certain* |
| 3 | title | text | *Certain* |
| 4 | category | text | `Category` or `Category;Sub-category`. *Certain* |
| 5 | unknown b | long | -1 in a shared report. A number in a personal one, so *likely* its owner. Remove it before sharing a file |
| 6 | organisation group | long | The group a report is published to, or -1. *Strong* |
| 7 | end date | date | Always 31 December 9999. *Likely* "valid until" |
| 8 | unknown c | long | Always -1 |
| 9 | version id | long | This saved version. Repeated in every row of the report. *Likely* |
| 10 | saved at | date | *Likely* |
| 11 | saved by | long | A staff or role number. *Likely.* Remove it before sharing a file |
| 12 | unknown flag | flag | Set on about one report in six. *Unknown* |
| 13 | conditions | int, then rows | See below |
| 14 | joins | int, then rows | Section 3 |

**Each condition:** row id, report id, version id, type, comparison (5 longs), parameters (text, parts separated by `~`), saved at (date). Conditions are in rising order of type, and no report has two of the same type.

**Comparisons**

| Code | Meaning | Code | Meaning |
|---|---|---|---|
| 0 | is, on | 7 | more than, after |
| 2 | is any of | 8 | at most, on or before |
| 4 | between | 9 | at least, on or after |
| 6 | less than, before | 10 | any value |

## 3. Joins

Each is 89 bytes.

| # | Field | Kind | Meaning |
|---|---|---|---|
| 1-3 | row id, report id, version id | longs | As for a condition |
| 4 | joined report id | long | Always another report in the same file, in real exports. *Certain* |
| 5 | kind | long | Below |
| 6 | saved at | date | |
| 7 | flag | flag | *Likely* "work out the percentage from this report" |
| 8 | date comparison | long | -1 when dates aren't compared |
| 9 | offset 1 | long | |
| 10 | offset 2 | long | The far end of "between". Otherwise 6, which looks like an unused default of 6 months |
| 11 | at least | long | How many reports must match, for kind 7 only |
| 12, 13 | units of the offsets | ints | 0 months, 1 weeks, 2 days, 4 years. 3 is *likely* hours, the only choice left |

| Kind | SystmOne shows | Kind | SystmOne shows |
|---|---|---|---|
| 0 | IN | 4 | LATEST IN |
| 1 | NOT IN | 7 | IN at least so many |
| 2 | OR | 10, 15 | LINK RESULTS ON CONSULTATION AND IN |
| 3 | EARLIEST IN | 17 | OR, the same words as 2. It keeps the dates, so an EARLIEST IN or LATEST IN can follow; SystmOne refuses those after a 2. Seen only in reports TPP made. We found no way to make one in the Create Report window |

Only kinds 0 and 1 are found together in one report.

**The date comparison points different ways.** It depends on how many joins the report has and how many of them compare dates.

*One join.* It reads from the joined report's side:

> the joined report's date *(comparison)* this report's date + offset

The words on screen start from this report, so they come out the other way round:

| Comparison | Offsets | SystmOne shows |
|---|---|---|
| 0 | 0, 6 | on date of Report 1 |
| 6 | 0, 6 | after date of Report 1 |
| 7 | 0, 6 | before date of Report 1 |
| 8 | 0, 6 | on or after date of Report 1 |
| 9 | 0, 6 | on or before date of Report 1 |
| 9 | -186 days, 6 | on or before 186 days after it |
| 8 | 93 days, 6 | on or after 93 days before it |
| 4 | -186 days, 93 days | from 93 days before it to 186 days after it |

*Two joins, both with a date comparison.* It reads from this report's side:

> this report's date *(comparison)* the joined report's date + offset

So here 9 with 7 days is "on or after date of Report 1 +7 Days", and 8 with 93 days is "on or before date of Report 2 +93 Days". *Certain for these two; "between" hasn't been seen here.*

*Two joins, one with a date comparison.* The two joined reports are compared with each other, and this report's own date isn't used:

> the date of the report joined with a comparison *(comparison)* the date of the other one

So 7 is "Date of Report 1 after date of Report 2".

With three or more joins there is never a date comparison, and all are of one kind.

## 4. Types of condition

Values are made up. *W* means the builder can write it.

| Type | Asks | Parameters | |
|---|---|---|---|
| 101, 102, 103 | A current repeat template: any, listed drugs, an action group | `Current~true~...` | |
| 108, 109 | A repeat last issued, first issued | a date | |
| 202, 206 | Medication in an action group; its start date | `All~false~id~`; a date | |
| 303 | A vaccination with certain contents | `7~NewContentParameters~id~false` | |
| 1002, 1003, 1004 | A reading by number: any, most recent, without a more recent. 1 is height, 2 weight, 3 BMI | `false~3~30.0` | W for those three |
| 1005, 1006, 1007 | A reading in a cluster: any, most recent, without a more recent | `false~CLUSTER~value` | W |
| 1102 to 1105 | Codes: any, most recent, earliest, without a more recent | `false~exact~with children~left out~left out with children~~false for CTV3, true for SNOMED CT~50~the same` with `;` between codes | W |
| 1106 to 1109 | A code in a cluster: any, most recent, earliest, without a more recent. `true` counts only new episodes | `false~CLUSTER` | W |
| 1301 | Has a blood pressure reading | empty, setting 0 | |
| 1302 | Blood pressure | `true for the most recent only~systolic~diastolic`, then sometimes `~true~` and types of reading with `¬` between them | W for paired thresholds without types |
| 1401 | Date of the event | a date | W |
| 1404 | More than so many matches | `4` | W |
| 1408, 1409 | Who did it; where | ids | |
| 1416 | The event against the latest registration date: a comparison, 1 for plus or 2 for minus, days | `8~1~186`, `9~2~93`, `6~-1` | |
| 1501, 1510 | Age now; age at the event | `65~0`, or `18~65~0~0` for between | W |
| 1502 | Sex | `F`, `M`, `I`, `U` with `~` between them | W |
| 1503 | Date of birth | a date | W |
| 1704 | Registration type, as a sum | 1 GMS, 2 private, 4 temporary, 16 applied, 8 another service, 32 no type, 64 walk-in, 512 online user | W |
| 1709 | Status, as a sum | 1 active, 2 deceased, 4 deducted | W |
| 1710 | Registration date | a date | W |
| 1723, 1736 | Organisation group; organisation | ids | |
| 1729, 1740 | Residential institute; communication method | ids | |
| 4401, 4402, 4408, 4409 | Appointment place, date, rota type, status | ids and a date | |
| 9901 | A questionnaire has been answered | id | |

## 5. Dates inside a condition

"Between" is two dates with `~` between them.

**Fixed:** `N;1780272000000`, milliseconds since 1970 for midnight at the start of the day. It is always midnight UTC, even in summer.

**Moving:** `R` and 11 more parts, for example `R;1;-365;1;0;1;0;1;;-1;false;0`.

| Part | Meaning |
|---|---|
| 2 | What it moves by: 1 days, 2 whole months, 3 years, 5 months back from the day |
| 3 | How many. Negative is in the past |
| 4, 5 | For years: the day and month the year changes on. Months count from 0, so `1;3` is 1 April |
| 6, 7 | For whole months and years: the day and month it lands on. 31 means the last day |
| 10 | What it counts from: -1 today, 0 the "baseline date", 1 the "reference date". SystmOne's own QOF reports use the last two, which it works out from the payment year |
| 11, 12 | `true;1` adds a day, `true;-1` takes one off |
| 8, 9 | Always `1` and empty |

This year's 1 April is `R;3;0;1;3;1;3;1;;-1;false;0`. The 31 March that ends the year is `R;3;1;1;3;31;2;1;;-1;false;0`.

## 6. A made-up file

One report, "Over 65s", with one condition (current age over 65) and one NOT IN join. 269 bytes. The join points at a report that isn't in the file, to keep it short.

```
AC ED 00 05                                   start of the file
7A 00 00 01 04                                block of 260 bytes
00 09 "192.0.2.1"                             source address
00 00 00 01                                   1 report

00 00 00 00 BE 14 85 15                       unknown a, the marker
00 00 00 00 00 00 03 E9                       report id 1001
00 08 "Over 65s"                              title
00 09 "Demo;Ages"                             category
FF FF FF FF FF FF FF FF                       unknown b, no value
00 00 00 00 00 00 00 37                       organisation group 55
00 00 E6 77 CC F9 80 00                       end date 31 Dec 9999
FF FF FF FF FF FF FF FF                       unknown c, no value
00 00 00 00 00 00 13 89                       version id 5001
00 00 01 9B 7E 0A DD C0                       saved at 2 Jan 2026 09:30
00 00 00 00 00 00 00 2A                       saved by 42
00                                            unknown flag

00 00 00 01                                   1 condition
00 00 00 00 00 00 23 29                       row id 9001
00 00 00 00 00 00 03 E9                       report id 1001
00 00 00 00 00 00 13 89                       version id 5001
00 00 00 00 00 00 05 DD                       type 1501, current age
00 00 00 00 00 00 00 07                       comparison 7, more than
00 04 "65~0"                                  parameters
00 00 01 9B 7E 0A DD C0                       saved at

00 00 00 01                                   1 join
00 00 00 00 00 00 1F 41                       row id 8001
00 00 00 00 00 00 03 E9                       report id 1001
00 00 00 00 00 00 13 89                       version id 5001
00 00 00 00 00 00 03 EA                       joined report id 1002
00 00 00 00 00 00 00 01                       kind 1, NOT IN
00 00 01 9B 7E 0A DD C0                       saved at
00                                            flag
FF x 32                                       date comparison, offsets, at least: no value
00 00 00 00   00 00 00 00                     units of the offsets
```

## 7. What isn't explained

- Two of the unknown longs, and the flag in a report. For the first, we know which number SystmOne wants and not why, or whether another version would want another.
- How join kind 15 differs from 10.
- Join kinds 5, 6, 8, 9, 11 to 14 and 16, which we haven't seen. Unit 3, seen only beside an offset of 0.
- How drugs, action groups and vaccine contents are numbered.
- The time zone of the saved times.
