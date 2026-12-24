<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/svg/helseark-horizontal-reverse.svg">
  <img src="docs/brand/svg/helseark-horizontal-color.svg" alt="Helseark logo" width="480" height="120">
</picture>

Helseark provides an agent skill and schemas for turning lab PDFs and personal
notes into health records you can keep, query and correct. Ask an agent you
choose to organize the files; review its work before accepting a record.
Your original documents, structured records and citations stay in files you control.

## Install the skill with npx

To make Helseark discoverable in your project, run the
[Skills CLI](https://github.com/vercel-labs/skills#quick-start) from the project
directory with Node.js and `npx` available.

```sh
npx skills add ricardocabral/helseark --skill helseark
```

Select your agent if prompted. To install for your user across projects,
append `-g`.

**Keep a local copy of the full repository.** The installer copies the skill
folder only. Helseark also reads shared instructions, prompts, schemas and
vocabulary from the repository. Follow the steps below to use those files
together. You can also skip installation and open the skill directly.

## Start with one document

Clone the repository or use **Code → Download ZIP** and unzip it. Open the
repository root in Claude Code, Codex or another coding agent that can read
and write local files. Keep private health records outside this folder.

Use this prompt to select the repository copy of the skill and its scripts.

```text
Use the Helseark skill at skills/helseark/SKILL.md to organize my lab report.
```

The [skill](skills/helseark/SKILL.md) asks for your document, person and private
folder, creates or reuses your profile, and saves a draft with source citations.
Compare it with the original before explicitly approving it. You can also ask the
skill to organize a personal note, query records or propose a correction.

For a guided walkthrough, follow [Save your first health record](docs/tutorial.md).
Use only documents you authorize the agent and its provider to read. A cloud
agent receives what you share. See [privacy boundaries](docs/explanation/privacy-and-agent-boundaries.md).

## Instructions and reference

- [Helseark skill](skills/helseark/SKILL.md) and its [shared agent instructions](instructions.md).
- [Task guide](docs/how-to.md) and [complete invented example](examples/README.md).
- [Portable tools](docs/portable-files.md) for PDF inspection, import, validation,
  coverage, duplicate detection and history, plus [record queries](docs/portable-query.md).
- [Modeling guide](docs/modeling.md) and [invented checkup](examples/checkup/README.md)
  covering lab panels, imaging, exercise stages and questionnaires.
- [Schemas and validation](docs/schemas.md): clinical records use FHIR R4, an open health-data standard.
- [Evidence and human review](docs/explanation/evidence-and-review.md).
- [Local terminology search and reviewed mappings](docs/terminology.md): bundled
  English/PT-BR Janusmed aliases, a pinned LOINC subset and UCUM support work
  offline without an account; optional full LOINC acquisition adds coverage.
  See [coverage and upstream licenses](vocabulary/README.md).

Helseark provides no medical advice. Schema validity cannot establish extraction
accuracy or clinical truth. Review and file protection remain your responsibility.
The [experimental CLI](docs/optional-cli.md) is optional; see [current scope](SCOPE.md).

[Help](SUPPORT.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) ·
[MIT License](LICENSE) · [Third-party terms](docs/maintainers/licensing.md)
