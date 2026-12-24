# Current scope

The [Helseark skill](skills/helseark/) contains the complete core. Install it
independently or use it from a checkout. Preserve exact
precision, explicit person identity, source evidence and mandatory human review.
Schema validity does not establish clinical truth. No medical advice is provided.

| Area | Status |
| --- | --- |
| Agent skill, instructions, three task references, schemas and invented example | Core |
| Local LOINC/translation search and UCUM helper, bundled PT-BR/English vocabulary and Janusmed aliases, optional full catalog acquisition, evidence-backed mapping proposals with human review | Core extension; optional for text-only records |
| [Portable scripts](skills/helseark/references/portable-files.md) for single-source intake, PDF inspection, validation, coverage, overlap, reviewed history and [queries](skills/helseark/references/portable-query.md) | Core helpers for ordinary files with manual human decisions |
| Transactional vault, revisions, atomic publication and CLI under `experimental/`, plus legacy agent-kit | Preserved, optional experimental work; separate setup and limitations |
| Confinement infrastructure and sandbox launchers | Deferred |
| Bespoke evaluation platform and provider evaluations | Deferred |
| 32-trial qualification gate | Deferred; not a prerequisite for using the instructions and schemas |
| Official Java validator integration/qualification | Deferred |
| Migration implementation or expansion | Deferred |
| Adapter and OCR expansion | Deferred |
| Reports and transactional engine expansion | Deferred |

Default CI checks a standalone skill copy, the invented examples, portable
scripts and terminology. The experimental CLI suite
is available only through the manual “Experimental CLI (manual)” workflow;
schema and example checks do not qualify the optional runtime or its distributions.

Terminology support is a small standalone helper used by the portable skill.
Catalog acquisition is explicit and separate from offline search/checking; agents
may propose new conditional mappings for review. Native FHIR remains the clinical
record. Missing context requires abstention; accepted records stay immutable.
This extension does not authorize an experimental runtime expansion, a terminology
server, clinical qualification, unit conversion or automatic acceptance.

Existing files, branches and historical evidence remain intact. Prior application
roadmaps are historical context, not acceptance criteria for this delivery. Future
work on deferred areas requires explicit scope authorization. This cut makes no
claim of broad final qualification, clinical correctness or release readiness.
