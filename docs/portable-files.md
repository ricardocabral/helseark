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
Record why the notation is known. Keep ambiguous numbers unresolved.
Preserve local clock text without an offset in the evidence. Use only supported
date precision after review. Never invent a zone or substitute a print date
for a measurement date.

The optional [import manifest](../schemas/portable/import.schema.json) identifies
the retained primary source and records every PDF page in order. Mark each
as structured, partial, omitted, unreadable or nonclinical, with reasons for
everything outside structured coverage. Pending means work is still open.
Page quality and coverage are separate. PDF evidence can reference a retained
`pages.json` extraction by digest, page and rotation. An optional normalized
box locates the quoted text on the displayed page. Neither a box nor a text
match proves visual attribution. Without that artifact, review PDF quotes
manually. CSV cell and original JSON pointer evidence use the retained source.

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
A parser error stops PDF intake. No result is inferred from missing text.

Import needs the confirmed profile. It copies identical source bytes once
under their digest and extension and creates a **draft scaffold** containing
the Patient and DocumentReference. The agent supplies the extraction, citations,
coverage and review notes. Do not approve the empty scaffold. New drafts never
overwrite existing files. A failed write may leave a retained source or an
incomplete draft. Inspect those files and use a fresh name to retry. Run
`validate.py` only after completing the draft. Keep the originals and review any
overlap even when filenames or hashes differ.
