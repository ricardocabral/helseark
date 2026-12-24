# Extract, query and correct records

Ask your agent to use [Helseark](../SKILL.md). Select one confirmed person
profile and authorize the specific files for the task. Keep the workspace
private and outside the installed skill and checkout. For a first import,
follow the [tutorial](tutorial.md).

| Task | Provide | Expect |
| --- | --- | --- |
| [Extract](../prompts/extract.md) | Confirmed profile, selected source and identity cues, fresh draft location | A FHIR Bundle, source citations and review notes for the selected source |
| [Query](../prompts/query.md) | Question, authorized files and versions, source citations, date range if relevant | A cited answer with search scope, disagreements and gaps |
| [Correct](../prompts/correct.md) | Exact prior version and field, reason, supporting source or attributed user statement | A fresh replacement draft of the complete import, with before and after values and affected references |

For narrow queries, have the agent open only your selected files. The
[scripted query](portable-query.md) checks all versions and their linked sources.
When extracting a PDF, supply a separately retained readable export or labeled
transcription for pages the agent cannot read.

## Review a draft

1. Open the actual files and compare each fact against its source. Check the
   person, values, comparator, unit, date, status and uncertainty. Inspect the
   raw number for retained scale, such as `0.050`. Ask the agent to record gaps
   instead of filling them with guesses.
2. Review any [terminology proposals](terminology.md) with their source context,
   alternatives, release pins and check output. If you want a mapping reused,
   approve the exact conditions for future proposals.
3. Explicitly approve the final file set. After approval, copy the unchanged
   files to a fresh `records/NAME/`. In a separate note, record the reviewer,
   date, person ID, exact files and version, decision and remaining concerns.
   For scripted history and queries, use the
   [acceptance format](portable-files.md#review-corrections-and-overlap).
4. If a file changes, review the revised draft before approval. For corrections,
   record which version the new draft supersedes. Keep the prior accepted
   files, source and decision.
