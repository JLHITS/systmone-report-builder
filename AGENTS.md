# For agents

This folder is a skill that makes SystmOne report files (`.rpt`) from a plain request. Read [`SKILL.md`](SKILL.md) first and follow its steps. It tells you which of the pages in `references/` to open, and when. The file comes from `scripts/s1build.py`: never write one yourself.

If you are changing the skill itself:

- Run `python -m unittest discover tests` before and after.
- Don't let the builder write a setting until its meaning has been matched to the words in SystmOne's Report Information window. Add a line to the `Meaning` tests when you do.
- Never commit a real exported `.rpt`, a real source address, anything naming an organisation, a person or a patient, or text copied from SystmOne's help. In tests and examples use the addresses kept for documentation, such as `192.0.2.10`. An operator's own address goes in `systmone.local.json`, which git ignores.
- Leave `scripts/rptfile.py` alone unless a real file doesn't survive being read and written back. The import problem was in the values, not in how they were written.
- Say an import worked only when somebody did it, and say where and when. Put it in `references/how-tested.md`.
- For a release, change `VERSION` in `scripts/s1build.py` and add the version to the top of `CHANGELOG.md`. A test compares the two.
- After a change, make the ZIP again and attach it to a new release, because people's assistants use that: `git archive --format=zip --prefix=systmone-report-builder/ -o systmone-report-builder.zip HEAD SKILL.md AGENTS.md README.md LICENSE examples references scripts`. The folder inside must have the skill's name.
- Verify the candidate archive with `python tests/check_release.py systmone-report-builder.zip` and repeat on a clean download. The ZIP should contain only the files from the listed paths. Include a new unseen request in agent checks, exercise a practice and a hub, and record any untested agents honestly.
- Keep the wording plain. The people who read the output are busy clinicians and practice staff.
