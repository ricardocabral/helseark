# Portable record checks

Run the scripts under `skills/helseark/scripts/` with Python 3.12 and the
repository's existing `jsonschema` dependency. They operate on a selected private
folder on a local filesystem. Keep it outside the checkout, with one writer and
no symlinks. They never fetch definitions or authorize a human decision.

## Identity and layout

Use a confirmed Patient in `profile.fhir.json`. Assign a lowercase UUID to
`Patient.id` when creating a profile. Keep any supplied non-UUID identifier in
`Patient.identifier[].value`. Never silently replace an existing ID. For a
legacy profile with a non-UUID ID, keep using manual review until the owner
explicitly chooses a new linked profile and reviews new drafts.

Each `drafts/NAME/` and `records/NAME/` contains a self-contained collection
`bundle.fhir.json`, `evidence.md` and `review.md`. Give each resource a unique
UUID and use `urn:uuid:<id>` for its fullUrl and all local references. Include
exactly the confirmed Patient. Link clinical subjects directly, using the
resource's native `subject` or `patient` field. Keep originals in `sources/`
and attach them through `DocumentReference` URLs of the form
`../../sources/filename` with special characters percent-encoded.

Resolve `DiagnosticReport.result` to an Observation and
`DiagnosticReport.media[].link` to a Media resource in the same Bundle.
Each `Observation.hasMember` and `Observation.derivedFrom` link must also
resolve to a supported target. A specimen given only as text can use
`specimen.display`. When a specimen reference is supplied, it must resolve
to a Specimen in the Bundle.

A correction is a complete replacement draft of the previous **import**.
Preserve every unaffected resource, its ID and citations. Identify the prior
version, reason, field changes and affected references in the review note.
Keep accepted bytes unchanged. Never infer approval from a folder name.

## Check a draft

From the repository root, try the following read-only command on the invented example.

```sh
python3 skills/helseark/scripts/validate.py examples/drafts/first-import \
  --person 11111111-1111-4111-8111-111111111111
```

For a private draft, substitute its directory and the confirmed person's UUID.
An error exits 2 and reports a diagnostic code without clinical content.
Exit 0 means the implemented checks passed. Read all warnings. Check the
actual source, identity, page coverage, codes and every extracted fact before
a decision. This tool does not implement all FHIR invariants or authenticate
citations, original signatures, reviewers or clinical interpretation.

The checker applies pinned R4 structural validation and additional checks for
identity, references, dates, conflicting result choices, units, ranges,
retained sources and evidence. A readable citation list alone produces
`MANUAL_CITATIONS_ONLY`. Optional [machine evidence](../schemas/0.1.0/evidence.schema.json)
can bind one exact quote to several fields through `target.pointers`, e.g.
value, comparator and unit. The same quote may support a row of components
when its row and columns are explicit. Do not use a whole multi-number line
as one numeric token. Cite each numeric cell separately and retain its row
context. A missing machine binding requires manual field review.

For a declared transformation, use `decimal-comma-v1` for ungrouped decimal
commas, `decimal-point-v1` for decimal points and `decimal-comma-grouped-v1`
only for explicitly supported dot thousands groups with decimal comma.
Quote the complete CSV cell or JSON value for these rules. A FHIR integer
cannot retain a printed comparator or unit. Use a Quantity for those results.
Record why the notation is known. Keep ambiguous numbers unresolved.
Use `explicit-subject-v1` only when the source quotes the selected UUID itself.
Preserve local clock text without an offset in the evidence. Use only supported
date precision after review. Never invent a zone or substitute a print date
for a measurement date.

The optional [import manifest](../schemas/portable/import.schema.json) identifies
the retained primary source. For supporting files, list each additional
`sourceUrl` and `sourceSha256` pair in `additionalSources`, as in the
[checkup inventory](../examples/checkup/drafts/combined/import.json). Include
all linked local attachments in a DocumentReference, including Media images.
The page list covers only the primary PDF. Use a separate import for each
PDF requiring page tracking. List every page in order and mark each
as structured, partial, omitted, unreadable or nonclinical, with reasons for
everything outside structured coverage. Pending means work is still open.
Page quality and coverage are separate. PDF evidence can reference a retained
`pages.json` extraction by digest, page and rotation. An optional normalized
box locates the quoted text on the displayed page. Neither a box nor a text
match proves visual attribution. If no extraction was retained, cite the
original PDF in `evidence.md` and check it manually. An external extraction
cited without local page text produces `PDF_QUOTE_UNCHECKED`. CSV cell and
original JSON pointer evidence use the retained source.

All portable version 1 sidecars are local operating metadata. FHIR remains the
only editable clinical representation. Existing archive schemas, historical
kit pins and upstream definitions remain independent.

## Inspect and start a draft

Use a local Poppler installation with `pdfinfo`, `pdftotext` and `pdfimages`
on PATH for PDF tasks. Text, Markdown, JSON and CSV intake needs no PDF tools.

