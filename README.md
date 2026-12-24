# AI Engineering Lab

Reproducible engineering experiments about using AI in software delivery. Each study connects a practical question to inspectable code, a written protocol and evidence that a reviewer can regenerate.

## Research catalog

| Study | Engineering question | Stack | Evidence |
|---|---|---|---|
| [001 · AI-generated tests](experiments/001-ai-generated-tests/README.md) | Can a test suite pass on faulty retail code and resist a correct fix? | .NET 10, xUnit, Coverlet, Stryker.NET, Docker | [Control validation](experiments/001-ai-generated-tests/results/README.md) · AI suites collected, review not done, no AI findings |

## Status · 24 December 2026

**There are no conclusions about AI yet.** This repository currently offers a test bench: a synthetic retail contract, twelve isolated faults, an offline evaluator and hand-written control suites that check the evaluator itself.

- The planned 20 Claude Code generations were collected on 12 December 2026. The evaluator completed on 19 suites; one did not compile.
- The manual review that decides whether a test/fault pair really counts has not been done: 0 of 1060 nominated pairs have a decision. Until it is, no comparison between conditions and no statement about the quality of AI-written tests is supported.
- Raw responses, generated tests and result matrices are not in this repository, so these counts cannot be checked from it.
- The [experiment README](experiments/001-ai-generated-tests/README.md) and [validation record](experiments/001-ai-generated-tests/results/README.md) were written before collection and still describe it as pending. They are left unchanged here.

Start with the [retail rules](experiments/001-ai-generated-tests/specifications/contract.md), then inspect [how one fault is attributed at a time](experiments/001-ai-generated-tests/protocol/design.md). No model account is needed to check the lab.

## Reproduce the offline checks

You need Linux x86-64, Docker Engine usable by a non-root account, Bash, flock, Git and Python 3.11 or later. The containers ask for 3 CPUs and 6 GiB of memory. On a machine with fewer CPUs Docker refuses to start them; the [CI workflow](.github/workflows/experiment-001.yml) shows how to lower the limit without changing study files.

```bash
cd experiments/001-ai-generated-tests
./lab doctor
./lab restore
./lab validate
```

The first restore downloads pinned images and dependencies. Validation then operates offline with that cache. This reproduces the checks on the harness with hand-written controls. It does not reproduce the AI generations or any result about them.

## Limitations

- One synthetic library, one model and five samples per condition cannot establish a general ranking.
- Attribution review is manual and not blind to the condition.
- Submission and copying of replies were manual, so effective settings and copy fidelity rest on the operator's observation.
- One setup session for slot A1, in which the study prompt was reported as not submitted, was excluded by the owner's decision. The protocol document does not yet record this amendment.
- The collected runs are bound to revision `8628f17`. Evaluating or reporting them requires a checkout of that revision.
- Restore disables NuGet audit. A separate Trivy scan on 24 December 2026 found no known vulnerabilities in the locked test packages and two in the tooling: CVE-2026-142212 in YamlDotNet 18.1.0, bundled with Stryker.NET 5.2.0, and CVE-2026-137940 in Pillow 13.0.0. Both versions remain pinned. The container images were not scanned.
- The [interview notes](experiments/001-ai-generated-tests/publication/interview-talking-points.md) describe prompt delivery on stdin, which belongs to the optional API adapter. The collected runs used manual submission in an interactive client. The publication drafts contain placeholders and report no results.

See [the protocol](experiments/001-ai-generated-tests/protocol/design.md) for the full design.

## Repository conventions

Every experiment owns its dependencies, execution instructions, evaluation, evidence and publication material. There is no repository-wide build. Cite a specific commit for a published result. New studies can extend this catalog without changing past measurements.

- [Research principles](docs/research-principles.md) and [reproducibility](docs/reproducibility.md)
- [Adding an experiment](docs/adding-an-experiment.md) and [template](templates/experiment/README.md)
- [Contribution guidance](CONTRIBUTING.md)

## License

[MIT](LICENSE).
