# Extract, query and correct records

Ask your agent to use [the Helseark skill](../skills/helseark/SKILL.md) for these
tasks. No Helseark runtime or skill installation is required when you provide
the file path. The skill loads the relevant task instructions for you.
For your first import, follow [Save your first health record](tutorial.md).

## Prepare the task

1. Read the [agent instructions](../instructions.md). They define identity, evidence,
   precision and history rules for every task.
2. Select one person by stable local ID. Check the source's identity cues.
   Stop if identity is missing or conflicting.
3. Keep sources and accepted files unchanged, outside this repository.
   Use separate files for drafts and review notes.
4. Tell the skill which task you want and supply the inputs below.
   Share only authorized files with an agent. Read [privacy boundaries](explanation/privacy-and-agent-boundaries.md) before sharing.

## Extract a source

1. Ask the Helseark skill to extract your selected source.
2. Supply the person's ID (or confirmed `profile.fhir.json`), identity cues, selected
   PDF or note, and a new draft destination such as `drafts/lab-2026-03/`.
   The skill selects the schema. Retain the source unchanged.
3. Ask the agent to save the returned Bundle, field citations and unresolved
   questions there as drafts. If it cannot write files, save its output yourself.
   See the [complete example](../examples/README.md) for the expected format.
4. Use the [portable checks](portable-files.md) to validate the actual draft and
   list gaps. Compare possible duplicates only against authorized history.
   [Review the draft](#review-a-draft) against the original.

If the PDF is unreadable, stop and supply a separate readable export or labeled
transcription, retaining the original. Personal notes remain user-reported
statements; do not promote them to confirmed diagnoses. Keep unsupported details
in the source and flag them in the review note.

## Retrieve a cited answer

1. Ask the Helseark skill your question about the selected records.
2. Supply the person's ID, question, date range, record files/revisions and source citations.
   Mark draft records as unreviewed.
3. Check the answer against its cited records and sources.
   Check which files it searched and which facts remain unknown or conflicting.

Use [record queries](portable-query.md) only with permission to read the full
selected records directory including superseded versions. For narrower access,
read only the selected files manually and state the limit on coverage.
A query must leave records unchanged. A failed read cannot support an absence claim.

## Propose a correction

1. Ask the Helseark skill to propose a correction.
2. Supply the person's ID, exact prior file/revision, field, reason and supporting evidence.
   Label user statements as user statements.
3. Save a separate replacement draft of the complete import. Preserve unaffected
   resources and IDs. Include citations and a field-level before/after list.
   Identify the prior version and affected references. Do not update related resources automatically.
4. [Review the new draft](#review-a-draft). Preserve the prior source, accepted record, evidence and review.

## Add terminology to a draft

Use [local terminology search](terminology.md) when a pinned catalog is available.
The agent searches translations and useful language variants automatically and
may propose a new mapping with source citations. A familiar label or a single hit
is insufficient: missing specimen, property, timing, scale or relevant method
requires abstention. Keep the source label, unit, exact value and comparator.
Review proposed coding and its evidence with the final draft. Reuse only the
conditions explicitly approved for a prior mapping. To enrich an accepted record,
prepare a separate correction draft; retain the original and its review.

## Review a draft

Compare each fact and citation with its source. Check person assignment, value,
comparator, unit, status, date precision and uncertainty. Inspect raw JSON numbers:
`0.050` must retain its scale. Omit unsupported facts and record the gap.

For proposed mappings, check the source context against the selected LOINC axes,
UCUM assignment, alternatives, package versions and helper result. Distinguish
source-provided coding from agent proposals. Catalog membership does not prove
clinical equivalence. Approve any intended reuse conditions explicitly.

In a separate note, record reviewer, date, person ID, exact files/revision and
mapping evidence, decision and unresolved concerns. Keep the reviewed bytes. Accept only after
explicit human approval. Any changed draft needs fresh review.

For corrections, retain the previous accepted version and record which version
supersedes it. For scripted queries, use the [review procedure](portable-files.md#review-corrections-and-overlap).
Check the file inventory before approval and retain the actual decision in
`acceptance.json` beside the reviewed copy. Handwritten decisions remain manual.
