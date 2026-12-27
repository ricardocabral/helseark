# Optional tools for local record files

Run these commands from the directory containing SKILL.md. Use a private local
workspace outside the installed skill and any checkout, with one writer and
no symlinks. The tools use bundled definitions and work offline.

## Optional setup

Manual review and the [task prompts](how-to.md) work without Python. For the
file tools, use Python 3.12 and install `jsonschema` in a virtual environment
outside the skill. Dependency installation may access a package registry.

```sh
python3.12 -m venv "$HOME/.venvs/helseark"
. "$HOME/.venvs/helseark/bin/activate"
python3 -m pip install 'jsonschema==4.25.1'
```

PDF intake and inspection use Poppler. Make `pdfinfo`, `pdftotext` and
`pdfimages` available on PATH. Text, Markdown, JSON and CSV intake needs no PDF
tools. If a dependency is missing, report the skipped check and review the
authorized files manually.

## Inspect a source and start a draft

Set `PRIVATE` to the person's private folder, `PERSON` to the confirmed UUID
in its `profile.fhir.json`, and `PDF` to the selected PDF path. Confirm the
document belongs to this person before import.

```sh
python3 scripts/inspect_pdf.py "$PDF"
python3 scripts/import.py "$PDF" --root "$PRIVATE" --person "$PERSON" --name visit-a
```

Inspect each page of the original visually. The inspector reports physical page
numbers, rotation, text length and quality. Logos can register as images and
vector content can look empty. A Poppler error diagnostic stops PDF intake.
For unreadable material, retain a separate readable export or labeled
transcription. The tools leave OCR to a separate workflow.

Import copies the original bytes by digest and creates a new draft with a
Patient, DocumentReference, import manifest and placeholder notes. Replace
both notes and their headings, and fill in the Bundle and page coverage.
After an interrupted import, inspect any retained source or incomplete draft
and retry with a fresh name.

Add `--retain-pages` only with permission to save private PDF text. It creates
`pages.json` with page numbers, rotations, extraction provenance and raw text.
The manifest pins its digest as `extractionSha256`. Keep this artifact with the
reviewed files. For machine evidence, cite the page and rotation, copy the
extraction details and use `displayed-cropbox-top-left-normalized` for optional
boxes. Check the original visually even if a quote matches.

## Validate the draft and check coverage

```sh
python3 scripts/validate.py "$PRIVATE/drafts/visit-a" --person "$PERSON"
python3 scripts/coverage.py "$PRIVATE/drafts/visit-a" --person "$PERSON"
```

The draft and its eventual accepted copy each contain `bundle.fhir.json`,
`evidence.md` and `review.md`. The Bundle includes one confirmed Patient.
Use unique lowercase resource UUIDs, their exact `urn:uuid:<id>` fullUrls in
local references, and percent-encoded attachments such as
`../../sources/filename`. Resolve subjects, result links and supplied specimen
references in the Bundle. Keep an existing non-UUID profile ID and review its
files manually unless the owner explicitly chooses a new linked profile.

Validation checks pinned FHIR structure and supported rules for identity,
references, values, dates, attachments and evidence. Exit 0 means these
checks passed. Exit 2 reports an error. Read warnings such as
`MANUAL_CITATIONS_ONLY` and `PDF_QUOTE_UNCHECKED` as field-review work.
Coverage lists gaps in page processing, coding and evidence. Without a
manifest, page coverage is unknown. A resource ID with no machine citation can
trigger `MANUAL_FIELD_REVIEW`. The `withoutMachineEvidence` list omits resource
IDs and `resourceType`. With handwritten citations alone, validation returns
`MANUAL_CITATIONS_ONLY` and coverage lists the fields that lack machine evidence.

- In [machine evidence](../schemas/0.1.0/evidence.schema.json), use
  `target.pointers` to bind related fields to a quote. Cite each numeric CSV
  cell or JSON value separately with its locator. Use `decimal-comma-v1` or
  `decimal-point-v1` when the source establishes the notation, and
  `decimal-comma-grouped-v1` only for supported dot thousands groups.
  Use `explicit-subject-v1` only when the source quotes the selected UUID.
- In [import.json](../schemas/portable/import.schema.json), list supplementary
  linked originals in `additionalSources` with their URL and digest. Include
  each attachment in a DocumentReference, including images. See the
  [invented inventory](../examples/checkup/drafts/combined/import.json).
  List every physical page of the primary PDF in order, with a reason for
  partial, omitted, unreadable or nonclinical pages. Use a separate import for
  each PDF that needs page tracking. Resolve pending pages before acceptance.

## Review, corrections and overlap

With permission to read the complete history and its linked sources, you can
compare a draft with current accepted imports.

```sh
python3 scripts/duplicates.py "$PRIVATE/drafts/visit-a" \
  --records "$PRIVATE/records" --person "$PERSON"
```

The report identifies identical files and possible repeats or conflicts by
label or code, date or period, and original unit. `--compare-pdf` compares
printed Brazilian digital signature identifiers without authenticating them.
Use the original sources to distinguish repeats, reprints and amendments.
Zero matches leaves open the possibility of overlap. Preserve originals and
record the human decision.

For [human review](how-to.md#review-a-draft), list the exact files in one draft.

```sh
python3 scripts/history.py "$PRIVATE/drafts/visit-a" --person "$PERSON" --inventory
```

An inventory alone cannot establish approval. Resolve `DRAFT_SCAFFOLD`,
`PAGE_PENDING` and `UNBOUND_SOURCE` warnings before scripted acceptance.
After explicit approval, copy the reviewed files unchanged to a fresh
`records/NAME/`. Add an [acceptance.json](../schemas/portable/acceptance.schema.json)
with `version` 1, `personId`, `record` NAME, `decision` approved, the actual
`reviewer`, `date` in YYYY-MM-DD form and `files` from the inventory output.
Always include `concerns` as a list, using `[]` when there are none.
The inventory excludes the decision file itself.
For a correction, add `supersedes` with the predecessor's folder name and
include `reason`. Preserve the accepted predecessor and its decision.

```sh
python3 scripts/history.py "$PRIVATE/records" --person "$PERSON"
```

History checks reviewed files, source digests and predecessor links for all
versions before identifying current ones. It rejects conflicting successors,
cycles and missing predecessors. Each source needs a digest in `import.json`
or source evidence in `evidence.json`. A missing `acceptance.json` in even one
version blocks the scan. Read handwritten decisions manually and never invent
metadata or rewrite accepted files to pass a check. Commands that scan `records/`,
including coverage and [queries](portable-query.md), require permission to
read every version and linked source. With narrower access, inspect only the
selected files manually.
