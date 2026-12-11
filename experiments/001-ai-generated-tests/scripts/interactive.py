"""Pinned interactive terminals. The only stdin for a live client is the operator's TTY."""
import hashlib
import os
import subprocess
import sys

from materials import LAB

IMAGE = "mcr.microsoft.com/dotnet/runtime-deps@sha256:b1a0b1e8116082810ca5962a25a5fbbbc5c1254562305454f6747122dbf25545"
PROFILES = {
    "claude": dict(agent="Claude Code", model="claude-sonnet-5-5", effort="high", cli="2.1.332",
                   binary_sha256="a2df1f41bb00250992926420d0063f89b127cb81abdd284dbefb80c50ff1d026"),
    "codex": dict(agent="OpenAI Codex", model="gpt-6.2-sol", effort="high", cli="0.177.1",
                  binary_sha256="601d7a778446c76f8d1df3521d5a72b4a302fd758785f07d533e6ae185230b40"),
}
CODEX_DISABLED = ("shell_tool", "multi_agent", "multi_agent_v2", "memories", "apps", "plugins",
                  "hooks", "code_mode", "code_mode_host", "goals", "shell_snapshot",
                  "skill_mcp_dependency_install")
# Check the same mounts, user, permissions and home before masking system utilities.
INSPECT = r"""
set -eu
test "$(id -u)" != 0
test "$(pwd)" = /workspace
test -z "$(find /workspace -type d -name .git -print -quit)"
test -z "$(find /session -mindepth 1 -print -quit)"
test -z "$(find /workspace -mindepth 1 ! -type d ! -type f -print -quit)"
for path in /.git /AGENTS.md /CLAUDE.md /.claude /.codex /etc/claude-code /etc/codex \
            /var/run/docker.sock /repo /input /binaries /cache /work; do
    test ! -e "$path"
done
test ! -w /workspace
test ! -w /
test ! -w /opt/client
test -z "$(find /workspace -writable -print -quit)"
if command -v dotnet; then exit 1; fi
if env | cut -d= -f1 | grep -Eq '^(ANTHROPIC_|OPENAI_|SSH_|GITHUB_|AWS_|CODEX_|.*TOKEN|.*API_KEY)'; then exit 1; fi
find /workspace -type f -exec sha256sum {} +
"""


def options(agent):
    profile = PROFILES[agent]
    flags = ["--model", profile["model"]]
    if agent == "claude":
        return flags + ["--effort", profile["effort"], "--restricted", "--tools", "",
                        "--disallowedTools", "mcp__*", "--strict-mcp-config", "--no-chrome",
                        "--setting-sources", "", "--permission-mode", "dontAsk",
                        "--settings", '{"disableAllHooks":true,"autoMemoryEnabled":false}']
    for feature in CODEX_DISABLED:
        flags.extend(["--disable", feature])
    return flags + ["--sandbox", "read-only", "--ask-for-approval", "never",
                    "-c", "web_search=disabled", "-c", "project_doc_max_bytes=0",
                    "-c", "model_reasoning_effort=" + profile["effort"],
                    "-c", "history.persistence=none", "-c", "check_for_update_on_startup=false"]


def install(agent):
    installer = "install.sh" if agent == "claude" else "install-codex.sh"
    subprocess.run(["docker", "pull", IMAGE], check=True)
    subprocess.run(["bash", "adapters/" + installer], check=True)


def container(agent, workspace, *, live=False, inspect=False):
    binary = LAB / "cli" / agent
    if binary.is_symlink() or not binary.is_file() or binary.resolve() != binary:
        raise ValueError(f"Install the pinned client with ./lab manual install --agent {agent}")
    with binary.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != PROFILES[agent]["binary_sha256"]:
            raise ValueError("Pinned client checksum mismatch")
    if not workspace.is_dir() or workspace.resolve() != workspace or not workspace.is_relative_to(LAB):
        raise ValueError("Unsafe input directory")
    args = ["docker", "run", "--rm", "--pull", "never", "--log-driver", "none",
            "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--cpus", "3", "--memory", "6g", "--memory-swap", "6g", "--pids-limit", "256",
            "--user", f"{os.getuid()}:{os.getgid()}", "--hostname", "session",
            "--tmpfs", "/session:rw,noexec,nosuid,nodev,size=512m,mode=1777",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=512m,mode=1777",
            "--env", "HOME=/session", "--env", "TERM=xterm-256color",
            "--env", "DISABLE_AUTOUPDATER=1", "--env", "CLAUDE_CODE_DISABLE_AUTO_MEMORY=1",
            "--env", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
            "--mount", f"type=bind,src={binary},dst=/opt/client,readonly",
            "--mount", f"type=bind,src={workspace},dst=/workspace,readonly", "-w", "/workspace"]
    args += ["-it"] if live else ["--network", "none"]
    if inspect:
        return args + [IMAGE, "/bin/sh", "-ec", INSPECT]
    for folder in ("/usr/bin", "/usr/sbin"):
        args += ["--tmpfs", folder + ":ro,noexec,mode=000"]
    return args + [IMAGE, "/opt/client", *options(agent)]


def probe(agent, workspace, expected):
    def offline(command):
        proc = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=45)
        if proc.returncode:
            raise ValueError(f"Offline {agent} isolation check failed ({proc.returncode}). "
                             f"Check Docker and ./lab manual install --agent {agent}. {proc.stderr[:250]}")
        return proc.stdout
    lines = offline(container(agent, workspace, inspect=True)).splitlines()
    mounted = {path.removeprefix("/workspace/"): sha for sha, path in (line.split("  ", 1) for line in lines)}
    if mounted != expected:
        raise ValueError("Unexpected files in the mounted workspace")
    client = container(agent, workspace)
    version = offline(client + ["--version"]).strip()
    pinned = PROFILES[agent]["cli"]
    expected_version = f"{pinned} (Claude Code)" if agent == "claude" else f"codex-cli {pinned}"
    if version != expected_version:
        raise ValueError("Unexpected client version")
    if agent == "codex":
        features = {line.split()[0]: line.split()[-1] for line in offline(client + ["features", "list"]).splitlines()}
        if any(features.get(key) != "false" for key in CODEX_DISABLED):
            raise ValueError("Codex features differ from the pinned policy")
    else:
        help_text = offline(client + ["--help"])
        if any(flag not in help_text for flag in options(agent) if flag.startswith("--")):
            raise ValueError("Claude Code is missing a required restriction")
    return version


def open_terminal(agent, workspace):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise ValueError("An operator terminal is required")
    return subprocess.run(container(agent, workspace, live=True)).returncode
