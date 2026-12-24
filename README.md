<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/svg/helseark-horizontal-reverse.svg">
  <img src="docs/brand/svg/helseark-horizontal-color.svg" alt="Helseark logo" width="480" height="120">
</picture>

Helseark is an agent skill for organizing lab reports and personal notes into
FHIR R4 records. Keep the originals, check each citation and decide what to
accept. You can query your records and correct them without losing earlier versions.

## Install

With Node.js and `npx` available, run the
[Skills CLI](https://github.com/vercel-labs/skills#quick-start) in your project.
Select your agent if prompted. Add `-g` for a user-wide installation.

```sh
npx skills add ricardocabral/helseark --skill helseark
```

The [skill folder](skills/helseark/) includes the instructions, scripts, schemas,
English and Brazilian Portuguese vocabulary, and examples. No repository checkout
or Helseark CLI is required. You can also copy that folder into your agent's
skills directory.

## Start with one document

Open your agent in the project and ask it to use Helseark.

```text
Use the Helseark skill to organize my lab report. Show me the draft and
its citations before saving anything as an accepted record.
```

Confirm the person and choose a private folder outside the project. Compare
the draft with the original before approving it. Share only files your agent
and its provider are authorized to read. A cloud agent receives what you share.
Helseark provides no medical advice.

The optional [local tools](skills/helseark/references/portable-files.md#optional-setup) use
Python 3.12 and `jsonschema`. PDF inspection and import also require Poppler.
Install these dependencies separately if you use the scripts.

## Instructions and reference

- [First import](skills/helseark/references/tutorial.md) · [Invented checkup](skills/helseark/examples/checkup/) · [Privacy](docs/explanation/privacy-and-agent-boundaries.md)
- [Query records](skills/helseark/references/portable-query.md) · [Review and correct](skills/helseark/references/how-to.md)
- [FHIR modeling](skills/helseark/references/modeling.md) · [Schema checks](skills/helseark/references/schemas.md) · [Terminology](skills/helseark/references/terminology.md)

[Help](SUPPORT.md) · [Contribute](CONTRIBUTING.md) · [Scope](SCOPE.md) ·
[Experimental CLI](docs/optional-cli.md) · [Security](SECURITY.md) ·
[MIT license](LICENSE) · [Third-party terms](docs/maintainers/licensing.md)
