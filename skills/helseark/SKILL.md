---
name: helseark
description: Organize personal health documents in local files. Use for person profiles, importing a lab PDF or personal note, querying reviewed records, and proposing corrections with source citations.
---

# Helseark

Read the [shared rules](instructions.md) and the prompt for the task. Resolve
each link relative to the file containing it. Run examples from the directory
containing this SKILL.md. Use the [optional tools](references/portable-files.md#optional-setup)
on authorized files when available. If a tool is missing, report the skipped
check and work manually.

## Select one person

Before accessing health data, explain that a cloud agent receives what the user
shares. Confirm the task, one person, the specific authorized files and a private
folder outside the skill directory and any checkout. Ask only for missing inputs.

For a new folder, propose a minimal FHIR Patient with a generated lowercase UUID
as `id`, confirmed details and any supplied local ID in `identifier[].value`.
Show the profile and get confirmation before saving `profile.fhir.json`.
Create `sources/`, `drafts/` and `records/` without overwriting files. For an
existing folder, use the selected confirmed profile and keep its ID.

## Choose the task

Scripts that scan `records/` require permission to read every version and linked
source, including superseded records. For narrower access, inspect only the
authorized files manually.

- [Extract a draft](prompts/extract.md) from one source. Confirm document
  identity separately and keep the original unchanged.
  [Inspect PDFs and start a draft](references/portable-files.md#inspect-a-source-and-start-a-draft)
  with `inspect_pdf.py` and `import.py`. Retain extracted page text only with
  permission. Complete the Bundle and citations, then
  [check the draft](references/portable-files.md#validate-the-draft-and-check-coverage)
  with `validate.py` and `coverage.py`. Use `duplicates.py` to
  [check overlap](references/portable-files.md#review-corrections-and-overlap).
- [Query records](prompts/query.md). Use [query.py](references/portable-query.md)
  for current Observations. Read selected historical versions manually.
- [Correct a record](prompts/correct.md). Draft a complete replacement for the
  selected import. Keep its predecessor and decision intact. Use `history.py`
  to [check versions](references/portable-files.md#review-corrections-and-overlap).

Show the exact draft files, field citations and gaps. Save accepted records
only after explicit human approval of those files. Follow the
[manual review procedure](references/how-to.md#review-a-draft) or the
[scripted record format](references/portable-files.md#review-corrections-and-overlap).

## References

- [First record tutorial](references/tutorial.md) and [task guide](references/how-to.md)
- [FHIR modeling](references/modeling.md) and [local schemas](references/schemas.md)
- [Offline terminology](references/terminology.md)
