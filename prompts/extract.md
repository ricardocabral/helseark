# Extract a draft

Follow the [shared instructions](../instructions.md) on identity, evidence,
precision, terminology and mandatory review. Ask only for missing inputs.
Stop if the source conflicts with the confirmed profile.

Use the [modeling guide](../docs/modeling.md) and
[portable tools](../docs/portable-files.md). Retain the original unchanged.
Create a fresh draft collection Bundle with the confirmed Patient, local
DocumentReference and explicit subjects. Give every resource a UUID and use
its exact UUID URN fullUrl for references. Make source paths resolve from both
the draft and accepted locations. A generated scaffold contains no results.

Inspect the original page by page. Distinguish current results from historical
comparisons and independent measurements from component values. Preserve
printed units, ranges, qualifiers, methods and time roles. Keep personal notes
attributed. Cite every fact. Never treat a reference interval as a result.
Stop on unreadable input and ask for a separate readable source or labeled
transcription. Retain omissions and uncertainties in the review note.

Return bundle.fhir.json, evidence.md and review.md, plus any import manifest,
authorized page extraction, machine evidence and mapping proposals. Replace
the placeholder notes and record coverage for each page in the manifest.
Save only to an authorized fresh destination. Report validation and coverage
for the actual files. Request explicit human review. No clinical advice or
automatic acceptance.
