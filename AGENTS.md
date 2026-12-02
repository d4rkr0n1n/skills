# AGENTS.md

This file provides guidance to AI coding agents (Codex, Gemini CLI, Cursor, and others) when working with code in this repository.

## Project

A collection of Claude Code Agent Skills. There is no application, build system or package manifest: each top-level folder (other than `.git`) is one skill. Currently the only skill is `repo-overhaul`. The repo is public on GitHub (`d4rkr0n1n/skills`) under the Unlicense.

## Skill layout

```
<skill-name>/
├── SKILL.md        # required: YAML frontmatter + instructions
├── references/     # optional: loaded on demand by SKILL.md ("read references/x.md")
└── scripts/        # optional: helpers SKILL.md tells Claude to run
```

- The folder name must match the `name:` field in `SKILL.md` frontmatter.
- The `description:` field is what triggers the skill, so it must say both what the skill does and when to use it (with example user phrasings). Changing it changes when the skill fires.
- `SKILL.md` refers to bundled files by relative path or as `<skill-dir>/scripts/...`. If you rename or move a script or reference, update every mention in `SKILL.md` (and `references/`).
- Keep `SKILL.md` focused on the workflow; put per-stack or bulky detail in `references/` so it is read only when needed (as `repo-overhaul/references/stacks.md` does with "Read only the section for the repository's stack").

## repo-overhaul specifics

- Scripts are standard-library-only Python 3 and are invoked with `python -I` (isolated mode). Don't add third-party dependencies.
- The skill's core promise is "no behavior change", enforced by `check_imports_only.py` (staged diff must touch only import lines) and `compare_analyzer.py` (analyzer issue sets must match, ignoring paths). When editing these, keep them strict: a false pass defeats the skill.
- `move_and_rewrite_imports.py` only handles Dart directly. Other stacks are described in `references/stacks.md`. Adding a language to `check_imports_only.py` means adding an entry to `PATTERNS` and keeping `references/stacks.md` in step.
- `SKILL.md` contains lessons from earlier runs (e.g. verifying README feature claims). Preserve them when editing.

## Commands

There is no test suite. To sanity-check script changes:

```bash
python -I repo-overhaul/scripts/check_imports_only.py --help
python -I repo-overhaul/scripts/move_and_rewrite_imports.py --help
python -m py_compile repo-overhaul/scripts/*.py
```

To try a skill locally, copy or symlink its folder into `~/.claude/skills/` (or a project's `.claude/skills/`) and invoke it, e.g. `/repo-overhaul docs-only`.

## When adding a skill

Add a row to the Skills table in `README.md` (name linked to its `SKILL.md`, what it does, arguments) and, if it has scripts, a short table of them.

## Agent docs

`CLAUDE.md` and `AGENTS.md` share the same body (everything after the four-line header); `GEMINI.md` just imports `AGENTS.md`. When you change one, apply the same change to the other and check with `diff <(tail -n +5 CLAUDE.md) <(tail -n +5 AGENTS.md)`.
