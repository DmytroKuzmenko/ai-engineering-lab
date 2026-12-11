> The primary study uses the [manual subscription workflow](manual.md). This page documents the optional API adapter for a separate, explicitly approved study.

# Optional Claude Code API runbook

## Offline checks

From the experiment root, run `./lab restore` once and `./lab validate` after changes. Prepare the optional CLI separately.

```bash
./lab install-cli
./lab check-cli
./lab prepare
```

The installer downloads Anthropic's Linux x64 release 2.1.332 and verifies its pinned SHA-256. The check uses an empty session directory, offline Docker networking and a credential-free invocation. Success means the expected authentication rejection reached the pinned CLI with zero API duration. Model availability and account access require a live call. [CLI reference](https://code.claude.com/docs/en/cli-reference)

## Collect only with explicit owner approval

Decide the spend ceiling with the owner first. This adapter uses API billing and a dedicated `ANTHROPIC_API_KEY`. A host Claude subscription and its cached login are outside this workflow. Use a terminal with command tracing disabled. These Bash commands read the key without echoing it or saving it in shell history.

```bash
read -rsp 'Dedicated Anthropic API key: ' ANTHROPIC_API_KEY
export ANTHROPIC_API_KEY
./lab generate next --approve-api
unset ANTHROPIC_API_KEY
```

Inspect the first slot's metadata, usage and CLI behavior before continuing. Keep the same commit and environment. With continued approval, supply the key as above and run the remaining slots.

```bash
./lab generate all --approve-api
unset ANTHROPIC_API_KEY
./lab evaluate
```

For a one-off pilot, use `./lab generate C --approve-api` followed by `./lab evaluate C`. Substitute A, B or D as needed. A pilot occupies a separate slot ending in 0. It incurs an additional call. The primary sequence uses slots ending in 1–5. Each invocation preserves existing attempts and stops on a provider error. Inspect the failed attempt, then use the same command to continue with the next slot. A started but interrupted call or a reported model mismatch requires investigation and a documented decision before continuation. Preserve the original directory as evidence.

## Boundaries and records

The only generation bind mount is the verified, read-only CLI executable. The prompt and exact file bytes travel through stdin. Claude runs in bare print mode, with an empty tool list, strict MCP settings, disabled slash commands, a fresh temporary home and session persistence disabled. Each call has one turn and a 480-second timeout. Only this client container receives the dedicated API key. Its outbound connection is required for live generation. Trusted host administrators can inspect Docker process environments.

The suite runs later in a different offline container with a read-only root, bounded temporary filesystems, dropped capabilities, a non-root user, a process limit and timeouts. It sees one suite, the project, dependency cache and variant binaries. It has neither the repository nor a host-writable bind mount. A fresh test process and runner directory are used per version and repeat. A suite shares one container across its matrix, so a malicious test could interfere with its own evidence. Inspect unexpected file access, processes, reflection, order dependence and unusual logs before interpreting a difference. Treat the harness as an engineering experiment with reviewed inputs.

In `.lab/runs/<slot>/`, inspect `inputs/`, `prompt.txt`, `run.json`, the original `response.json`, `Generated.cs`, `matrix/`, optional `metrics/`, and `evaluation.json`. Failed calls may lack source. Compare the statement and TRX diagnostics for every nomination in `review.json` with the contract and the corresponding single change. Set each decision to `accept` or `reject` and provide a specific reason. Preserve all original fields. The case, fault and direction must match the matrix. Keep a dated amendment for any correction.

Run `./lab report` to obtain `.lab/report/{report.md,runs.csv,summary.json}` and the chart pairs. To replay the tables later, create a reviewed snapshot under `results/<revision>/<slot>/` containing exactly `run.json`, `evaluation.json` and `review.json` per slot. Check diagnostics and free text for private content first. Record provider-confirmed per-attempt billing in `actual_usd` only where verifiable. Keep the CLI estimate in `estimated_usd`. Run `./lab reproduce results/<revision>` at the corresponding commit.

## Resource estimate

The plan calls for 20 tool-free generation turns. Provider request counts can vary with client retries. Allowing 3,000–8,000 input tokens per call including CLI context and 2,000–10,000 generated and reasoning tokens gives a planning range of 60,000–160,000 input and 40,000–200,000 output tokens. At the published standard Sonnet 5.5 rates of $2 and $10 per million input and output tokens on 10 December 2026, this works out to roughly $0.52–$2.32 before caching differences, taxes, retries or pilots. Output length and thinking can exceed that range. The CLI's $1 per-call estimate threshold may overshoot on a single turn. Use provider-side limits for budget control. [Model and pricing](https://platform.claude.com/docs/en/models/sonnet-5-5/overview) · [CLI budget semantics](https://code.claude.com/docs/en/cli-reference)

Each compilable suite has 28 matrix executions. Twenty compilable suites imply 560 executions plus up to 20 coverage and mutation jobs. Budget additional reviewer time per differential. Wall time depends on suite size and host load.
