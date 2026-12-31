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

**SystmOne won't import these files yet.** We tried four, at two units: one that uses SystmOne over the internet and one on the NHS network. All were refused: SystmOne says the reports come from a different environment. What a file asks makes no difference: one holding a single simple report was refused too, while files exported by SystmOne went in. So each file comes with steps for building the same reports by hand. Whether made files can be let in is a question for TPP, and we don't copy a real server address into a file to get past the check. See [importing and checking](references/import-and-check.md).

This is an independent tool. TPP and NHS England have not endorsed it. SystmOne is a trademark of TPP. Before clinical use, review [safety and limits](references/safety.md).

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

A native export can identify organisations and staff. Keep exports private. Titles and category names come from your plan, so keep them free of identifiable details.

## Helping

Issues and pull requests are welcome, above all: a report that gave the wrong people, a setting the read-back calls `NOT READ`, or a rule that has changed. Say what SystmOne's Report Information window shows. Never include patient details, real exports or text copied from SystmOne's help.

Run `python -m unittest discover tests` in the repository. For a trusted release created from this checkout, run `python tests/check_release.py systmone-report-builder.zip` to compare every packaged file and test every example from a fresh directory.

To check membership changes between [NHS Primary Care Domain releases](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/primary-care-business-rules/quality-and-outcome-framework-qof-business-rules/primary-care-domain-reference-set-portal./), download the content tables, keep IDs as text and run `python scripts/audit_refsets.py previous.txt current.txt`. This compares code sets and reports additions and removals by cluster. Check missing and drug lists separately. Keep local exports and clinical material out of the repository.

## Licence and sources

The code and text are under the [MIT licence](LICENSE).

Cluster names, descriptions and register rules contain information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/). They come from the [QOF business rules v51](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/primary-care-business-rules/business-rules/quality-and-outcomes-framework-qof-business-rules-v51-2026).
