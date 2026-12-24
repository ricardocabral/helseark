---
name: helseark
description: Organize personal health documents in local files. Use for person profiles, importing a lab PDF or personal note, querying reviewed records, and proposing corrections with source citations.
---

# Helseark

Read the [shared rules](instructions.md) and the prompt for the task. Resolve
each link relative to the file containing it. Run command examples from the
directory containing this SKILL.md. The skill supplies its scripts, schemas,
vocabulary and invented examples. If an optional tool is missing, report the
gap and use the manual workflow.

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

- [Extract a draft](prompts/extract.md) from one source. Confirm document identity
  separately, retain the original and draft the FHIR Bundle with field citations.
- [Query records](prompts/query.md) for a cited answer. Scripts that scan
  `records/` read every version and its linked sources, including superseded
  records. For narrower permission, read only the authorized files manually.
- [Correct a record](prompts/correct.md) by drafting a complete replacement for
  the selected import. Preserve the predecessor and its review decision.

Show the exact draft files, field citations and gaps. Publish only after the
human explicitly approves those files. Follow the [manual review procedure](references/how-to.md#review-a-draft)
or the [scripted record format](references/portable-files.md#review-corrections-and-overlap).

## References

- [First record tutorial](references/tutorial.md) and [task guide](references/how-to.md)
- [FHIR modeling](references/modeling.md) and [local schemas](references/schemas.md)
- [Offline terminology](references/terminology.md)
- [Optional file tools](references/portable-files.md) and [query reference](references/portable-query.md)
