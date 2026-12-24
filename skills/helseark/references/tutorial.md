# Save your first health record

Ask your agent to use the installed **Helseark** skill. If you are working from
a checkout, point it to [SKILL.md](../SKILL.md).

```text
Use Helseark to organize my lab report as a draft with source citations.
```

1. Select one lab report or personal note and a private folder, such as
   `~/Documents/my-health`. Before sharing, remember that a cloud agent receives
   the content you give it. For practice, use the [invented example](../examples/README.md)
   and a separate practice folder.
2. Confirm the person and the proposed profile. The agent saves it as
   `profile.fhir.json` or reuses your existing confirmed profile. Separately
   confirm that the document belongs to that person. For a note with no person
   identifiers, tell the agent who wrote it and whom it describes.
3. Ask the agent to retain the source unchanged in `sources/` and prepare a new
   folder under `drafts/`. Expect `bundle.fhir.json`, `evidence.md` and
   `review.md`. The [optional tools](portable-files.md) can add an import
   manifest and check the selected draft. If a PDF is unreadable, supply a
   separate readable export or labeled transcription.
4. Compare the draft with the source. Verify the person, values, units, dates
   and citations, and resolve gaps you can verify. Once you explicitly approve
   the exact files, the agent copies them unchanged into a new folder under
   `records/` and saves your decision separately.

Use the same profile for the next source. See the [task guide](how-to.md) for
questions about reviewed records and corrections.
