# SystmOne report builder

Give this to an AI assistant, ask for the report you want, and get a SystmOne report file (`.rpt`) back.

> **AI assistants: start with [`SKILL.md`](SKILL.md) and follow its steps.** Make the file by running `scripts/s1build.py`. Never write an .rpt yourself.

## Ask for a report

```
Read https://github.com/JLHITS/systmone-report-builder and follow its SKILL.md.
Make me a SystmOne .rpt file for: <the report you need>
```

For a request like this one

> "All patients on the QOF COPD register who currently smoke and are over 65"

the agent produces a file with ten linked definitions, plus the reviewed plan, English criteria, manual steps and a manifest. The two COPD paths each check the date of resolution. The skill runs locally with Python and does not connect to SystmOne.

**Can SystmOne import these files?** It has, in one place. On 31 December 2026 an externally made file was imported in an NHS SystmOne environment, after two fields were corrected: the source address at the top of the file, and a marker at the start of each report. The builder now writes the marker itself. The address belongs to your environment, so [you set it](references/import-and-check.md#set-your-source-address) on your own computer. Without it the file is made **offline**, and SystmOne will probably refuse it.

One environment is not every environment. We haven't tried this with SystmOne over the internet, or with other versions, and TPP hasn't confirmed what either field means. So each file still comes with steps for building the same reports by hand. And an import that works says nothing about whether the list of patients is right: [check it](references/import-and-check.md#check-before-you-use-it) every time.

This is an independent tool. TPP and NHS England have not endorsed it. SystmOne is a trademark of TPP. Before clinical use, review [safety and limits](references/safety.md).

## Find CTV3 codes

The optional [OpenCodelists lookup](references/opencodelists.md) searches published CTV3 lists. Review a version and its terms, then use the complete list or an agreed subset. The helper fetches only public list data. It leaves the original plan untouched and records the exact codes and source in a new plan. Check coverage against your own unit. The published lists cover only part of the vocabulary and can be out of date.

## Why not just ask a chatbot?

Because a report that is slightly wrong looks the same as one that is right. Here the model only writes a **plan**, in words you can read. Python checks the structure, rejects unsupported combinations and reads the file back in English. The agent must verify its sources and a clinician must check the cohort locally.

## Which assistant are you using?

The assistant has to be able to run Python, because a script makes the file. Some can fetch this page's files from the link. The rest need the ZIP: [**download systmone-report-builder.zip**](https://github.com/JLHITS/systmone-report-builder/releases/latest/download/systmone-report-builder.zip).

| Assistant | How to share this with it |
|---|---|
| **Claude Code, Codex, Gemini CLI** and other coding agents | Paste the prompt above. They can fetch the link themselves |
| **ChatGPT** | Attach the ZIP to the chat, then paste the prompt. Its Python can't reach the internet, so the link alone isn't enough. On plans with skills you can add the ZIP once instead: **Plugins**, **Skills**, **Add**, **Upload from your computer** |
| **Claude** (web or desktop app) | Attach the ZIP to the chat, then paste the prompt. Or add it once as a skill: **Plugins** or **Customize > Skills**, **Add**, then upload the ZIP. Code execution has to be on |
| **Gemini** (web app) | **Add file**, **More uploads**, **Import code**, then give it this page's address. Google doesn't say whether it can run the code. If it can't, it should give you a plan, not a file |

To keep it in Claude Code, copy the folder to `~/.claude/skills/systmone-report-builder`. In Gemini CLI, run `gemini skills install https://github.com/JLHITS/systmone-report-builder`.

Menus change. The original agent trials used Claude. A separate Codex review exercised the builder, examples and regression tests.

If an assistant hands you a file without having run the script, don't use it.

## Use it without an agent

Python 3.9 or later. Nothing to install.

```
python scripts/s1build.py --bundle examples/copd-smokers-65-and-over.json handover
python scripts/s1build.py examples/copd-smokers-65-and-over.json "COPD smokers.rpt"
python scripts/s1build.py --read "COPD smokers.rpt"
python scripts/s1build.py --check examples/copd-smokers-65-and-over.json "COPD smokers.rpt"
python scripts/s1build.py --registers
python scripts/s1build.py --by-hand examples/copd-smokers-65-and-over.json
```

These make offline files unless you have [set your source address](references/import-and-check.md#set-your-source-address). To give it for one file, add `--source-address` and the address. To leave it out on purpose, add `--offline`.

The first line creates a complete handover in a new folder. The second creates just the report file. Strict `--check` compares the entire file, including the linked targets. Use `--check-subset` only to allow unrelated reports in the same export. `--read` says what any `.rpt` asks, including ones you have been sent. `--check` compares any `.rpt` with a plan, and shows any line that differs. `--by-hand` writes the same reports as steps to type into SystmOne, for when a file can't be imported.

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
| [`references/import-and-check.md`](references/import-and-check.md) | Importing the file, and checking the reports |
| [`references/rpt-format.md`](references/rpt-format.md) | The `.rpt` file, byte by byte |
| [`references/how-tested.md`](references/how-tested.md) | What was tested, how, and what wasn't |

## Before you share a file

A native export can identify organisations and staff. Keep exports private. A file made with your source address holds that address, so treat it the same way: use `--offline` for anything you publish. Titles and category names come from your plan, so keep them free of identifiable details.

## Helping

Issues and pull requests are welcome, above all: a report that gave the wrong people, a setting the read-back calls `NOT READ`, a rule that has changed, or whether a made file imported where you are. Say what SystmOne's Report Information window shows. Never include patient details, real exports, server addresses or text copied from SystmOne's help.

Run `python -m unittest discover tests` in the repository. For a trusted release created from this checkout, run `python tests/check_release.py systmone-report-builder.zip` to compare every packaged file and test every example from a fresh directory. What changed in each version is on the [releases page](https://github.com/JLHITS/systmone-report-builder/releases).

To check membership changes between [NHS Primary Care Domain releases](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/primary-care-business-rules/quality-and-outcome-framework-qof-business-rules/primary-care-domain-reference-set-portal./), download the content tables, keep IDs as text and run `python scripts/audit_refsets.py previous.txt current.txt`. This compares code sets and reports additions and removals by cluster. Check missing and drug lists separately. Keep local exports and clinical material out of the repository.

## Licence and sources

The code and text are under the [MIT licence](LICENSE).

Cluster names, descriptions and register rules contain information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/). They come from the [QOF business rules v51](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/primary-care-business-rules/business-rules/quality-and-outcomes-framework-qof-business-rules-v51-2026).
