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
4. Manually paste the entire text between the prompt markers, excluding both markers. Submit **once**. Decline tool requests. Copy only the complete C# file verbatim, preserving formatting. Use the client's copy action or terminal selection. Avoid terminal line numbers, wrapping and Markdown fences. Keep invalid assertions and syntax exactly as supplied.
5. Exit the client. At the lab prompt, type `yes` only if the settings, single submission and tool restrictions held. Paste the C# content and press **Ctrl+D on an empty line**. The lab hashes and archives those bytes, then prints progress. A file import gives exact control over line endings.

Press Enter instead of `open` to leave the slot prepared. Press Enter instead of `yes` to postpone import. An SSH client may intercept Ctrl+D or clipboard operations. Use the file option below in that case. Each terminal has a disposable home, so expect to sign in for each slot.

## Recovery and file import

```bash
./lab manual status
./lab manual verify
./lab manual collect
```

Status shows the run directory. For a file import, save the original as `inbox/Generated.cs` inside that directory, then run `./lab manual collect` and confirm the session. With an empty inbox, collect accepts a pasted response. The lab checks the original and archive hashes and rejects links, extra inbox files, oversized imports and changed inputs. The expected format is one UTF-8 C# file up to 1 MiB. Use the same agent flag on every command.

| Situation | Action |
|---|---|
| Prepared, terminal never opened | Repeat `./lab manual next` to resume the same slot |
| CLI exited or disconnected before submission | Close the old session. Only if certain nothing was sent, run `./lab manual collect --unsubmitted`, then `./lab manual next` |
| Reply received, import interrupted | Use `./lab manual collect` to finish with the original file |
| Faulty assertion or compiler error | Import the file unchanged |
| No reply, uncertain submission, wrong profile, extra turn or tool use | Preserve any partial response in the inbox. Run `./lab manual collect --failed 'specific reason'` |
| Unexpected input change | Investigate. An explicit failed collection records input damage and consumes the slot |
| All 20 slots used | Review the cohort and run the evaluation below |

Avoid putting credentials, transcripts or customer information in reasons or response files. A failed generation remains in the attempted denominator. Use the frozen study order and preserve all archives. A second `next` cannot restart an opened conversation.

## Evaluate and analyze

```bash
./lab manual evaluate --agent claude
# Complete each review.json using the protocol and TRX evidence.
./lab manual report --agent claude
```

The same offline evaluator, coverage and mutation rules apply to every profile. The private base directory is `.lab/manual/<agent>/<model>/<effort>/<cli>/`. Each `runs/<slot>/` contains its own inputs, prompt, metadata, inbox and preserved source, or a failure record. Review each nomination against the original assertion, failure message, requirement and single source change. Set `decision` to `accept` or `reject` and explain the reason. Reports and charts appear in the cohort's `report/`. To replay a reviewed snapshot, use the three JSON files per slot described in the [snapshot instructions](README.md). Keep each snapshot under a unique directory in `results/`.

The later replication starts with `./lab manual install --agent codex`, `./lab manual verify --agent codex` and `./lab manual next --agent codex`. Choose ChatGPT sign-in and check gpt-6.2-sol with high effort. The Codex study starts at its own A1.

## Isolation and measurement limits

The operator transfers the preassembled prompt and response. This avoids granting a client write access to the repository, output archive or prior runs. The lab passes the real terminal through to the official interactive executable. It never feeds text to the composer. The CLI owns sign-in. Temporary credentials and session files disappear when its container exits. The separate offline evaluator receives the generated source and trusted build inputs.

The only bind mounts available during a generation are the verified official binary and a read-only workspace for that arm. The pinned base image lacks the .NET runtime. The container runs with a read-only root, unprivileged UID, dropped capabilities, no published ports, disposable storage and masked system command directories. Network access is needed for interactive sign-in and inference. The offline probe checks the accessible file hashes, mount permissions, fresh home, instruction and credential paths, client version and restrictions. The filesystem inspection uses a shell before masking the system utilities. Version, help and feature probes use the masks with networking disabled.

- Claude uses restricted mode, an empty built-in tool list, strict MCP configuration, explicit MCP denial, ignored local settings and disabled hooks and auto memory. [Claude Code CLI](https://code.claude.com/docs/en/cli-reference) · [Authentication](https://code.claude.com/docs/en/authentication)
- Codex uses a read-only sandbox, disabled command tools, apps, plugins, hooks, memories, subagents, code mode and web search, and zero project instruction bytes. The offline client feature listing must confirm the disabled flags. [Codex CLI](https://developers.openai.com/codex/cli/reference/) · [Configuration](https://developers.openai.com/codex/config-reference/) · [Sign-in](https://developers.openai.com/codex/auth/)

Local checks cover file access and client configuration. Account-level policy, service behavior and transcript fidelity require operator observation. If the CLI exposes additional context or execution tools, stop and record the deviation. Never start a host client inside the research tree. The personal subscription workflow records unavailable usage and costs as null.
