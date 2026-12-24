# Local schema reference

Clinical facts use native **FHIR R4 4.0.1**. See the
[invented Bundle](../examples/drafts/first-import/bundle.fhir.json) and the
[modeling guide](modeling.md) for examples. The Bundle preserves the printed
result as value `0.050`, comparator `<`, unit `mg/L` and date `2026-02`.
Its `code.text` carries the lab label. Keep citations and human decisions
beside the Bundle.

| Schema | What it describes |
| --- | --- |
| [FHIR R4](../definitions/fhir-r4-json-schema/fhir.schema.json) | Bundle and resource structure, with local Draft-06 definitions |
| [Evidence](../schemas/0.1.0/evidence.schema.json) | Optional machine-readable links between source quotes and FHIR fields, plus generated values |
| [Import](../schemas/portable/import.schema.json) | Retained source hashes and page coverage |
| [Mapping proposal](../schemas/portable/mapping-proposal.schema.json) | Candidate coding with source context and evidence |
| [Acceptance](../schemas/portable/acceptance.schema.json) | The actual human decision, reviewed file inventory and optional predecessor |
| [Query result](../schemas/portable/query-result.schema.json) | Current matches, search scope and citation links |

See the [definition provenance and notices](../definitions/README.md).

## Validate a draft

With [optional dependencies](portable-files.md#optional-setup) installed,
run this from the directory containing SKILL.md to check the invented example.

```sh
python3 scripts/validate.py examples/drafts/first-import \
  --person 11111111-1111-4111-8111-111111111111
```

To check your own draft, substitute its actual directory and confirmed UUID.
Read the warnings and compare citations with the sources. Validation checks
structure and supported consistency rules. It cannot judge extraction
accuracy, clinical meaning or whether a human approved the result.
