---
name: kb-route
description: >-
  Locate the user's Obsidian vault (知识库 / 笔记库) for lookups, note capture,
  and questions about local conventions or write approval. Skip this skill
  for general Obsidian formatting and CLI questions.
metadata:
  short-description: Route work to the Obsidian knowledge base
---
# Obsidian Knowledge Base Route

Use this skill as the location and policy entry point for the user's Obsidian knowledge base.

## Vault Location

- WSL path: `/mnt/d/notes/obsidian`
- Windows path: `D:\Notes\obsidian`

Use whichever path is native to your execution environment (WSL agents use the WSL path,
Windows-native agents use the Windows path). Both refer to the same vault. Do not assume that
the current project directory is the vault.

## Before Vault Work

Before searching, interpreting, or changing vault content, read `AGENTS.md` at the vault root.
It contains the vault-specific structure, conventions, and operating rules. If that file is missing
or cannot be read, tell the user before making vault-specific assumptions or edits.

## Use Existing Obsidian Skills

Load and follow the relevant installed Obsidian skill in addition to this route skill:

- `obsidian-cli` for searching, reading, creating, appending, or otherwise managing notes through
  the Obsidian CLI (including its requirement that Obsidian be running);
- `obsidian-markdown` for Obsidian-flavored Markdown, wikilinks, embeds, callouts, and properties;
- `obsidian-bases` for `.base` files; and
- `json-canvas` for `.canvas` files.

If a relevant skill is missing, use the vault's conventions and available tools for work
you can verify. Flag any operation you cannot complete reliably.

If Obsidian is not running, do not treat the CLI as available. Read and search the vault on its
filesystem path (native to your environment), or ask the user to open Obsidian when a CLI-only
operation is required.

## Reusable Knowledge and Writes

- **Lookup or review** ("帮我查一下知识库"): read only.
- **Explicit write** ("把这次结论记到知识库"): the request authorizes that write.
  Follow `AGENTS.md` and the relevant format conventions without asking for confirmation again.
  If the request and vault conventions leave the target or scope ambiguous, clarify only that point.
- **Agent suggestion**: explain what is worth saving and propose a note or path.
  Wait for the user's approval before writing.

Keep temporary notes, drafts, and task-specific output outside the vault unless requested.
Do not copy vault notes into the current project.
