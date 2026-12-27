# Query reviewed records

The script reads all accepted versions and their linked sources, including
superseded versions, before filtering current Observations. Run it only
with permission for that scope. Inspect selected files manually for narrower
access or a historical question.

With the [optional dependencies](portable-files.md#optional-setup), run the
query from the directory containing SKILL.md. Set `PRIVATE` to the person's
private folder and `PERSON` to the confirmed UUID in `profile.fhir.json`.

```sh
python3 scripts/query.py "$PRIVATE/records" --person "$PERSON" \
  --test 'proteína c reativa' --expand --from 2026-02 --to 2026-03
```

Keep the output private because it can include full Observations, sibling
components, evidence and source metadata.

A successful command prints one [JSON result](../schemas/portable/query-result.schema.json).
`searched` lists the current versions considered. Drafts stay outside the
scan, and a correction replaces its predecessor in current results. On
failed identity, review or source checks the script exits 2. It runs offline
and leaves the health folder unchanged.

## Filters

- `--test` searches code text and coding displays, ignoring accents and case.
  Inline components match their own codes. A match returns the whole Observation.
- `--expand` adds offline English and Brazilian Portuguese terms and aliases
  after coding filters and direct text matching. For a target with an explicit
  LOINC code, expansion requires a candidate LOINC code that passes those
  filters. For a target without a LOINC code, expansion can match its own
  labels. This fallback uses the target's own label or unit to distinguish
  percentage from absolute count for a `%` or `#` search. A bare term such as
  `Linfócitos` can retrieve both. Treat `vocabulary-retrieval-only` matches as
  candidates for human review and keep the original labels, codings and
  quantities. The result reports the catalog pin, expanded terms and codes,
  matched alias IDs and whether expansion was truncated.
- `--code` and `--system` match literal values. If both are supplied they
  must match the same coding. `--method` and `--specimen` match source text
  or displays, ignoring accents and case.
- `--from` and `--to` take inclusive YYYY, YYYY-MM or YYYY-MM-DD bounds.
  Partial dates cover their full calendar interval. Timestamp filters use
  the date as written. `dateRelation` marks dates as contained, overlapping
  or unknown. Absent dates and FHIR Timing remain visible as unknown.

## Read the result

Use `record` and `reference` to find the Observation in
`records/<record>/bundle.fhir.json`. A query without a test, code or system
filter reports one `/code` match per returned Observation. Those filters
check the Observation's code first, then its inline components in array
order. A component match points to `/component/<index>/code` using its
zero-based index. Panel members and DiagnosticReport results are searchable
with their own context. `parents` reports incoming links from the same Bundle.

Read the original FHIR fields for value, scale, comparator, unit, status,
absence reason, reference range and context. All source statuses remain
visible, including cancelled and entered-in-error. Use the field pointers
in `evidence[].target.pointers` to find the precise source quote and locator.
Resolve `sourceDocument` through `sources[record]`. Attachment URLs are
relative to the accepted record directory. Read `evidence.md` there for
human-readable citations and any fields without machine evidence.

Coverage reports uncoded Observation and component codes, including those
without a result, as `Observation/<id>#<code pointer>`. Overlap compares nodes
with a value or data absence reason. It identifies them by the Bundle fullUrl
followed by `#` for a root or `#/component/<index>` for an inline component.
