# For agents

This folder is a skill that makes SystmOne report files (`.rpt`) from a plain request. Read [`SKILL.md`](SKILL.md) first and follow its steps. It tells you which of the pages in `references/` to open, and when. The file comes from `scripts/s1build.py`: never write one yourself.

If you are changing the skill itself:

- Run `python -m unittest discover tests` before and after.
- Don't let the builder write a setting until its meaning has been matched to the words in SystmOne's Report Information window. Add a line to the `Meaning` tests when you do.
- Never commit a real exported `.rpt`, anything naming an organisation, a person or a patient, or text copied from SystmOne's help.
- After a change, make the ZIP again and attach it to a new release, because people's assistants use that: `git archive --format=zip --prefix=systmone-report-builder/ -o systmone-report-builder.zip HEAD SKILL.md AGENTS.md README.md LICENSE examples references scripts`. The folder inside must have the skill's name.
- Keep the wording plain. The people who read the output are busy clinicians and practice staff.
