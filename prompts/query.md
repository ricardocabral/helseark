# Query records

Follow the [shared instructions](../instructions.md). Confirm the person,
question, authorized records, versions and source citations, and relevant date
range. Use [query.py](../docs/portable-query.md) only with permission to read
all versions and linked sources, including superseded imports. It returns
current Observations. For narrower access or historical requests, read only
the selected files. Identify historical and unreviewed versions explicitly.

Search original text, individual components and panel members. Use multilingual
expansion (`--test` with `--expand`) for discovery. Report which terms,
codes, files and versions were searched, including any truncation. For
narrative or questionnaire questions, read the authorized native resources
directly. Observation search alone does not cover them.

For every fact, cite the file/version, resource ID, FHIR field, original source
and page/row/pointer. Preserve comparators, units, specimen, method, status,
reference conditions and date precision. Distinguish contained, overlapping and
unknown dates. Flag invalidated results, potential repeats, historical
comparisons, contradictory records and gaps. Never infer equivalence or trends
from shared codes or labels. Give no diagnosis or medical advice.

State what was unavailable. Missing records and failed reads cannot establish
absence of a condition. Return only a readable answer and open questions.
Do not create or edit files.
