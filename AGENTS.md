# For agents

This folder is a skill. Read [`SKILL.md`](SKILL.md) first and follow its steps. It tells you which of the pages in `references/` to open, and when.

If you are changing the skill itself:

- Run `python -m unittest discover tests` before and after.
- Don't let the builder write a setting until its meaning has been matched to the words in SystmOne's Report Information window. Add a line to the `Meaning` tests when you do.
- Never commit a real exported `.rpt`, anything naming an organisation, a person or a patient, or text copied from SystmOne's help.
- Keep the wording plain. The people who read the output are busy clinicians and practice staff.
