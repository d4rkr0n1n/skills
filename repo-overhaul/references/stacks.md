# Stack notes

Read only the section for the repository's stack.

## Flutter / Dart

- Install: `flutter pub get`. Analyze: `flutter analyze --no-fatal-infos --no-fatal-warnings > analyze.txt 2>&1`. Test: `flutter test`, a single file with `flutter test test/x_test.dart`, a single test with `--plain-name "<name>"`.
- Imports: canonical form is `package:<name>/<path under lib>`, where `<name>` is the `name:` in `pubspec.yaml`. `scripts/move_and_rewrite_imports.py` handles this directly. Use `--lang dart` for the import check.
- Files that tooling rewrites (put them on the restore list): `pubspec.lock` (a newer local SDK re-pins SDK-bound packages such as `meta`, `collection`, `vector_math`, `sky_engine`, `material_color_utilities`), `analysis_options.yaml` (newer SDKs add an `analyzer: exclude:` block), and `linux/flutter/generated_plugin*`, `macos/Flutter/GeneratedPluginRegistrant.swift`, `windows/flutter/generated_plugin*`.
- Common pre-existing errors on a newer SDK: `ElevatedButton.styleFrom(primary:)` (now `backgroundColor:`), and `TextTheme.headline6` / `bodyText1` / ... (now `titleLarge` / `bodyLarge` / ...). Record them; don't fix them unless asked.
- Common manifest mistakes: `flutter_lints` indented under `flutter_icons:` instead of `dev_dependencies:`. Template trap: `test/widget_test.dart` is the counter test and fails against any real app.
- Testability: anything that reaches `FirebaseFirestore.instance` or `FirebaseAuth.instance` in a field initializer throws without `Firebase.initializeApp()`. That includes most services, so test models, static data and pure widgets. Wrap widget tests in `Directionality` (or `MaterialApp` when nothing in the tree needs Firebase).
- Firebase projects: `firebase.json`, `.firebaserc` and `functions/package.json` scripts (`serve`, `deploy`, `logs`) supply the backend commands.

## Node / TypeScript

- Install: `npm ci` (or `pnpm install --frozen-lockfile`, `yarn --immutable`) so the lockfile is respected. Analyze: `npx tsc --noEmit` plus `npx eslint .`, if configured. Test: the `test` script in `package.json`. A single test depends on the runner, for example `npx vitest run path -t "<name>"` or `npx jest path -t "<name>"`.
- Moving files: prefer the language server's "move file, update imports" (ts-morph, or `npx ts-unused-exports` for checks). If path aliases exist (`tsconfig.json` `paths`), rewrite to the alias. Check with `--lang ts` (or `js`).
- Restore list candidates: lockfiles, when a plain `npm install` was used.

## Python

- Install: `uv sync`, `poetry install` or `pip install -e .[dev]`. Analyze: `ruff check .` and/or `mypy`, plus `python -m compileall -q <pkg>` as a syntax gate. Test: `pytest`, a single test with `pytest path::test_name` or `-k "<name>"`.
- Moving files: use absolute package imports. `rope` can move modules. Watch for string references (`importlib`, entry points in `pyproject.toml`, Django `INSTALLED_APPS`, Celery task names), because those are behavior. Check with `--lang python`.

## Go

- Analyze: `go vet ./...` and `go build ./...`. Test: `go test ./...`, a single test with `go test ./pkg -run '^TestName$'`.
- Moving packages changes import paths and possibly package names. Changing a package name is a code change, so keep package names unless the directory name requires otherwise. Check with `--lang go`.

## Other stacks

Find the stack's analyzer or compiler as the safety gate. Without one, the restructure can't be proven safe, so skip it and say so.
