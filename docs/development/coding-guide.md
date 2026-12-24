# Coding and repository guide

## Layout and ownership

| Path | Purpose |
| --- | --- |
| `skills/helseark/SKILL.md` | User-facing agent workflow for profiles, imports, queries and corrections |
| `skills/helseark/instructions.md`, `prompts/`, `references/` | Shared rules, task prompts and guides shipped in the skill |
| `skills/helseark/examples/` | Invented sources, FHIR Bundles and citations |
| `skills/helseark/schemas/`, `skills/helseark/definitions/` | Portable contracts and pinned files used by the standalone skill |
| `skills/helseark/scripts/` | [Portable tools](../../skills/helseark/references/portable-files.md) for plain files — `inspect_pdf.py`, `import.py`, `validate.py`, `coverage.py`, `duplicates.py`, `history.py` and `query.py` |
| `skills/helseark/scripts/clinical_tokens.py`, `pdf_quality.py` | Shared standard-library checks for clinical quotes and PDF text |
| `skills/helseark/scripts/terminology.py` | Standalone local terminology helper; separate from the experimental runtime |
| `skills/helseark/vocabulary/` | Pinned bilingual starter definitions, authorized retrieval aliases and notices; no clinical records |
| `skills/helseark/scripts/loinc_download.py` | Explicit authenticated acquisition with local credential entry; never used by offline search/check |
| `experimental/src/helseark/` | Optional Python library and CLI for transactional vaults, explicit review and atomic publication |
| `tests/` | Behavioral tests and installed-package qualifications |
| `tests/fixtures/synthetic/` | Invented health data only |
| `schemas/`, `profiles/` | Versioned local contracts and FHIR constraints |
| `definitions/` | Pinned upstream bytes, provenance, lock and notices |
| `agent-kit/` | Distributed archive-agent instructions and prompts |
| `scripts/` | Explicit maintenance, vendoring and qualification tools |
| `docs/reference/`, `docs/explanation/` | Public behavior contracts and rationale |
| `docs/development/`, `docs/maintainers/` | Contributor and release guidance |
| `docs/internal/` | Ignored plans, logs and review evidence; never distribute |

Root [AGENTS.md](../../AGENTS.md) governs repository contributors; `CLAUDE.md`
imports it. For organizing personal records, use the
[Helseark skill](../../skills/helseark/SKILL.md) and its
[shared instructions](../../skills/helseark/instructions.md).
The separate [legacy agent-kit](../../agent-kit/README.md) applies only to
experimental runtime vaults and packets. Its entry point is not required by the skill.

The Skills CLI distributes only `skills/helseark/`. Keep imports and local links
inside that directory. Run the commands in its references from the skill root.
The root license, FHIR R4 schema and notices, and evidence schema remain the
authoritative files at the paths used by the archive distribution. When those
files change, refresh their exact copies inside the skill. The
[distribution tests](../../tests/test_portable_distribution.py) check the
copies and exercise the skill in an isolated directory.

## Python style and boundaries

Use four spaces, UTF-8, descriptive `snake_case` functions/modules, `PascalCase`
types and explicit imports. Follow nearby style without unrelated reformatting.
Use type annotations for new public interfaces and document inputs, outputs,
errors and side effects. Prefer the standard library and small interfaces that
hide an actual policy or invariant; avoid forwarding wrappers and frameworks
without a concrete need. Keep CLI parsing/presentation separate from archive
semantics, validation and adapters. Catch specific exceptions at the boundary
that can handle them; do not silently turn corrupt/unsupported input into success.

There is no configured formatter, linter or type checker yet. These are review
rules, not claims of automated enforcement. Adding one requires a scoped change
and review of its effect on the existing tree.

## Non-negotiable data behavior

- Preserve lexical precision, comparators, original units and partial dates;
  never route canonical numbers
  through binary float or infer missing timezone/clinical meaning.
- FHIR R4 revisions are the clinical authority. Do not add a parallel simplified
  editable clinical store. Derived indexes and reports must remain rebuildable.
- Every task selects one person. Never infer identity or
  silently follow cross-person references. Folder separation is not OS access control.
- Accepted history is immutable. Corrections add versions; preserve original
  bytes and source evidence. Review applies to the exact final files.
  An agent draft or validation result cannot authorize acceptance.
- Treat PDFs, imported JSON, filenames and model output as untrusted data.
  Bound resource usage, reject unsafe paths/symlinks at existing boundaries and
  use fresh outputs. Do not log clinical content or leak it through errors.
- Normal operations resolve pinned definitions locally and never install,
  download or upload data. Explicit maintainer acquisition and user-selected
  external agents are separate operations, with separate authorization.

For the plain-file workflow, the skill and shared instructions define the rules;
readable citations and human review notes need no archive, hashes or runtime.
See [privacy boundaries](../explanation/privacy-and-agent-boundaries.md).

### Additional rules for the experimental runtime

The repository root remains the build and install entry point. The distribution
ships the shared `clinical_tokens` and `pdf_quality` modules along with the CLI.
Use both `experimental/src` and `skills/helseark/scripts` on `PYTHONPATH` for
subprocess tests that intentionally import the source checkout.

Runtime changes must use the existing exact-decimal serializer, preserve retained
hashes and bind reviews to prepared bytes and the archive base. The runtime's
path/symlink checks, resource limits and pinned-definition integrity remain
required at their existing boundaries. See the [optional CLI overview](../optional-cli.md)
for current capabilities and links to its retained contracts. These implementation
rules are not prerequisites for using the plain-file skill.

## Tests, dependencies and versions

Test observable contracts with invented cases. Include wrong-person, stale review,
precision, corruption and offline failure cases where the change touches them.
Use `tmp_path`/temporary directories and subprocesses for real process boundaries.
A source-text assertion is not proof of behavior. Do not weaken tests to hide a
regression. Default CI runs `tests/test_examples.py`
against the actual invented source, FHIR and evidence files. It also runs
`test_portable*.py` and `test_terminology*.py`. Portable PDF tests use local
Poppler tools (`pdfinfo`, `pdftotext`, `pdfimages`) and synthetic PDFs.
Terminology tests use synthetic packages and the shipped vocabulary.
Acquisition tests use synthetic HTTPS responses without an account.
These checks cover offline lookup, corruption and ambiguity. Catalog pins
and evidence support review. They cannot establish clinical equivalence.

Use the commands in [CONTRIBUTING.md](../../CONTRIBUTING.md). They need
the schema dependencies and Poppler for PDF tests. No project installation,
PDF extra or vault is required. Keep new example checks small and specific.
They cannot prove clinical truth or human acceptance.

Run focused tests locally. The preserved experimental application suites run
remotely through “Experimental CLI (manual)” only when explicitly requested.
Schema and example checks do not qualify runtime changes, installed packages or platforms.

Pin dependencies in `pyproject.toml` and `uv.lock` together, retain uv's seven-day
release cutoff, and review licenses/security before adding or updating packages.
The PDF extra has an exact runtime version guard; updating its pin requires
adapter qualification and matching guard/documentation changes. Dependabot PRs
still need this review. Pin Actions to full commit SHAs; never run untrusted PR
code with write tokens or secrets, including through `pull_request_target`.

Archive format, toolkit, contracts, profiles, serializer and agent kit have
separate versions. Document compatibility decisions even before 1.0; do not
silently relabel old archives. Preserve vendored bytes and upstream notices;
use [definitions guidance](../../definitions/README.md) for explicit re-pinning.
