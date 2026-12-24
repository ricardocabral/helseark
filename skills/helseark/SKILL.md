---
name: helseark
description: Use when organizing personal health documents with Helseark, creating a person profile, importing a lab PDF or personal note, querying saved records, or proposing a correction.
---

# Helseark

Read the [shared rules](../../instructions.md) for every task, then the relevant
task reference below. Resolve links relative to this file. Use the pinned
[FHIR R4 schema](../../definitions/fhir-r4-json-schema/fhir.schema.json).
Keep the repository with the skill. Report missing files or tools. Never
silently install them or substitute the experimental vault or old agent-kit.

## Select one person

Before reading health data, explain that a cloud agent receives what the user
shares. Ask only for missing inputs and honor prior confirmations. Identify
the task, one person, selected files and a private folder outside the repository.

For a first import, propose a minimal Patient with a lowercase UUID as id.
Label generated IDs, preserve any supplied local identifier in identifier.value,
and use only confirmed details. Show the profile and obtain confirmation before
saving profile.fhir.json. Create sources/, drafts/ and records/ without
overwriting anything. For an existing folder, require the selected confirmed
profile. Stop on missing or conflicting identity. Never rewrite an existing ID.

## Work with plain files

The [portable tools](../../docs/portable-files.md) are optional. Run them
locally on authorized inputs when available. Report the actual paths, coverage,
checks and limitations. Use the manual workflow when tools are unavailable.
Keep a manual record separate if it lacks the data required for a scripted check.
Commands that scan `records/` read every version and its linked sources,
including superseded imports. Use them only with permission for that full scope.
For narrower access, inspect only the authorized files manually.

- **Import** — Follow [extract](../../prompts/extract.md). Confirm document
  identity separately. Use [inspect_pdf.py](scripts/inspect_pdf.py) for PDF
  triage and [import.py](scripts/import.py) to retain one source and start a
  draft. Use `--retain-pages` only with permission to save extracted text.
  Complete extraction and review notes before running
  [validate.py](scripts/validate.py) and [coverage.py](scripts/coverage.py).
  Only compare authorized records with [duplicates.py](scripts/duplicates.py).
- **Query** — Follow [query](../../prompts/query.md). Use
  [query.py](scripts/query.py) for current Observations. Read selected
  versions directly for historical requests. A query writes nothing.
- **Correction** — Follow [correct](../../prompts/correct.md). Review the
  exact predecessor, then prepare a complete replacement import separately.
  Use [history.py](scripts/history.py) for authorized history checks. Leave
  the original and related imports intact.

## Human review

Show field citations, values, uncertainties, missing pages and proposals.
Wait for explicit approval of the exact files. Only then copy the reviewed
files unchanged to a fresh records/NAME/ and add the actual human decision
separately. Follow [acceptance and versioning](../../docs/portable-files.md#review-corrections-and-overlap)
for machine-readable records. For manual records retain reviewer, date, person
ID, approved files/version, concerns and any superseded version in a separate
note. Never manufacture approval. Check that retained sources still resolve.
