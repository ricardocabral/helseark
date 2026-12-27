# Offline terminology search and mapping review

The [supplied vocabulary](../vocabulary/README.md) includes a LOINC 2.83
starter subset, Brazilian Portuguese variants, Janusmed retrieval aliases and
UCUM 2.2 definitions. Its manifest records coverage, provenance and notices.
The helper uses the bundle by default. Run examples from the directory
containing SKILL.md.

```sh
python3 scripts/terminology.py search --text 'LDL-Colesterol'
python3 scripts/terminology.py search --text 'proteína C reativa' --limit 10
```

Search the original label and useful translations, abbreviations and spellings.
Record the terms used and translation uncertainty. Filters such as
`--system`, `--property`, `--time`, `--scale` and `--method` narrow known
context. For blood counts, `%` indicates a fraction and `#` an absolute
count. Alias associations are discovery aids. A search hit merits inspection
before proposing a clinical code. If coverage or source context is missing,
keep the original text and document the gap.

## Use a full LOINC package if needed

At setup, offer the bundled vocabulary, import of an existing official ZIP
or separate account-based acquisition once. Honor the choice in private
notes. Search, checking and extraction stay offline. Keep additional
packages in a private terminology directory outside the health records,
checkout and installed skill.

Use the exact release identifier of the official ZIP. The LOINC 2.83 ZIP
includes the Brazilian Portuguese variants in
`AccessoryFiles/LinguisticVariants/ptBR11LinguisticVariant.csv`.

```sh
python3 scripts/terminology.py install \
  --loinc-zip /path/to/private/downloads/Loinc_2.83.zip \
  --loinc-version 2.83 --ucum-xml vocabulary/ucum.xml \
  --destination /path/to/private/catalogs/loinc-2.83
python3 scripts/terminology.py search \
  --package /path/to/private/catalogs/loinc-2.83 --text 'mau colesterol'
```

Use a new destination with an existing parent. Installation retains pinned
artifact bytes and a manifest. With `--package`, the selected package supplies
the LOINC definitions, translations and UCUM data. Search and check report
the same selected releases, artifact digests, manifest digest and compatibility
diagnostics in `catalog`. Search candidates also identify the selected LOINC
artifact and the member names for their translations.

Bundled aliases carry forward only when the code, active status and six axes
match the selected release. Each resulting `alias_matches` entry retains the
bundled catalog pins and records the selected LOINC version. Keep the pins and
inspect diagnostics for suppressed alias candidates. A new release requires
reassessing any human-approved mapping rule. Full packages are parsed in memory.
If the package format or size is unsupported, report the limitation and retain
uncoded text.

For optional acquisition, use your own LOINC account and accept its terms.
The [download helper](../scripts/loinc_download.py) prompts for credentials
without echo in a user-controlled local terminal. Keep credentials out of chat,
command arguments and recorded terminals.

```sh
python3 scripts/loinc_download.py \
  --version 2.83 --destination /path/to/private/downloads/loinc-2.83
```

The helper checks the release and archive integrity against the official
HTTPS download response and retains `loinc.zip` and `receipt.json`.
It requires exclusive directory rename support on macOS or Linux and an
unused destination. If acquisition fails or the platform lacks support,
download the official ZIP in your browser and import it locally. Review
the [LOINC terms](../vocabulary/LICENSES/LOINC.txt) and
[UCUM terms](../vocabulary/LICENSES/UCUM.txt) before redistribution.

## Propose coding with source evidence

Cite the source for each relevant LOINC axis, including component, property,
time, system, scale and method. If any axis is unsupported, contradictory or
ambiguous, keep source text and list unresolved candidates. An empty method
in the catalog needs an explanation. For a candidate unit, cite the exact
source unit and preserve its spelling, numeric scale and comparator.

The [proposal schema](../schemas/portable/mapping-proposal.schema.json)
holds `loinc`, optional `ucum`, `context` and `evidence`. Fill in the six
axis values and cite each one. A UCUM proposal also needs an original
`valueQuantity.unit`, exactly matching `context.unit`, and an
`evidence.unit` citation. Include source filename, locator and quote,
target fields, alternatives, rationale and actual release and artifact pins.

Check a proposal against the relevant FHIR resource. This example selects
one Observation in the [invented LDL Bundle](../examples/terminology/README.md).

```sh
python3 scripts/terminology.py check \
  --bundle examples/terminology/drafts/bilingual-ldl/bundle.fhir.json \
  --target Observation/55555555-5555-4555-8555-555555555555 \
  --proposal examples/terminology/drafts/bilingual-ldl/mapping-proposal-1.json
```

For a standalone resource, replace `--bundle` and `--target` with
`--observation PATH`. For a component, add its zero-based `--component`
index. Components use the parent Observation's method and specimen. Use
`--package` for a proposal based on the full catalog.

The checker returns supported FHIR additions, issues and catalog pins without
editing the record. It checks literal method and specimen labels against
proposal context and requires explicit, consistent subjects for referenced
specimens. Missing or conflicting references and labels can leave the
proposal unresolved. Catalog membership and supported UCUM syntax still need
human verification against the source, including when FHIR omits method or
specimen fields. Keep the checker output with the draft.

For a supported proposal, retain original source coding and `code.text`.
Add a LOINC `code.coding` with system `http://loinc.org`, release version,
code and catalog display. For a proposed UCUM unit, use
`valueQuantity.system` `http://unitsofmeasure.org` and `valueQuantity.code`.
Preserve the original quantity, unit and comparator.

## Review and reuse

Review the exact draft files, proposal and evidence together. To enrich an
accepted record, make a [correction draft](../prompts/correct.md). Preserve
its predecessor and original decision.

A reviewer can approve reuse for the same laboratory, local test, specimen,
method and unit and the same pinned release. Record the reviewer, date,
rule version, conditions and evidence in the proposal's optional `rule`.
Cite the new source for each matching condition and obtain fresh approval of
its final draft. Reassess changed conditions or releases. A shared code or
label leaves comparability open when querying or charting measurements.
