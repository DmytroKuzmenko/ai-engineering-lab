# Evidence for experiment 001

**Collection status · 24 December 2026** · All 20 planned Claude Code generations were collected on 12 December. The evaluator completed on 19 suites, and one did not compile. The manual review has not been done: 0 of 1060 nominated test/fault pairs have a decision. Research outcomes remain open. Raw responses, generated tests and result matrices are not in this repository, so these counts cannot be checked from it.

This page records deterministic harness checks with synthetic, hand-written tests. The sections dated 10 and 11 December were written before collection and are kept as history. Where they call collection, the paid study or hosted CI pending, they describe those dates.

## Offline validation · 10 December 2026

The validation target is the harness at revision `2d679ba`. The host supplied Linux x86-64, Docker Engine 28.0.4 and Python 3.12.3 for orchestration. The isolated SDK reported .NET 10.0.405. The test project locks xUnit 2.9.3, its VSTest adapter 3.1.5, Microsoft.NET.Test.Sdk 18.5.1 and Coverlet collector 10.0.1. Stryker.NET is pinned to 5.2.0. The analysis image uses Python 3.13 with Matplotlib 3.10.8.

Run these commands from the experiment directory. Restore downloads dependencies, and the optional CLI check requires the separate pinned download described in the runbook.

```bash
./lab doctor
./lab restore
./lab validate
./lab check-cli
```

### Acceptance witnesses

The reference, combined version, twelve isolated variants and C stubs compiled and matched on reflected public API. The acceptance matrix ran in both forward and reverse order. Each pass produced the following counts.

| Implementation | Passed | Failed | Expected failures observed |
|---|---:|---:|---|
| Reference | 15 | 0 | None |
| Combined | 3 | 12 | D01 through D12 |
| Each single change | 14 | 1 | Only the corresponding witness |

That gives 420 case observations across both passes, with 15 distinct tests. The [source register](../evaluation/defects.json) and [traceability table](../evaluation/traceability.md) identify the changed expression, sample input and business consequence.

### Evaluation controls

The controls exercise classification on known assertions. Their labels serve as quality checks. A small selected set of controls cannot estimate evaluator accuracy on unseen model output.

| Fixture | Expected and observed behavior |
|---|---|
| [Mixed](../controls/Mixed.cs) | One D01 detection, one D01 reinforcement, one agreement and one case failing both baselines |
| [Green](../controls/Green.cs) | Three passing reference cases, including detections of D01 and D08 |
| [Broken](../controls/Broken.cs) | Compiler rejection for the missing method, zero credited faults |
| [Legacy](../controls/Legacy.cs) | Both tests passed on combined code. The threshold assertion failed on the reference in both repeats. Only D01 reversed that failure in isolation |

All four fixtures matched their control keys. The Green control covered 18 of 98 production lines (18.37%) and 2 of 28 branches (7.14%). Stryker recorded 7 killed, 7 surviving and 72 uncovered mutants. The score was 7/86 (8.14%) after excluding 13 ignored mutants. These figures concern the three-test control fixture alone.

The final `./lab validate` exited successfully after the fixes, including five Python evidence checks, the repeated acceptance and control matrices and all six chart pairs. The [demonstration heatmap](../charts/control-heatmap.svg) uses the hand-written fixture labels explained in the [chart guide](../charts/README.md). The local analysis output is available under `.lab/control-report/`.

### Isolation and provenance

The A, B, C and D bundles contained 4, 5, 5 and 6 files respectively. The verifier checked common input bytes and rejected an injected extra file. C compiled with API stubs. The pinned CLI accepted the tool-free flags and returned the expected logged-out state with zero API time under disabled networking. Live authentication and provider response formats still need confirmation during the first approved slot.

The offline Python checks exercise a model mismatch, mixed revisions and prompts, pilot IDs, an unstable case, duplicate or incomplete test results, incomplete and rejected reviews, and source extraction. The runner stores the validation fingerprint locally. Changes to frozen study inputs invalidate the generation gate.

### Execution notes

Initial setup exposed an unsupported Stryker version flag, a false mismatch from comparing binary files instead of the public API, and a misspelled Coverlet branch-count key. The fixes use the installed tool listing, reflection and the actual Cobertura attribute. A review rerun received a termination signal during controls. Its disposable container exited before the next run. The SDK emitted a workload verification advisory during builds. All projects target the base SDK. See the [review record](review.md) for the allocation correction, measurement safeguards and residual risks.

The GitHub Actions workflow is prepared locally. Its hosted execution and the paid study are pending. After approval, follow the [generation and snapshot runbook](../adapters/README.md). Preserve the validation evidence when adding dated AI results.

## Manual workflow checks · 11 December 2026

The manual workflow uses the [operator guide](../adapters/manual.md) and [pre-collection amendment](../protocol/design.md). Both real schedules start with A1. The earlier CLI rejection test above belongs to the optional API adapter.

The synthetic checks use isolated temporary directories and hand-written source files. They exercise all 20 positions for both profiles and compare their prompts and input hashes byte for byte. They also check duplicate collection, interruption recovery, a failed attempt with a partial file, archive integrity, source and prompt changes, injected instructions, symlinks, configuration drift and rejection of mixed cohorts.

The operator records the effective settings and single-turn compliance at import. The lab records client versions and session timing. Provider-side behavior, authenticated UI details and copy fidelity still require observation during an approved manual session.

The 11 December rerun of `./lab validate` passed all ten Python checks, both passes of the 15-case acceptance matrix, the four control suites, Coverlet, Stryker and six chart pairs. A separate offline cross-check paired byte-identical Legacy and Broken imports for each agent with the measured control evidence. Both profiles reproduced the D01 suite reversal and compiler rejection. These temporary fixtures were discarded.

Both `./lab manual verify --agent claude` and `./lab manual verify --agent codex` passed. Each client saw the intended 4, 5, 5 and 6 read-only material files in A through D. The offline probes checked Claude Code 2.1.332 and Codex CLI 0.177.1. Each real status display reported 0 completed, 20 remaining, zero failed or incomplete, and A1 next.

## Hosted validation · 24 December 2026

The [offline controls workflow](../../../.github/workflows/experiment-001.yml) now runs on GitHub. Its [first run](https://github.com/DmytroKuzmenko/ai-engineering-lab/actions/runs/51605789023) failed during restore because the machine had 2 CPUs and the harness asks Docker for 3. The workflow now lowers that limit without changing study files. The [run on `ff64205`](https://github.com/DmytroKuzmenko/ai-engineering-lab/actions/runs/51659984174) completed `./lab doctor`, `./lab restore` and `./lab validate`. It uses the hand-written controls only and says nothing about the collected suites.
