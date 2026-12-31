# SystmOne report builder

An agent skill that turns a plain request into a set of joined SystmOne clinical reports.

> "All patients on the QOF COPD register who currently smoke and are over 65"

becomes six joined reports, with a plain-English account of exactly what each one asks, the steps to build them in SystmOne, and the same reports as an `.rpt` file.

**SystmOne won't import the file the script writes.** It takes files that SystmOne itself exported, and this skill doesn't fake that. So build the reports once from the steps, let SystmOne export them, and that file does import: we did this with the six reports above, and the imported copy matched the plan line for line. It may not import everywhere, even so. See [importing and checking](references/import-and-check.md).

**Not made, approved or supported by TPP or NHS England.** SystmOne is a trademark of TPP. Check every report before you use it: see [safety and limits](references/safety.md).

## Why not just ask a chatbot?

Because a report that is slightly wrong looks the same as one that is right. Here the model only writes a **plan**, in words you can read. Fixed code checks the plan, refuses anything it isn't sure of, writes the file, and reads it back in English. Codes and cluster names are looked up, never remembered.

## Use it with an agent

Copy this folder into your agent's skills folder. In Claude Code that is `~/.claude/skills/systmone-report-builder`. Then ask for the report you want. Other agents can start from [`AGENTS.md`](AGENTS.md).

## Use it by hand

Python 3.9 or later. Nothing to install.

```
python scripts/s1build.py --by-hand examples/copd-smokers-65-and-over.json
python scripts/s1build.py examples/copd-smokers-65-and-over.json "COPD smokers.rpt"
python scripts/s1build.py --read "COPD smokers.rpt"
python scripts/s1build.py --registers
python scripts/s1build.py --check examples/copd-smokers-65-and-over.json "exported from SystmOne.rpt"
```

`--read` works on any `.rpt` file, including ones you have been sent. `--check` compares reports you built by hand with the plan, and shows any line that differs.

## What's here

| | |
|---|---|
| [`SKILL.md`](SKILL.md) | What the agent follows |
| [`references/plan-format.md`](references/plan-format.md) | How to write a plan |
| [`references/registers.md`](references/registers.md) | Ready-made national registers (QOF v51, 2026/27) |
| [`references/how-reports-behave.md`](references/how-reports-behave.md) | How SystmOne reports count people, and the traps |
| [`references/joins.md`](references/joins.md) | Joining reports |
| [`references/national-rules.md`](references/national-rules.md) | Turning the QOF rule documents into reports |
| [`references/report-builder-options.md`](references/report-builder-options.md) | Everything SystmOne's report builder can ask |
| [`references/import-and-check.md`](references/import-and-check.md) | Getting the reports into SystmOne, and checking them |
| [`references/rpt-format.md`](references/rpt-format.md) | The `.rpt` file, byte by byte |
| [`references/how-tested.md`](references/how-tested.md) | What was tested, how, and what wasn't |

## Before you share a file

An `.rpt` **exported from SystmOne** identifies the organisation and staff it came from. Don't attach one to an issue. Files made by this skill don't carry any of that.

## Helping

Issues and pull requests are welcome, above all: a report that gave the wrong people, a setting the read-back calls `NOT READ`, or a rule that has changed. Say what SystmOne's Report Information window shows. Never include patient details, real exports or text copied from SystmOne's help.

Run the tests with `python -m unittest discover tests`.

## Licence and sources

The code and text are under the [MIT licence](LICENSE).

Cluster names, descriptions and register rules contain information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/). They come from the [QOF business rules v51](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/quality-and-outcomes-framework-qof/business-rules/quality-and-outcomes-framework-qof-business-rules-v51-2026).
