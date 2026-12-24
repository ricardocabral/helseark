# Experimental vault runtime

The Python library and `helseark` CLI manage transactional vaults. The runtime
retains source files, binds a human review to the exact proposal and publishes
complete immutable revisions atomically. Agent handoffs use the legacy
[agent-kit](https://github.com/ricardocabral/helseark/blob/main/agent-kit/README.md).

Use the [Helseark skill](https://github.com/ricardocabral/helseark/blob/main/skills/helseark/SKILL.md) to organize health records
as ordinary files. For a synthetic vault, follow the setup and examples in the
[optional CLI guide](https://github.com/ricardocabral/helseark/blob/main/docs/optional-cli.md).

Contributors can build and install the same `helseark` package from the
repository root. The build also packages the shared clinical token and PDF
quality modules from the [skill scripts](https://github.com/ricardocabral/helseark/tree/main/skills/helseark/scripts).