```sh
S=skills/helseark/scripts
python3 "$S/inspect_pdf.py" "$PDF"
python3 "$S/import.py" "$PDF" --root "$PRIVATE" --person "$PERSON" --name visit-a
```

Select one source and confirm its identity independently before intake. The
inspector reports physical page numbers, rotation, text length and quality
without emitting text. Image presence includes logos. Vector drawings can look
empty to these tools. Inspect every original visually. A mixed, empty, unknown,
image-only or corrupt page requires attention. For unreadable pages request a
separately retained export or labeled transcription. No OCR runs automatically.
Any diagnostic on Poppler's error stream stops PDF intake, even if the
command exited successfully. No result is inferred from missing text.

With authorization to retain extracted text locally, add `--retain-pages`
to the PDF import command. This creates a private `pages.json` containing
the source digest, extraction provenance, page numbers, rotations and
raw text. It may contain sensitive data and corrupt characters. The importer
records the exact file digest as `extractionSha256` in `import.json`. With
this field present, validation rejects missing or changed page evidence and
checks the source digest and page count even for handwritten citations.
Earlier manifests without this field remain supported.

Review the displayed original before citing any passage. For `pdf-page`
evidence use the printed `extractionSha256`, copy the
artifact's `extraction` object, and set `page` and `pageRotationApplied`
from the corresponding entry. Use coordinate space
`displayed-cropbox-top-left-normalized`. Keep the artifact with the reviewed
files. By default only page metadata is saved.

Import needs the confirmed profile. It copies identical source bytes once
under their digest and extension and creates a **draft scaffold** containing
the Patient and DocumentReference. The agent supplies the extraction, citations,
coverage and review notes. Replace both placeholder notes, including their
headings. The history check rejects pending pages and scaffold notes.
New drafts never overwrite existing files. A failed write may leave a retained
source or an incomplete draft. Inspect those files and use a fresh name to
retry. Run `validate.py` only after completing the draft. Keep the originals
and review any overlap even when filenames or hashes differ.

## Review, corrections and overlap

Commands that scan `records/` check all versions and their linked sources
before selecting current imports. This includes `duplicates.py`, history,
coverage on the records directory and [queries](portable-query.md). For
narrower permissions, check the draft and compare only authorized files
manually.

```sh
python3 "$S/coverage.py" "$PRIVATE/drafts/visit-a" --person "$PERSON"
python3 "$S/duplicates.py" "$PRIVATE/drafts/visit-a" --records "$PRIVATE/records" --person "$PERSON"
python3 "$S/history.py" "$PRIVATE/drafts/visit-a" --person "$PERSON" --inventory
```

Coverage reports outstanding page work, uncoded observations and components,
and pointers needing manual evidence checks. A missing manifest means unknown
coverage. A failed reference or read blocks the report. Passing the records
directory instead of a draft checks all current imports.

The overlap check compares a selected draft against current accepted imports.
It reports identical source digests and possible repeated or conflicting
measurements by label or code, original calendar date or period, and literal
unit. The `sameValueFields` flag compares result fields including decimal scale.
Panels with no result of their own contribute only their components.
`--compare-pdf` also reads the selected PDFs locally to count overlapping
printed Brazilian digital signature identifiers. It does not verify signatures.
Reports may repeat historical results. Compare collection time, sample,
method, context, stage and report version even if values match. Distinguish
reprints from retests and corrections. Keep every original, never automatically
merge, and document the human decision in the review note. A result with no
date or a different unit may be missed. Zero matches is inconclusive.

Inventory shows hashes for **one draft**, including every file a human must
review. Complete all pages and review supporting material before a decision.
Only after explicit approval of these exact files, copy them unchanged to a
fresh `records/NAME/`. Add a separate `acceptance.json` there following the
[acceptance schema](../schemas/portable/acceptance.schema.json). Set version
to 1, personId to the confirmed UUID, record to NAME, decision to approved,
reviewer to the actual reviewer, date to the decision date (YYYY-MM-DD),
`files` to the exact reviewed inventory and concerns to a list of remaining
concerns. The inventory excludes `acceptance.json` itself. Drafts containing
`acceptance.json` fail validation. For a correction, set `supersedes` to
the prior directory name and include the required `reason`. Never infer
approval from hashes. The note records a human assertion and cannot
authenticate it.

```sh
python3 "$S/history.py" "$PRIVATE/records" --person "$PERSON"
```

The history reader checks all versions including superseded ones, rejects
conflicting successors, cycles, missing predecessors and changed reviewed
files. Only current versions participate in ordinary queries. Every retained
source must have a digest in `import.json` or source evidence in
`evidence.json`. The draft warning `UNBOUND_SOURCE` blocks history checks.
Historical folders with handwritten acceptance notes remain readable manually.
Do not upgrade them in place or invent metadata to satisfy this tool.
