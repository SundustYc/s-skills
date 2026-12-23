# Kimi Code CLI commands

Check `kimi --help` or `kimi <command> --help` for the installed version.
Replace placeholders such as `<sessionId>` before running a command.

## Interactive (real TTY only)

```bash
kimi                         # TUI in cwd
kimi -m kimi-code/k3
kimi -y                      # Ask When Needed
kimi --auto                  # Never Ask, only if explicitly requested
kimi --plan                  # plan first
kimi --skills-dir ./skills
kimi --add-dir ../other-project
kimi --agent <name>
kimi --agent-file path/to/agent.md
```

Inside the TUI, type `/help` for slash commands.

## Sessions

```bash
kimi session list
kimi -c                      # interactive, continue previous session for this cwd
kimi -S                      # picker
kimi -S <sessionId>
kimi export [sessionId]
kimi fork [sessionId]
kimi vis [sessionId]
```

`-c` and `-S` are mutually exclusive.

## Auth and providers

Only change login, providers, or installation when the task calls for it.

```bash
kimi login --region mainland-cn    # kimi.com
kimi login --region global         # kimi.ai
kimi provider list
kimi provider catalog
kimi provider add <url>            # import from a custom api.json registry
kimi provider remove <providerId>
```

Pick region from `$HOME/.kimi-code/region` when present. Do not re-login unless
`provider list` / a 401 shows the session is unauthenticated.

## Web, ACP, and maintenance

```bash
kimi web                       # local UI, default 127.0.0.1:58627
kimi web --no-open
kimi web --port 58627
kimi acp                       # Agent Client Protocol over stdio
kimi acp --login --region mainland-cn
kimi doctor
kimi upgrade                   # alias: kimi update
kimi migrate                   # from legacy kimi-cli
```

## Models

Pass aliases with `-m`. Confirm with `kimi provider list`. Examples vary by install:

| Alias                                   | Notes                              |
| --------------------------------------- | ---------------------------------- |
| `kimi-code/k3`                        | K3 |
| `kimi-code/k3-256k`                   | K3, 256k context                   |
| `kimi-code/kimi-for-coding`           | K2.7 Coding                        |
| `kimi-code/kimi-for-coding-highspeed` | K2.7 highspeed                     |

Override per invocation; do not edit `config.toml` unless the user asks.

## Flag conflicts

- `-y` and `--auto` cannot be combined
- `-p` cannot be combined with `-y`, `--auto`, or `--plan`
- `--output-format` requires `-p`
- `--agent` / `--agent-file` cannot be combined with `-S` / `-c`

## Skills

`--skills-dir` replaces auto-discovered user/project skill dirs (repeatable).
From this repo's root, with a prompt already set in Bash:

```bash
kimi --skills-dir ./skills -p "$prompt"
```
