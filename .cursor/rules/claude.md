# Cursor rules for openpaper (Younes's fork target)

## Who is this for

This project is a [second-brain-extension](.brain/notes.md). Younes
operates the running app; the coworker (Claude or alternative LLM)
assists. Code in Cursor so the coworker has the right context to
help.

## Current state of the repo

After bootstrap, this tree is a git fork of `khoj-ai/openpaper` plus
local scaffold files:

- `.brain` symlink to the vault project page (not committed).
- `.cursor/rules/claude.md` (this file).
- `bootstrap.sh` (idempotent fork bootstrap; resolves upstream default branch).

If `.git/` is missing, run `./bootstrap.sh <github-username>` once from
this folder, then continue with `.brain/tasks/update-extension.md`.

If `.git/` exists, proceed as follows.

## Project context

Notes, tasks, and decisions live in `.brain/` (symlink to the second
brain vault). Read `.brain/notes.md` and the task files under
`.brain/tasks/` before making design choices. The "update" task at
`.brain/tasks/update-extension.md` is the entry point for the
architecture pass.

## Architecture rule: modular tool docs

How-to-use docs for this extension live here in the repo
(`HOW-TO-USE.md`, if a CLI surface exists), not inside the
second_brain vault. The second_brain reads these files when needed;
it never duplicates them as its own skill files.

The same modular convention applies to every other ai-tool and every
second-brain-extension. Those sibling repos are NOT in your read
scope (see Isolation rule below).

## Isolation rule (scope of reads, MUST follow)

This repo's coworker may read ONLY:

- Files inside this repo (`~/Documents/code/extensions/openpaper/`).
- Files inside `.brain/` (the symlink to this extension's project
  page in the vault).

Do NOT read sibling extensions or sibling ai-tools. Do NOT walk up
the parent directory to read `~/Documents/code/extensions/`'s
contents or `~/Documents/code/ai-tools/`'s contents. Do NOT read the
umbrella project pages (`projects/extensions/notes.md`,
`projects/ai-tools/notes.md`) unless an explicit task in
`.brain/tasks/` instructs you to.

If you need cross-extension context, the calling pattern is via the
sibling's CLI from a shell command, NOT via reading its source. A
task that requires that must spell it out.

To make this default safe, **open Cursor at this repo root**
(`~/Documents/code/extensions/openpaper/`), NEVER at the umbrella
`~/Documents/code/extensions/`.

## What to build

Read `.brain/tasks/update-extension.md` end to end. That task is the
spec for the architecture pass: BrainBackend abstraction, Coworker
abstraction, vault sync glue, citation checking, learning into
me/reviewing.md. All steps in that file are in scope, conditional on
`.git/` existing (see "Current state" above).

## Frozen dependencies

This extension ships with a committed lockfile. Every install
reproduces the exact environment from the lockfile. Bumping a
dependency requires regenerating the lockfile and committing both
the manifest AND the lockfile in the same change.

## When you finish a task

When you complete the work described in any task file under
`.brain/tasks/`:

1. Open the task file (e.g. `.brain/tasks/<slug>.md`).
2. Set `status: ✅ Done` in the front matter.
3. Set `resolved_at: <YYYY-MM-DD>` (today's date) in the front
   matter.
4. Update the `**Status:**` line in the body to match.

This is how the second_brain knows the task is done. It reads the
task file status, never inspects source code. Keep remaining tasks
as `🔜 Next up`.
