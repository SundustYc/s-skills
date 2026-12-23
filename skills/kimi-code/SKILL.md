---
name: kimi-code
description: >-
  Invoke, configure, or troubleshoot the Kimi Code CLI (kimi, kimi-code,
  调用 Kimi, 启动 Kimi), including scripted prompts and session resumption.
  General questions about Moonshot or Kimi models do not require the CLI.
metadata:
  short-description: How other agents should invoke the Kimi Code CLI
---
# Kimi Code CLI

## Choose the workspace and shell

Kimi is installed only in WSL on this machine. Start in the target project.
Kimi uses the working directory for workspace access and session lookup.
Use WSL paths inside prompts.

**Inside WSL**, run Bash commands directly. In each fresh shell, resolve
`kimi` before use. A non-interactive login shell may skip the PATH setup
in `~/.bashrc`.

```bash
command -v kimi >/dev/null || export PATH="$HOME/.kimi-code/bin:$PATH"
kimi --version
```

If resolution still fails, report the missing CLI and stop.

**From Windows PowerShell**, change to the project first and include the
PATH setup in the same WSL invocation as the command. For example:

```powershell
wsl.exe -e bash -lc 'export PATH=$HOME/.kimi-code/bin:$PATH && exec kimi --version'
wsl.exe -e bash -lc 'export PATH=$HOME/.kimi-code/bin:$PATH && exec kimi -p ''Review the diff. Report findings only. Do not edit files.'''
```

These examples use fixed text. For arbitrary prompts, use the Bash pattern
below inside WSL. Never interpolate user text into a `bash -lc` command string.

## Run a task

Pass only the task and workspace access the user authorized. For a review,
tell Kimi to report findings without edits. Prompt mode may run tools without
asking. For strictly read-only work, enforce that restriction in the execution
environment. Do not expand access or enable `--auto` on your own.

Use `-p` without a TTY. Pass the prompt as one argument. For dynamic text,
pass an existing variable as `"$prompt"` or use a process argument array.
For a fixed multiline prompt, use a quoted here-document:

```bash
prompt=$(cat <<'KIMI_PROMPT'
Review the current diff. Report findings only. Do not edit files.
KIMI_PROMPT
)
kimi -p "$prompt"
```

- Continue in the current directory with `kimi -c -p "$prompt"`, or resume
  a known session with `kimi -S "$session_id" -p "$prompt"`. Use
  `kimi session list` to identify the right session when needed.
- Add `--output-format stream-json` for structured output. Text is the default.
- Do not combine `-p` with `-y`, `--auto`, or `--plan`. Only start the
  interactive UI in a real TTY.

Check the exit status immediately. For workspace tasks, compare changes
against the starting state, including untracked files. Report failures or
unexpected edits and preserve existing user changes. Check for partial work
before retrying a failed command.

## Troubleshooting and other commands

- Run `kimi doctor` for configuration errors and `kimi provider list` for
  provider or model issues. Report the specific error without sharing API
  keys, device IDs, or bearer tokens.
- For a 401, check the provider and login region before starting a browser
  login. For a Bash hook error, check the referenced script under
  `$HOME/.kimi-code/hooks/`. Leave configuration unchanged unless requested.
- See [commands](references/commands.md) for interactive mode, session
  management, login, providers, model aliases, skills, Web UI, ACP,
  maintenance, and flag conflicts. Verify version-specific options with
  `kimi --help` or the [CLI reference](https://moonshotai.github.io/kimi-code/en/reference/kimi-command.html).
