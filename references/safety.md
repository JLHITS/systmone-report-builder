# Safety, limits and what to tell people

## The main risk

A report that is slightly wrong looks exactly like one that is right. It runs, gives a plausible number, and leaves out the people it should have found. Published tests of language models that turn eligibility rules into database queries found invented conditions in about a third of cases, and about half of clinical codes suggested from memory were wrong ([Sources](#sources)).

That is why this skill works the way it does:

- The model writes a **plan** in plain words. Fixed code turns it into a file.
- Every setting the code can write was matched to SystmOne's own wording for it. Anything else is refused.
- Clusters are looked up in `clusters.tsv`, never remembered.
- The file is read back in plain English before it is handed over.
- A person who knows the question checks it in SystmOne before anyone acts on it.

## What to do every time

1. Say which question the report answers, in one sentence, including the parts the person didn't mention: who is counted, what "current" means, whether 65-year-olds are in.
2. List the assumptions you made.
3. Give the read-back, or the build-by-hand steps, which say the same things in the same order.
4. Give the checks from `import-and-check.md`.
5. Say what you couldn't check. You can't run the report, so never give a number of patients or say the report is "correct".
6. Don't let an import stand in for a check. A file SystmOne accepts can still ask the wrong question. Acceptance, a match with the plan and the right patients are three separate things: see `import-and-check.md`.

## Don't build it, or stop and ask, when

- the request depends on codes and you have no cluster for them. `SKILL.md` step 2 says where to look. If nothing turns up, leave a `to agree` gap in the plan and ask for the code list. Don't write codes from memory.
- the request requires a current national measure and you cannot verify the rules. Supply only a clearly labelled planning draft until they are checked.
- the result would directly start, stop or change someone's treatment with nobody looking at the record.
- the wording can mean two groups of people and the difference matters clinically.

## What these reports are, and aren't

- They find patients for a person to review. They don't give advice about a patient.
- If the list is for ringing, texting or writing to people, say that each record should be opened first. For children, that includes who has parental responsibility and which number to use. For anyone, it includes safeguarding notes and how they have asked to be contacted. A report shows none of this.
- They aren't accredited. For a payment claim, use SystmOne's own QOF reports.
- In England, an organisation that puts health software or searches into clinical use has its own duties under the clinical safety standards DCB0129 and DCB0160. Check with your clinical safety officer whether they apply.
- This project isn't made, approved or supported by TPP or NHS England.

## Privacy

- An .rpt file holds definitions only: no patients and no counts.
- An **exported** .rpt does identify the organisation it came from, and the staff member who changed each report. Don't post real exports in public, on a forum or in an issue here. In a generated file the staff, owner and organisation numbers are empty. The source address is a placeholder in an offline file and real in a configured one, so don't publish a configured one either. Free text and titles are user-supplied, so keep them anonymous.
- Don't paste lists of patients into a model. Building a report never needs them.

## Sources

- Invented conditions when turning trial eligibility into queries: <https://pmc.ncbi.nlm.nih.gov/articles/PMC12530336>
- Accuracy of clinical codes suggested by language models: <https://pmc.ncbi.nlm.nih.gov/articles/PMC12288648>
- When DCB0129 and DCB0160 apply: <https://digital.nhs.uk/services/clinical-safety/applicability-of-dcb-0129-and-dcb-0160/step-by-step-guidance>
