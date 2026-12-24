# Query reviewed portable records

Run the query from the Helseark checkout with Python 3.12 and the same local
dependencies as the [portable record checks](portable-files.md). Give the script
the selected person's `records/` directory and the UUID from the confirmed
`profile.fhir.json`. Run this only with permission to read all versions and
their linked sources. For narrower access, inspect only the selected files
manually. Keep the output private. It can include full Observations, sibling
components, source documents' metadata and quoted passages.

```sh
python3 skills/helseark/scripts/query.py /path/to/person/records \
  --person 11111111-1111-4111-8111-111111111111 \
  --test 'proteína c reativa' --expand --from 2026-02 --to 2026-03
```

The UUID in the command belongs to the invented example. Its draft stays
unreviewed, so querying `examples/records` returns zero results.

The script checks every accepted version and its retained sources before
filtering current Observations. Each acceptance file must bind the complete
set of reviewed files. A correction replaces its predecessor in the results.
Drafts are outside the scan. If identity, the reviewed bytes or
another required check fails, the script exits 2. A successful query prints
one [JSON result](../schemas/portable/query-result.schema.json) to stdout.
`searched` lists current versions considered for the filters. The query runs
offline and leaves the archive unchanged.

## Filters

- `--test` matches a substring of a FHIR code's original text or a coding's
  display, ignoring accents and case. For inline components, the match applies
  to the component's own code. Each matching Observation appears once.
- Add `--expand` to search the bundled English and Brazilian Portuguese
  vocabulary and discovery aliases. Expansion compares existing LOINC codes
  to the candidates. Without a LOINC code it compares labels against the
  candidates' names and aliases, including aliases in the original record.
  For uncoded blood counts, expanding `%` or `#` requires a corresponding
  percentage or absolute count marker in the label or unit of the Observation
  or component itself. Expansion skips missing or conflicting markers. For example,
  `Linfócitos %` can find `Lymphocytes` with unit `%`. A search for `Linfócitos`
  can also return absolute counts and results with no unit. Check the original
  units before comparing results.
  Expanded matches are marked `vocabulary-retrieval-only`. Direct text matches
  do not need a LOINC code. Coding filters still apply. The result gives the
  catalog pin, candidate codes, expanded terms and alias IDs matching the
  search input. If more than 100 candidates matched the vocabulary search,
  `truncated` is true. Treat matches as candidates for inspection.
- `--code` and `--system` compare literal values. When both are supplied they
  must match the same coding. These filters also restrict which coding displays
  and LOINC codes can match `--test`. `--method` matches the Observation method's
  text or display. `--specimen` matches the referenced Specimen type's text
  or display, or the original specimen reference's display. Both text filters
  ignore accents and case.
- `--from` and `--to` take inclusive calendar bounds in `YYYY`, `YYYY-MM` or
  `YYYY-MM-DD` form. A year or month covers the full interval. A timestamp
  uses the written calendar date and retains its original offset. If a change
  of offset reverses the written dates of a valid period, the search window
  covers both calendar dates and any days between them. An open
  period can overlap the window. Dates wholly outside the window are omitted.
  `dateRelation` distinguishes a date or period entirely inside the window
  (`contained`), partly inside (`overlap`) or unplaced (`unknown`). An
  absent effective date or a FHIR Timing stays visible with unknown relation,
  including under date filters.

## Read the result

Use `record` and `reference` to locate the Observation in
`records/<record>/bundle.fhir.json`. `matches` points to each matching code
within the original Observation, including `/component/<index>/code`.
An Observation reached by a panel's `hasMember` or a DiagnosticReport's
`result` is searchable with its own method, specimen and effective date.
`parents` preserves those incoming links within the same Bundle. The original
Observation also retains its own outgoing links.

The original Observation contains exact decimals, comparison bounds, units,
ranges, result status, absence reasons, notes and other clinical context. The
script retains all source statuses, including cancelled and entered-in-error.
The resolved Specimen, where present, is included with the result.

For a field citation, follow `evidence[].target.pointers` within the Observation,
then use the quote, locator and source digest of a `kind: source` entry.
Its `sourceDocument` refers to a DocumentReference in `sources[record]`.
Generated fields and user entries have separate attribution. Attachment
URLs are relative to the accepted record folder. `sources[record]` inventories
source documents for the import. Use the evidence pointer to attribute a
particular field to a source. Read `records/<record>/evidence.md` for
human-readable citations, especially when there is no machine binding.
