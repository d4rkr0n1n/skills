---
name: repo-overhaul
description: One-shot repository overhaul. Analyzes a codebase, then reorganizes the source folders by feature with zero behavior change (only imports change, and analyzer output is compared before and after), adds basic tests for code that runs without backend services, and writes or refreshes CLAUDE.md, AGENTS.md, GEMINI.md and README.md to match the new layout. It also restores the lockfiles and generated files that tooling touched, and ends with an actionable report. Use this skill whenever the user asks for several of these together, for example "set this repo up properly", "clean up the folder structure and add tests", "init + agents files + readme", "make this project agent-ready", "restructure without changing behavior", or "do everything we did last time on this repo", even if they don't name every step. The user can pass arguments to skip or limit steps (for example `docs-only`, `no-restructure`, `no-tests`).
---

# Repo overhaul

This takes a repository from "works, but nobody knows how" to a clean, documented, tested state, and changes no runtime behavior. Behavior safety is the whole point. Every step below is designed so that the final diff can be reviewed mechanically: file moves, import lines, new test files, and docs. Nothing else.

## Arguments

The user may pass options after the skill name. Read them loosely:
- `docs-only`: skip the restructure and the tests (steps 3 and 4).
- `no-restructure`, `no-tests`, `no-readme`: skip that one step.
- `layout=<description>`: use the user's target layout instead of proposing one.
- Anything else is extra guidance. Follow it.

With no arguments, run every step.

## Ground rules (why the result can be trusted)

