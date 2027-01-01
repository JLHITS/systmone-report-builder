# Changes

## 1.6

- **Every QOF v51 register is now ready-made.** Added 13: cardiovascular disease, cholesterol (two), cervical screening, non-diabetic hyperglycaemia, obesity (two), smoking (two) and the four vaccination groups. The 21 already here are unchanged.
- Checked on 1 January 2027: v51 (2026/27) is still the newest version NHS England lists. All 347 clusters in it are here, with the same reference sets as the release of 8 December 2026. Three descriptions were brought into line.
- A new test holds the national rule for every register, written again from the rule documents, and compares the two on made-up patients.
- Some registers come with a line about what to check. The handover repeats it.
- The new registers haven't been run in SystmOne. Check the obesity ones first: they use SystmOne's combined ethnicity clusters, whose contents NHS England doesn't publish.
- What the other reports ask, how files are written and the import settings are the same as in 1.5.

## 1.5

- Added optional search and review of published OpenCodelists CTV3 lists. An agreed version or subset can resolve a named gap in a new plan. Every code is matched exactly and the source, date and CSV digest travel with the plan.
- A changed download or an invalid selection leaves the input untouched. The existing offline compiler, register definitions and import settings are unchanged.
- These lists are incomplete and can be out of date. Review them locally. No new live import was tested.

## 1.4

**A made file has been imported, in one environment.** On 31 December 2026 an externally made `.rpt` was imported in an NHS SystmOne environment, after two values in it were corrected. This version writes both values itself.

This doesn't show that every SystmOne will take one. SystmOne over the internet, other units and other versions haven't been tried with the correction, and nobody has yet imported a file straight from this version. An import that works says nothing about whether the patients found are right. Send `steps.txt` with every file.

### Changed

- Every report starts with the marker seen in native exports (`0xBE148515`) in place of -1. TPP hasn't confirmed what it means.
- The source address can be set for your own environment: `--source-address`, the `SYSTMONE_SOURCE_ADDRESS` variable, or `systmone.local.json`, which git ignores. A single file and a handover use the same setting. No real address is in this repository.
- The advice on addresses has changed. Earlier versions said never to put a real source address into a made file. Now you can set one, only for a SystmOne you are authorised to import into and with the agreement of whoever runs it. TPP hasn't endorsed this.
- With no address the file is made offline, as before, and the output now says `OFFLINE`. `--offline` asks for that on purpose.
- A wrong address stops the run, and an example address gives a warning. The script never makes an offline file without saying so.
- `manifest.json` says which version made the file, that it isn't a native export, whether it is configured or offline, and that clinical review hasn't been done. It never holds the address.
- The guide has steps for setting the address, testing an import and reading the two refusal messages.

### Not changed

- What the reports ask. The conditions, joins and IDs are the same as in 1.3.2, and so are the manual steps.
- The code that writes the file, `scripts/rptfile.py`.
- Hub plans, and plans with a gap, still give steps and no `.rpt`.

### If you have files from 1.3.2 or earlier

Make them again from the plan. The old files hold -1 where the marker goes.
