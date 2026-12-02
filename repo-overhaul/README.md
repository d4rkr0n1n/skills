# repo-overhaul

A Claude Code skill that takes a repository from "works, but nobody knows how" to a clean, documented, tested state **without changing any runtime behavior**.

In one run it:

1. Reorganizes the source folders by feature (only files move and import lines change).
2. Proves the restructure is safe: the staged diff contains only import lines, and the analyzer reports the same set of issues before and after.
3. Adds a small, green test suite for code that runs without backend services (models, static data, pure helpers, simple widgets).
4. Writes or refreshes `CLAUDE.md`, `AGENTS.md` (same body), `GEMINI.md` (imports `AGENTS.md`) and `README.md`.
5. Restores lockfiles and generated files that tooling rewrote.
6. Ends with a short report: what was done, what needs your attention (secrets by file name, pre-existing errors, manifest problems), and what to do next.

It stages the work but does not commit it unless you ask.

## Usage

Install the folder as a skill (see below), then either describe what you want, for example "set this repo up properly" or "clean up the folder structure and add tests", or invoke it directly:

```
/repo-overhaul
/repo-overhaul docs-only
/repo-overhaul no-tests
/repo-overhaul layout=features grouped under lib/src/features
```

| Argument | Effect |
|---|---|
| *(none)* | Run every step |
| `docs-only` | Skip the restructure and the tests |
| `no-restructure` | Skip the restructure |
| `no-tests` | Skip writing tests |
| `no-readme` | Skip the README |
| `layout=<description>` | Use your target layout instead of the proposed one |

Anything else you pass is treated as extra guidance.

### Requirements

- A git repository with a **clean working tree**. If you run it on the default branch, the skill creates a working branch first.
- The project's toolchain (for example `flutter`, `node`, `python`, `go`). Without an analyzer the restructure can't be proven safe, so it is skipped and only docs (and possibly tests) are produced.
- Python 3 for the helper scripts (standard library only).

## Supported stacks

| Stack | Restructure | Notes |
|---|---|---|
| Flutter / Dart | Fully scripted with `move_and_rewrite_imports.py` | Best supported; includes known SDK and manifest pitfalls |
| Node / TypeScript | Via the language server or ts-morph | Respects `tsconfig.json` path aliases |
| Python | Via `rope` or manual moves | Watches for string references (entry points, `INSTALLED_APPS`, Celery task names) |
| Go | Manual moves | Keeps package names unchanged |
| Other | Only if the stack has an analyzer or compiler to verify against | Otherwise the restructure is skipped |

Per-stack install, analyze and test commands, and the files each stack's tooling regenerates, are in [`references/stacks.md`](references/stacks.md).

## Helper scripts

All live in `scripts/` and are run with `python -I` (isolated mode). They can also be used on their own.

### `move_and_rewrite_imports.py` (Dart)

Moves files with `git mv` according to a JSON mapping and rewrites every internal import (relative or `package:<name>/`) to the canonical `package:<name>/<new path>` form. External imports are left alone.

```bash
python -I scripts/move_and_rewrite_imports.py --root . --src lib --package my_app \
    --mapping mapping.json [--keep main.dart] [--extra-dirs test] [--dry-run]
```

`mapping.json` maps old paths to new paths, both relative to `--src`:

```json
{"constants.dart": "core/constants.dart", "auth/login.dart": "features/auth/login.dart"}
```

Every `.dart` file under `--src` must be in the mapping or in `--keep`, no two files may map to the same target, and every internal import must resolve; otherwise it aborts before touching anything. It also updates `package:` imports in `--extra-dirs` (default `test`) and removes directories left empty.

### `check_imports_only.py`

Fails (exit 1) if any changed line in the staged diff is not an import line. Uses rename detection, so moved files only show their edited lines.

```bash
python -I scripts/check_imports_only.py --lang dart [--paths lib] [--unstaged]
```

Languages: `dart`, `ts`, `js`, `python`, `go`, `kotlin`, `java`.

### `compare_analyzer.py`

Compares two analyzer or linter outputs as multisets of issues, ignoring file paths and line/column positions, so a moved file doesn't count as a new issue. Exits 0 if identical; otherwise prints what appeared or disappeared and exits 1.

```bash
python -I scripts/compare_analyzer.py analyze_before.txt analyze_after.txt
```

## Files

```
repo-overhaul/
├── SKILL.md              # the skill: frontmatter + step-by-step instructions
├── README.md             # this file
├── references/
│   └── stacks.md         # per-stack commands, import styles, gotchas
└── scripts/
    ├── move_and_rewrite_imports.py
    ├── check_imports_only.py
    └── compare_analyzer.py
```

## Installation

Copy or symlink this folder into `~/.claude/skills/repo-overhaul/` (all projects) or `<project>/.claude/skills/repo-overhaul/` (one project).
