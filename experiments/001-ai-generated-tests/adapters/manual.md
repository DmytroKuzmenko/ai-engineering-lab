# One human-operated generation

Use a real interactive terminal on the Docker host. Run from the experiment directory. Claude Code is the default. Every command accepts `--agent codex` for the later replication. The two profiles have independent schedules and archives.

## Setup

On a new checkout, install the experiment dependencies and the selected official client. These downloads stay local to the experiment and Docker. The preflight uses an offline container and requires no login.

```bash
./lab restore
./lab manual install --agent claude
./lab validate
./lab manual verify --agent claude
./lab manual status
```

The shared host already has the pinned clients and image after setup. Check the status before each batch. A changed study fingerprint requires new validation. An existing study also requires its original Git revision.

## First slot and all subsequent slots

```bash
./lab manual next --agent claude
```

1. Check the run ID. A1 comes first. The lab prints the exact prompt and a second-terminal command that displays only the prompt. Use that command again after login if your clipboard contains a login URL.
2. Type `open` at the lab prompt. The new interactive terminal starts with an empty composer. Choose your personal subscription through the official sign-in screens. Use browser sign-in or the displayed device flow. Keep any login codes inside that client.
3. Verify the client shows the intended account, model and high effort. For the primary cohort use Claude Sonnet 5.5. If a billing prompt asks to enable additional usage, decline it. Check that the conversation is fresh and tools are disabled. If settings differ, stop before sending.
4. Manually paste the entire text between the prompt markers, excluding both markers. Submit **once**. Decline tool requests. Copy the entire assistant reply verbatim, including any prose, Markdown fences, syntax errors or refusal. Retain the original privately until the transfer is verified. Exclude terminal decorations, login details and the rest of the conversation.
5. Exit the client. Type `yes` only if the settings, single submission and tool restrictions held. Paste the reply and press **Ctrl+D on an empty line**. For exact line endings use file import below.
6. Check the byte count, SHA-256 and first and last bytes against the original. Type `complete` only for the complete reply containing C#, including broken code. Type `no-code` for a complete refusal or prose-only reply. Press Enter to pause if the transfer is uncertain. The session attestation alone leaves the slot open.

Press Enter instead of `open` to leave the slot prepared. Press Enter instead of `yes` to postpone import. An SSH client may intercept Ctrl+D or clipboard operations. Use the file option below in that case. Each terminal has a disposable home, so expect to sign in for each slot.

## Recovery and file import

```bash
./lab manual status
./lab manual verify
./lab manual collect
```

Status shows the active run directory. For file import, save the complete UTF-8 reply (up to 1 MiB) as `inbox/response.txt` there. Run `./lab manual collect` and confirm the session and transfer. With an empty inbox, collect accepts a paste. Redirected input with `--confirm` stages bytes and attests the session only. Finish in a terminal with `./lab manual collect`. Use the same agent flag throughout.

