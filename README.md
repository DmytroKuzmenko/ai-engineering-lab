# AI Engineering Lab

Reproducible engineering experiments about using AI in software delivery. Each study connects a practical question to inspectable code, a written protocol and evidence that a reviewer can regenerate.

## Research catalog

| Study | Engineering question | Stack | Evidence |
|---|---|---|---|
| [001 · AI-generated tests](experiments/001-ai-generated-tests/README.md) | Can a test suite pass on faulty retail code and resist a correct fix? | .NET 10, xUnit, Coverlet, Stryker.NET, Docker | [Control validation](experiments/001-ai-generated-tests/results/README.md) · AI collection pending |

Start with the [retail rules](experiments/001-ai-generated-tests/specifications/contract.md), then inspect [how one fault is attributed at a time](experiments/001-ai-generated-tests/protocol/design.md). No model account is needed to check the lab.

```bash
cd experiments/001-ai-generated-tests
./lab doctor
./lab restore
./lab validate
```

The first restore downloads pinned dependencies. Validation operates offline with the cached images and packages.

## Repository conventions

Every experiment owns its dependencies, execution instructions, evaluation, evidence and publication material. There is no repository-wide build. Cite a specific commit for a published result. New studies can extend this catalog without changing past measurements.

- [Research principles](docs/research-principles.md) and [reproducibility](docs/reproducibility.md)
- [Adding an experiment](docs/adding-an-experiment.md) and [template](templates/experiment/README.md)
- [Contribution guidance](CONTRIBUTING.md)

License selection is pending owner approval. No open-source license has been granted yet.
