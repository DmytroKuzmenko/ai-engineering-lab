# 001 · Can AI-generated tests protect a bug?

A retailer promises 10% off baskets of **at least 100**. A legacy .NET service uses `gross > 100`. A test that expects no discount at exactly 100 will pass today and fail when the team fixes the threshold. Its value depends on whether the team wanted a record of existing behavior or an independent check of the offer.

This study asks how often generated suites detect or reinforce incorrect behavior, and whether requirements, hidden implementation bodies or worked examples change the outcome.

**Status** · The initial sample comprises 20 manually operated Claude Code sessions, five per condition. All 20 were collected on 12 December 2026. The evaluator completed on 19 suites, and one did not compile. The manual review has not been done: 0 of 1060 nominated test/fault pairs have a decision, so there are no findings about AI. The lab also supports a later independent Codex replication. [Validation record](results/README.md) · [Manual operator guide](adapters/manual.md)

**Follow one assertion.** The hand-written legacy control expects a zero discount at 100. Both its tests passed on the combined implementation. Correcting the threshold broke that assertion in both repeats. The independent acceptance witness expects 10. [Legacy control](controls/Legacy.cs) · [Acceptance.D01](evaluation/Acceptance.cs) · [D01 rule and consequence](evaluation/traceability.md)

## Inspect the design

| Condition | Source | Business context |
|---|---|---|
| A | Same defective library | No external rules |
| B | Same defective library | Written contract |
| C | API declarations with throwing stubs | Written contract |
| D | Same defective library | Written contract and examples |

The synthetic [contract](specifications/contract.md) covers checkout, promotions, loyalty, returns, sale identity and allocation of fractional cents. The [fault register](evaluation/traceability.md) maps twelve requirements to concrete consequences and acceptance witnesses. Each variant changes one expression in the [reference](src/Retail/Settlement.cs). The combined implementation applies every change.

```mermaid
flowchart LR
    Inputs[Allowlisted materials] --> CLI[Operator submits one prompt in a fresh session]
    CLI --> Suite[Operator imports original xUnit source]
    Suite --> Runner[Offline Docker evaluator]
    Runner --> Matrix[Reference + combined + 12 isolated versions]
    Matrix --> Review[Repeated case outcomes and assertion review]
    Matrix --> Metrics[Passing reference only · Coverlet and Stryker]
    Review --> Report[Run-level analysis]
    Metrics --> Report
```

A test that passes on the reference and fails on a single faulty version is a candidate detection. The reverse is a candidate reinforcement. A reviewer must justify each attribution against the rule and assertion. Agreement, ambiguous outcomes and failed builds remain visible. The combined version checks whether a whole suite can be green before a fix. [Protocol and metrics](protocol/design.md) · [Related work](protocol/research.md) · [Review findings](results/review.md)

## Reproduce without a model

Run from this directory on Linux x86-64 with Docker Engine, Bash, flock, Git and Python 3.11+ for orchestration. Use a non-root account with Docker access. The experiment needs no host SDK, pip packages, API key or Claude installation.

```bash
./lab doctor
./lab restore
./lab validate
```

Restore uses the network for two digest-pinned images, locked .NET dependencies, Stryker and pinned analysis wheels. With that cache, **`./lab validate`** runs the offline checks. Keep a few GB free for images and caches. The wrapper serializes invocations, each container uses at most three CPUs and 6 GiB of memory, and no ports are published. Run one copy at a time on a shared host.

| Command | Purpose |
|---|---|
| `./lab build` | Recreate and compile every variant and check its reflected public surface |
| `./lab acceptance` | Build and check the exact 15-case failure matrix twice |
| `./lab controls` | Exercise known polarities, compiler rejection, coverage, mutation and chart exports |
| `./lab prepare` | Check file allowlists, create isolated input sets and print the frozen order |
| `./lab manual status` | Show completed, remaining, active, failed and evaluated slots |
| `./lab manual verify` | Check the pinned client, container, input sets, validation stamp and saved attempts offline |
| `./lab manual next` | Prepare the next scheduled slot or resume the current one |
| `./lab manual collect` | Finish importing a reply after an interruption |
| `./lab manual evaluate` | Evaluate the archived source using the common offline runner |
| `./lab manual report` | Render tables and six figures after adjudication |
| `./lab reproduce results/<snapshot>` | Replay a reviewed snapshot to `.lab/reproduced/` without AI access |

### Manual subscription study

The Claude Code sample is already collected. This section records the procedure and serves later cohorts.

After offline validation, install the pinned interactive client once on each new host. Verify both the client and workspace isolation before collection.

```bash
./lab manual install --agent claude
./lab manual verify --agent claude
./lab manual status
```

When ready to use the subscription, run this command once per generation.

```bash
./lab manual next --agent claude
```

Type `open` to enter the empty official client. Sign in with the subscription, verify Claude Sonnet 5.5 and high effort, then submit the displayed prompt manually once. Copy the entire assistant reply and exit. Confirm the session, paste the reply and finish with Ctrl+D on an empty line. Check the transfer before typing `complete` for a reply with C# or `no-code` for a refusal or prose-only reply. Use `./lab manual collect` to recover an interrupted transfer of the same reply. [Step-by-step instructions and failure handling](adapters/manual.md)

Use `--agent codex` on each manual command for the later replication. Its independent twenty-slot schedule starts at A1. The optional API adapter retains its original commands and study archive. [Optional API runbook](adapters/README.md)

## How to use the evidence

When reviewing a legacy test, ask where the expected amount came from. Keep characterization tests when preserving behavior is the goal. Pair them with rule-derived checks before changing prices or refunds. Inspect the assertion at the boundary even when coverage is high.

These are engineering precautions. The experiment has yet to measure their effect. One synthetic library, one model and five samples per condition cannot establish a general ranking. Mutation measures sensitivity to different code changes. Reference-only eligibility can exclude suites containing interesting wrong assertions. Read [the limitations and review procedure](protocol/design.md) before comparing arms.

[Chart guide](charts/README.md) · [Publication drafts](publication/linkedin-technical.md) · [Interview questions](publication/interview-talking-points.md)
