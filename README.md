# Skills

A personal collection of [Agent Skills](https://docs.claude.com/en/docs/claude-code/skills) for Claude Code. Each skill is a self-contained folder with a `SKILL.md` (instructions plus YAML frontmatter) and, where needed, reference notes and helper scripts that the skill calls.

## Skills

| Skill | What it does | Arguments |
|---|---|---|
| [`repo-overhaul`](repo-overhaul/SKILL.md) | One-shot repository overhaul. Reorganizes source folders by feature with zero behavior change (verified by an import-only diff check and a before/after analyzer comparison), adds basic tests for code that runs without backend services, writes or refreshes `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` and `README.md`, restores lockfiles and generated files that tooling touched, and ends with a report. | `docs-only`, `no-restructure`, `no-tests`, `no-readme`, `layout=<description>` |

### repo-overhaul helper scripts

All are plain Python 3 using only the standard library, and are meant to be run with `python -I`.

| Script | Purpose |
|---|---|
| `scripts/move_and_rewrite_imports.py` | Moves Dart files with `git mv` according to a JSON old→new mapping and rewrites every internal import to the canonical `package:<name>/...` form. Supports `--dry-run`. |
| `scripts/check_imports_only.py` | Fails if any staged change in a source file touches something other than import lines. Languages: `dart`, `ts`, `js`, `python`, `go`, `kotlin`, `java`. |
| `scripts/compare_analyzer.py` | Compares two analyzer/linter outputs as multisets, ignoring file paths and positions, so moved files don't show up as new issues. |

Stack-specific commands (Flutter/Dart, Node/TypeScript, Python, Go) live in [`repo-overhaul/references/stacks.md`](repo-overhaul/references/stacks.md).

## Installation

Copy (or symlink) a skill folder into one of Claude Code's skill directories:

- **Personal, all projects:** `~/.claude/skills/<skill-name>/`
- **One project:** `<project>/.claude/skills/<skill-name>/`

```bash
git clone https://github.com/d4rkr0n1n/skills.git
cp -r skills/repo-overhaul ~/.claude/skills/
```

Claude picks the skill up automatically when a request matches its `description`, or you can invoke it directly, for example `/repo-overhaul no-tests`.

## Repository structure

```
.
├── LICENSE
└── <skill-name>/
    ├── SKILL.md        # frontmatter (name, description) + instructions
    ├── references/     # optional: docs the skill reads on demand
    └── scripts/        # optional: helper scripts the skill runs
```

## License

Released into the public domain under [The Unlicense](LICENSE).