The private original stays in `inbox/response.txt`. The lab derives `Generated.cs` using the [existing extraction rule](../scripts/runner.py). It removes only a surrounding Markdown fence (plain, cs, csharp or c#). Prose surrounding a code block stays in the source. Picking a snippet or repairing code would change the protocol. The lab records `response_sha256`, `source_sha256` and `transfer_status` in `run.json` and checks the extraction on audit. Keep raw replies and source under the ignored `.lab/` directory.

| Situation | Action |
|---|---|
| Prepared, terminal never opened | Repeat `./lab manual next` to resume the same slot |
| CLI exited or disconnected before submission | Close the old session. Only if certain nothing was sent, run `./lab manual collect --unsubmitted`, then `./lab manual next` |
| Transfer interrupted | Resume with `./lab manual collect`. If the staged reply is truncated, pause. In the open slot only, move it to an unused name such as `partial-1.txt` outside the inbox in that run directory. Transfer the same original again. |
| Faulty assertion or compiler error | Confirm the complete reply unchanged. Retain the compiler or test evidence. |
| Refusal or prose without code | Confirm `no-code`. The slot records `generation_failed` with the original reply and a null source hash. |
| No reply, uncertain submission, unrecoverable transfer, wrong profile, extra turn or tool use | Preserve available bytes in `inbox/response.txt`. Run `./lab manual collect --failed 'specific reason'`. Confirm `complete` or `partial` for available evidence, or `missing` for an empty inbox. |
| Unexpected input change | Investigate. An explicit failed collection records input damage and consumes the slot |
| All 20 slots used | Review the cohort and run the evaluation below |

Keep reasons factual and free of credentials and reply text. State whether submission was confirmed or uncertain. Once transfer starts, `--unsubmitted` is blocked even if the inbox is emptied. A failed generation consumes its scheduled attempt. Preserve finalized files. A fresh draw after a possible submission would bias the sample.

## Evaluate and analyze

```bash
./lab manual evaluate --agent claude
# Complete each review.json using the protocol and TRX evidence.
./lab manual report --agent claude
```

The same offline evaluator, coverage and mutation rules apply to every profile. The private base directory is `.lab/manual/<agent>/<model>/<effort>/<cli>/`. Each `runs/<slot>/` contains its own inputs, prompt, metadata, inbox and preserved source, or a failure record. Review each nomination against the original assertion, failure message, requirement and single source change. Set `decision` to `accept` or `reject` and explain the reason. Reports and charts appear in the cohort's `report/`. To replay a reviewed snapshot, use the three JSON files per slot described in the [snapshot instructions](README.md). Keep each snapshot under a unique directory in `results/`.

### Recording outcomes

Use one row per generation. Read `evaluation.json` and `review.json` alongside `run.json`. The [attempted-yield endpoint](../protocol/design.md#endpoints-and-denominators) gives unsuccessful attempts zero credited IDs. Keep their behavioral detection scores unavailable when describing results.

| Evidence | Interpretation |
|---|---|
| Open slot or missing evaluation | Pending. Preserve the original and finish collection or evaluation. |
| `generation_failed` or `compile_failed` | Record the failure reason or compiler diagnostics. Detection ability is unknown. |
| `evaluation_failed` | Preserve the error, logs and matrix. Record a confirmed infrastructure cause separately from invalid test evidence such as inconsistent discovery. A completed failure record is skipped on rerun. Document any proposed correction in a dated amendment. |
| `evaluated` with completed review | Record distinct accepted detections out of 12. Zero accepted IDs gives 0/12. Report invalid or unstable cases alongside it, including suites with no stable cases. A failing reference suite can still contain valid detections. |
| `evaluated` with a secondary tool error | Keep the paired score. Record unavailable coverage or mutation measurements as missing and retain the tool logs. |

If evaluation stopped before writing `evaluation.json`, repeat `./lab manual evaluate` on the same archive. The runner verifies the source hash and preserves interrupted evidence. Keep the original generation and its slot throughout.

The later replication starts with `./lab manual install --agent codex`, `./lab manual verify --agent codex` and `./lab manual next --agent codex`. Choose ChatGPT sign-in and check gpt-6.2-sol with high effort. The Codex study starts at its own A1.

## Isolation and measurement limits

The operator transfers the preassembled prompt and response. This avoids granting a client write access to the repository, output archive or prior runs. The lab passes the real terminal through to the official interactive executable. It never feeds text to the composer. The CLI owns sign-in. Temporary credentials and session files disappear when its container exits. The separate offline evaluator receives the generated source and trusted build inputs.

The only bind mounts available during a generation are the verified official binary and a read-only workspace for that arm. The pinned base image lacks the .NET runtime. The container runs with a read-only root, unprivileged UID, dropped capabilities, no published ports, disposable storage and masked system command directories. Network access is needed for interactive sign-in and inference. The offline probe checks the accessible file hashes, mount permissions, fresh home, instruction and credential paths, client version and restrictions. The filesystem inspection uses a shell before masking the system utilities. Version, help and feature probes use the masks with networking disabled.

- Claude uses restricted mode, an empty built-in tool list, strict MCP configuration, explicit MCP denial, ignored local settings and disabled hooks and auto memory. [Claude Code CLI](https://code.claude.com/docs/en/cli-reference) · [Authentication](https://code.claude.com/docs/en/authentication)
- Codex uses a read-only sandbox, disabled command tools, apps, plugins, hooks, memories, subagents, code mode and web search, and zero project instruction bytes. The offline client feature listing must confirm the disabled flags. [Codex CLI](https://developers.openai.com/codex/cli/reference/) · [Configuration](https://developers.openai.com/codex/config-reference/) · [Sign-in](https://developers.openai.com/codex/auth/)

Local checks cover file access and client configuration. Account-level policy, service behavior and transcript fidelity require operator observation. If the CLI exposes additional context or execution tools, stop and record the deviation. Never start a host client inside the research tree. The personal subscription workflow records unavailable usage and costs as null.
