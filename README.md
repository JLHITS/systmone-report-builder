# SystmOne report builder

Give this to an AI assistant, ask for the report you want, and get a SystmOne report file (`.rpt`) back.

> **AI assistants: start with [`SKILL.md`](SKILL.md) and follow its steps.** Make the file by running `scripts/s1build.py`. Never write an .rpt yourself.

## Ask for a report

```
Read https://github.com/JLHITS/systmone-report-builder and follow its SKILL.md.
Make me a SystmOne .rpt file for: <the report you need>
```

For example:

> "All patients on the QOF COPD register who currently smoke and are over 65"

becomes one `.rpt` file with six joined reports in it, and a plain-English account of exactly what each one asks. The skill writes the file itself. It doesn't need SystmOne, and never opens or controls it.

**One thing isn't solved: importing.** The six reports in the file ask exactly what the same six ask when SystmOne exports them. But SystmOne also checks which of its servers a file came from, and at the one unit where we tried it, it refused a file made by this skill. We don't fake that field. Whether made files can be allowed in is a question for TPP. See [importing and checking](references/import-and-check.md).

**Not made, approved or supported by TPP or NHS England.** SystmOne is a trademark of TPP. Check every report before you use it: see [safety and limits](references/safety.md).

## Why not just ask a chatbot?

Because a report that is slightly wrong looks the same as one that is right. Here the model only writes a **plan**, in words you can read. Fixed code checks the plan, refuses anything it isn't sure of, writes the file, and reads it back in English. Codes and cluster names are looked up, never remembered.

## Which assistant are you using?

The assistant has to be able to run Python, because a script makes the file. Some can fetch this page's files from the link. The rest need the ZIP: [**download systmone-report-builder.zip**](https://github.com/JLHITS/systmone-report-builder/releases/latest/download/systmone-report-builder.zip).

| Assistant | How to share this with it |
|---|---|
| **Claude Code, Codex, Gemini CLI** and other coding agents | Paste the prompt above. They can fetch the link themselves |
| **ChatGPT** | Attach the ZIP to the chat, then paste the prompt. Its Python can't reach the internet, so the link alone isn't enough. On plans with skills you can add the ZIP once instead: **Plugins**, **Skills**, **Add**, **Upload from your computer** |
| **Claude** (web or desktop app) | Attach the ZIP to the chat, then paste the prompt. Or add it once as a skill: **Plugins** or **Customize > Skills**, **Add**, then upload the ZIP. Code execution has to be on |
| **Gemini** (web app) | **Add file**, **More uploads**, **Import code**, then give it this page's address. Google doesn't say whether it can run the code. If it can't, it should give you a plan, not a file |

To keep it in Claude Code, copy the folder to `~/.claude/skills/systmone-report-builder`. In Gemini CLI, run `gemini skills install https://github.com/JLHITS/systmone-report-builder`.

These steps come from each company's own help pages, read in December 2026, and menus change. We have only tried the skill with Claude.

If an assistant hands you a file without having run the script, don't use it.

## Use it without an agent

Python 3.9 or later. Nothing to install.

```
python scripts/s1build.py examples/copd-smokers-65-and-over.json "COPD smokers.rpt"
python scripts/s1build.py --read "COPD smokers.rpt"
python scripts/s1build.py --check examples/copd-smokers-65-and-over.json "COPD smokers.rpt"
python scripts/s1build.py --registers
python scripts/s1build.py --by-hand examples/copd-smokers-65-and-over.json
```

The first line makes the file. `--read` says what any `.rpt` asks, including ones you have been sent. `--check` compares any `.rpt` with a plan, and shows any line that differs. `--by-hand` writes the same reports as steps to type into SystmOne, for when a file can't be imported.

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

An `.rpt` **exported from SystmOne** identifies the organisation and staff it came from. Don't attach one to an issue. Files made by this skill don't carry any of that.

## Helping

Issues and pull requests are welcome, above all: a report that gave the wrong people, a setting the read-back calls `NOT READ`, or a rule that has changed. Say what SystmOne's Report Information window shows. Never include patient details, real exports or text copied from SystmOne's help.

Run the tests with `python -m unittest discover tests`. They are in the repository, not in the ZIP.

## Licence and sources

The code and text are under the [MIT licence](LICENSE).

Cluster names, descriptions and register rules contain information from NHS England, licenced under the current version of the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/). They come from the [QOF business rules v51](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/quality-and-outcomes-framework-qof/business-rules/quality-and-outcomes-framework-qof-business-rules-v51-2026).