- **No behavior change.** Inside source files, the restructure may change only import, export and part lines. Don't fix bugs, rename symbols, or "tidy" code along the way, even obvious things. Write them down for the report instead. The reviewer must be able to check that the diff contains only imports. A single unrelated edit destroys that guarantee.
- **Pre-existing failures stay as they are.** If the analyzer or the build already reports errors (often because the local SDK is newer than the project's lockfile), record them as the baseline. Success means "the same issues before and after", not "zero issues".
- **Don't commit.** Stage the work and leave committing to the user, unless they asked for a commit.
- **Secrets.** If you find hardcoded credentials, never print their values: redact them in any command output you produce (for example with `sed 's/=.*/= <redacted>/'`). Name the files in the report. Keep them out of the README. In the agent docs, add a rule against copying them.
- **Verify claims.** Every statement in the docs must come from code you read. In earlier runs, a README claim of "address from device location at checkout" turned out to be registration, not checkout. Grep before you write a feature bullet.

## Step 0: Preflight

1. Run `git status --short` and `git branch --show-current`. If the working tree is dirty, stop and ask: a clean starting point is what makes the final diff reviewable. If the current branch is the default branch, create a working branch (for example `repo-overhaul`) before you change anything.
2. Work out the stack from its manifest files (`pubspec.yaml`, `package.json`, `pyproject.toml`, `go.mod`, `build.gradle`, and so on). Then read `references/stacks.md` for that stack's install, analyze and test commands, its import style, and the files its tooling regenerates.
3. Check that the toolchain exists (for example `flutter --version` or `node -v`). If it's missing, say so. You can still do the docs, but the restructure needs an analyzer to prove it is safe. Without one, skip the restructure and explain why.

## Step 1: Survey

Read enough to understand the big picture. Don't read every file.
- Run `git ls-files` and read the README, the manifests, the CI config, and any existing agent docs: `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursor/rules/`, `.cursorrules`, `.github/copilot-instructions.md`. Keep the important parts of all of them.
- Read the entry point, routing and navigation, state management, the services and data layer, and the backend code (for example `functions/`).
- Map internal imports. Grep the import lines, not whole files. This dependency graph drives both the restructure and the choice of which code can be tested.
- Note what the data model implies (collections, tables, endpoints), how external services are wired (payments, auth, push notifications), and any gotchas: duplicate class names, unused files, mis-indented manifest entries, template tests that always fail.
- If you find an OpenAI Codex config (`~/.codex/config.toml` or `./.codex/`) or a Gemini CLI config (`~/.gemini/settings.json`, `./.gemini/`, or an existing `GEMINI.md` with real content), don't read it. Tell the user to reply `/import` (or to run `claude import` in a terminal) to bring it in.

## Step 2: Baseline

1. Install dependencies with the stack's command.
2. Run `git status --short` straight away. Every file the install changed (lockfiles, analyzer config, generated plugin registrants) goes on a **restore list**. Diff any lockfile changes to see whether app dependencies moved or only SDK-pinned packages did, and include that in the report.
3. Run the analyzer and the test suite. Save the output to `$CLAUDE_JOB_DIR/tmp` or another scratch folder outside the repo, not inside it: `analyze_before.txt` and `test_before.txt`. Note pre-existing errors and failing tests.

## Step 3: Restructure by feature (skip with `no-restructure` or `docs-only`)

1. **Propose a layout**, unless the user gave one. The default shape:
   - `app/`: entry wiring, the route table, the splash screen
   - `core/`: constants, config, utils, shared widgets
   - `data/models/`, `data/services/`: models and backend access
   - `providers/` (or the stack's state folder)
   - `features/<area>/`: the screens and widgets for one area, such as auth, home, cart, orders, search
   Keep file names and class names as they are. Rename a file only when it breaks the language's file-naming lint (for example `tokenModel.dart` → `token_model.dart`). Move unused or duplicate files; don't delete them. Deleting is a behavior decision for the user.
2. **Write the mapping** as JSON from old path to new path, covering every source file except the entry point.
3. **Apply it with the bundled script**, which uses `git mv` and rewrites every internal import to the canonical absolute form:
   ```
   python -I <skill-dir>/scripts/move_and_rewrite_imports.py --root . --src lib --package <name> --mapping mapping.json
   ```
   The script works on Dart directly. For other stacks, see `references/stacks.md`. Prefer the language's own refactoring tool, or adapt the script's resolver.
4. **Prove nothing else changed:**
   - `git add -A <src>` and then `python -I <skill-dir>/scripts/check_imports_only.py --lang <lang>`. It fails if any changed line in a source file is not an import line.
   - Run the analyzer again and save the output as `analyze_after.txt`, then run `python -I <skill-dir>/scripts/compare_analyzer.py analyze_before.txt analyze_after.txt`. The issue set must be identical once file paths are ignored. If it isn't, fix the imports until it is. Don't change code to get there.
5. Also update every place that hardcodes source paths: test imports, build configs, codegen configs, docs.

## Step 4: Basic tests (skip with `no-tests` or `docs-only`)

The goal is a small, honest, green test suite. It is not a coverage number.
1. **Choose testable targets from the import graph**: code whose imports (followed transitively) reach no backend SDK that runs at construction (Firebase, a database client, a payment SDK) and no file with pre-existing compile errors. Typical targets are models (round-trips through JSON or maps), static data (sanity checks: non-empty fields, valid URLs, invariants such as "partner is set exactly when collaborated"), pure helpers, and simple widgets or components (rendering and animation start and end states).
2. Lay out the test folders the same way as the source folders (`test/data/models/user_test.dart` for `lib/data/models/user.dart`).
3. Remove template tests that can never pass (for example Flutter's default counter test) and say so in the report. Leave real tests that fail, and report them.
4. Assert the current behavior, even when it looks odd. Pinning a bug as "correct" is wrong too, so if something looks broken, leave it untested and mention it in the report.
5. Don't add dependencies (mocking libraries, fake backends) without asking: they change the lockfile. Run the suite until it is green.

## Step 5: Docs

Write these after the restructure, so that every path in them is final.

**CLAUDE.md.** Start the file with exactly this text:
```
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.
```
Then include:
- **Project**: one paragraph covering the stack, the platforms, and the external services.
- **Commands**: install, run, analyze, test, running a single test file and a single test by name, plus backend or functions commands. Take them from the manifests and scripts; don't make them up.
- **Testing and tooling notes**: what the tests cover and why, pre-existing analyzer errors, manifest mistakes, and which files tool installs rewrite (with the restore command).
- **Architecture**: the big picture that needs several files to understand: the layout, startup and navigation, auth, state, the data model, payments, notifications, static content, and gotchas (duplicate class names, which one is used).
- **Secrets**: where the credentials live, and the rule not to copy them.
Leave out generic advice ("write tests", "handle errors"), complete file lists, and invented sections. If CLAUDE.md already exists, improve it instead of rewriting it, and say what changed.

**AGENTS.md.** The same body as CLAUDE.md, with the header `# AGENTS.md` and a line saying it is guidance for AI coding agents (Codex, Gemini CLI, Cursor, and others). Keep a blank line after the intro line. Afterwards, check the bodies match with `diff <(tail -n +5 CLAUDE.md) <(tail -n +5 AGENTS.md)`.

**GEMINI.md.** A short header, a note to edit AGENTS.md rather than this file, and the line `@./AGENTS.md` (Gemini CLI's import syntax).

**README.md.** Rewrite template READMEs completely. For real READMEs, keep the author's content and fill in the gaps. Sections: an overview paragraph, features (each one verified in the code), a tech stack table, getting started (prerequisites, run, lint and test, backend), a backend functions table (name, trigger, purpose), the project structure (folder level only, matching the new layout), the data model, and resources. Don't advertise secrets or security problems in the README, especially when the remote is public (`git remote -v`).

## Step 6: Clean up and verify

1. Restore everything on the restore list: `git checkout -- <files>`. The exception is when upgrading the toolchain was the actual request.
2. Stage the work, then run the analyzer comparison and the test suite one last time.
3. `git diff --cached -M --stat` should show only renames, import-line edits, new tests, and docs.

## Report

End with this structure. Keep it short and concrete:

```
## Done
- Restructure: <N> files moved into <top-level folders>; import-only diff verified (<+X/-X> lines); analyzer issues identical before/after (<count>, including <k> pre-existing errors).
- Tests: <N> tests in <files>, all passing. Covered: <areas>. Removed: <template tests>.
- Docs: CLAUDE.md, AGENTS.md (in sync), GEMINI.md (imports AGENTS.md), README.md.
- Restored tool-modified files: <list>.

## Needs your attention
- <secrets found, by file, never values>
- <pre-existing errors and their one-line fixes, not applied>
- <manifest or tooling problems, unused or duplicate files>

## Next
- Review: git diff --cached -M --stat
- Commit: git commit -m "Restructure by feature, add basic tests, add agent docs"
- Optional: <for example, make CLAUDE.md import @AGENTS.md; fix the pre-existing errors so screens can be tested>
```

If you skipped a step, say which one and why. If something failed, show the output; don't call it done.
