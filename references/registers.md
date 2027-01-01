# Ready-made registers

These definitions model QOF v51 (2026/27) at the run date. On 1 January 2027 v51 was still the newest version NHS England listed. Verify local equivalence before use. Put the name in the plan's `include` list, then join to it by the same name. To see exactly what one asks, build a plan that includes it and read the read-back.

| Name | Who is in it |
|---|---|
| `AFIB_REG` | Atrial fibrillation or flutter, not resolved |
| `AST_REG` | Asthma, not resolved, with asthma treatment in the last 12 months, aged 5 or over |
| `CAN_REG` | Cancer, latest first or new episode since 1 April 2003 |
| `CD_REG` | Coronary heart disease, stroke or TIA, ever |
| `CHD_REG` | Coronary heart disease, ever |
| `CHOL_REG` | Coronary heart disease, peripheral arterial disease, stroke or TIA, ever, or CKD as in `CKD_REG` |
| `CHOL2_REG` | As `CHOL_REG`, without the CKD part |
| `CKD_REG` | CKD stage 3 to 5, not resolved and not since recorded as stage 1 or 2, aged 18 or over |
| `COPD_REG` | COPD, not resolved |
| `CS_REG` | Sex recorded as female, aged 25 to 64 |
| `DEM_REG` | Dementia, ever |
| `DEP1_REG` | Depression, latest first or new episode since 1 April 2006, not resolved, aged 18 or over |
| `DM_REG` | Diabetes, not resolved, aged 17 or over |
| `EPIL_REG` | Epilepsy, not resolved, with epilepsy treatment in the last 6 months, aged 18 or over |
| `HF1_REG` | Heart failure, not resolved |
| `HF3_REG` | As HF1, with reduced ejection fraction recorded |
| `HYP_REG` | Hypertension, not resolved |
| `LD5_REG` | Learning disability, not taken off the register since |
| `MH1_REG` | Psychosis, schizophrenia or bipolar affective disorder, ever |
| `NDH_REG` | Non-diabetic hyperglycaemia, pre-diabetes or impaired glucose tolerance, ever, aged 18 or over, or gestational diabetes, ever, at any age. Without diabetes, unless it was first recorded after 1 April 2026 and after one of those codes |
| `OBES_REG` | Aged 18 or over, BMI of 30 or more in the last 12 months, or 27.5 or more in the ethnic groups the rules name |
| `OBES2_REG` | Aged 18 or over, BMI of 35 or more in the last 12 months (32.5 or more in those groups), and at least four of: atherosclerotic cardiovascular disease, hypertension, abnormal blood fats or treatment for them, obstructive sleep apnoea, type 2 diabetes |
| `OSTEO1_REG` | Aged 50 to 74, fragility fracture since 1 April 2012, osteoporosis confirmed on a scan |
| `OSTEO2_REG` | Aged 75 or over, fragility fracture since 1 April 2014, osteoporosis |
| `PAD_REG` | Peripheral arterial disease, ever |
| `PALCARE_REG` | Palliative care since 1 April 2008, not since recorded as no longer needed |
| `RA_REG` | Rheumatoid arthritis, ever, aged 16 or over |
| `SMOK1_REG` | Any long-term condition QOF checks smoking status for. It doesn't say who smokes |
| `SMOK2_REG` | Aged 15 or over. It doesn't say who smokes |
| `STIA_REG` | Stroke or TIA, ever |
| `VICC001` | Turn 8 months old between 1 April 2026 and 31 March 2027, by date of birth |
| `VICC002` | Turn 18 months old in that year |
| `VICC003` | Turn 5 in that year |
| `VICC004` | Turn 80 or 81 in that year |
| `CURRENT_SMOKER` | Not a register. The latest thing recorded about smoking says smoker |

All of them count people registered for GMS. If you need another registration type, copy the report from `registers.json` into your own plan and change it there. Don't join a GMS register to a report that counts everyone.

**Do you need the register?** Only if the person says "register" or QOF, or wants a number to match one. "Children with asthma" is a wider group than `AST_REG`, which also needs recent treatment. For that, use one report: most recent `AST` code with no more recent `ASTRES`. Say which you used.

**Should "resolved" people be left out?** The registers do that because the rules do. For a question about treatment or risk, it is a clinical choice: say that they are left out, and ask a clinician whether they should be.

Things to say when you use them. Where `registers.json` has a `check` line, the script also puts it in the handover:

- `COPD_REG` uses separate exclusions for resolutions on or after the latest eligible code. This date logic passed synthetic tests. Verify same-day entries and future-dated codes locally. Someone can be on it from a COPD administrative code in the last two years (`COPDPROC`), with no diagnosis code.
- `OBES_REG` and `OBES2_REG` go by the latest **coded** ethnicity, using SystmOne's combined clusters `ETHJOURLAT` (any ethnicity) and `ETHJOURBAMELAT` (the groups with a lower BMI limit). Their names match the fields in the rules, but NHS England doesn't publish what they hold. Open both and check. The rules also use ethnicity from the demographics page for people with no code. The script can't write that page, so those people are held to the higher limit.
- `NDH_REG` leaves out someone whose diabetes was resolved and has come back. The payment rules can keep a few of them until 31 March.
- `CS_REG` goes by sex and age only, as the rule does. People with no cervix are in it. Anyone who needs screening but isn't recorded as female is missed.
- `CURRENT_SMOKER` counts someone who has "smoker" and "ex-smoker" recorded on the same latest day.

**Who `CURRENT_SMOKER` can miss.** It goes by the latest smoking entry of any kind, as SystmOne's own reports do. Pack-years entries ("Cigarette pack-years", and the calculated number of pack years) are smoking entries but don't say "smoker": they are in `SMOK` and not in `LSMOK` ([NHS Primary Care Domain files, 8 December 2026](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/primary-care-business-rules/quality-and-outcome-framework-qof-business-rules/primary-care-domain-reference-set-portal./)). So someone coded as a smoker, whose pack-years were added on a later day, drops off. Say so when missing a smoker would matter, and offer a second list for a person to look through:

1. most recent `LSMOK`, with no more recent `EXSMOK`;
2. in that, and not in `CURRENT_SMOKER`.

Built from the code lists. We haven't run it.

## Today, or the end of the year?

These registers answer "who is on it **today**?", which is what you want for finding and calling people. QOF is paid on the position at 31 March, so ages and "last 12 months" are counted from then. Someone who turns 17 in February is on this year's diabetes register for payment but won't be in `DM_REG` until their birthday. For figures that have to match a claim, use SystmOne's own QOF reports.

`VICC001` to `VICC004` are the exception. They are groups by date of birth for the whole of 2026/27, so they say the same on any day, and they need new dates each April. They say nothing about vaccines given.

## Not here yet

- **Indicators** (who has had the review, who is left): build these from a register plus the rule document. `national-rules.md` has a worked example.
- **Other years.** Rules change every April. Check the version before you rely on one.
