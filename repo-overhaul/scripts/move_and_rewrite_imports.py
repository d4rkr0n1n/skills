"""Move source files with `git mv` and rewrite internal imports (Dart).

Usage:
  python -I move_and_rewrite_imports.py --root . --src lib --package orchids \
      --mapping mapping.json [--dry-run]

mapping.json maps old paths to new paths, both relative to --src:
  {"constants.dart": "core/constants.dart", "auth/login.dart": "features/auth/login.dart"}

Every .dart file under --src must be either in the mapping or listed in
--keep (default: main.dart), so that nothing is moved by accident or skipped.
Each internal import (relative, or package:<package>/) is resolved against the
file's OLD location, mapped to its new path, and rewritten as
package:<package>/<new path>. External imports are left alone. Only the quoted
URI of an import, export or part line changes; nothing else in any file does.
The script also rewrites package:<package>/ imports in --extra-dirs (default:
test), since tests import moved files.
"""
import argparse
import json
import os
import posixpath
import re
import subprocess
import sys

IMPORT_RE = re.compile(r"""^(\s*(?:import|export|part)\s+)(['"])([^'"]+)\2""", re.M)


def dart_files(base):
    out = set()
    for d, _, files in os.walk(base):
        for f in files:
            if f.endswith(".dart"):
                out.add(os.path.relpath(os.path.join(d, f), base).replace("\\", "/"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--src", default="lib")
    ap.add_argument("--package", required=True)
    ap.add_argument("--mapping", required=True)
    ap.add_argument("--keep", nargs="*", default=["main.dart"])
    ap.add_argument("--extra-dirs", nargs="*", default=["test"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    root = os.path.abspath(a.root)
    src = os.path.join(root, a.src)
    prefix = f"package:{a.package}/"
    with open(a.mapping, encoding="utf-8") as fh:
        moves = json.load(fh)

    current = dart_files(src)
    unmapped = current - set(moves) - set(a.keep)
    missing = set(moves) - current
    clashes = {v for v in moves.values() if list(moves.values()).count(v) > 1}
    if unmapped or missing or clashes:
        sys.exit(f"mapping problem: unmapped={sorted(unmapped)} "
                 f"missing={sorted(missing)} duplicate_targets={sorted(clashes)}")

    def resolve(old_file, uri):
        if uri.startswith(prefix):
            return uri[len(prefix):]
        if ":" in uri:
            return None  # dart:, other packages
        joined = posixpath.normpath(posixpath.join(posixpath.dirname(old_file), uri))
        # Clamp at the source root, the way over-deep ../ paths resolved before.
        return "/".join(p for p in joined.split("/") if p not in ("..", "."))

    def rewrite(old_file, text, relative_ok):
        def repl(m):
            uri = m.group(3)
            if not relative_ok and not uri.startswith(prefix):
                return m.group(0)
            target = resolve(old_file, uri)
            if target is None:
                return m.group(0)
            if target not in current:
                sys.exit(f"{old_file}: import {uri!r} -> {target!r} not found")
            new = moves.get(target, target)
            return f"{m.group(1)}{m.group(2)}{prefix}{new}{m.group(2)}"
        return IMPORT_RE.sub(repl, text)

    rewritten = {}
    for old in sorted(current):
        with open(os.path.join(src, old), encoding="utf-8", newline="") as fh:
            rewritten[old] = rewrite(old, fh.read(), relative_ok=True)

    extra = {}
    for d in a.extra_dirs:
        base = os.path.join(root, d)
        if os.path.isdir(base):
            for rel in dart_files(base):
                p = os.path.join(base, rel)
                with open(p, encoding="utf-8", newline="") as fh:
                    text = fh.read()
                new = rewrite("", text, relative_ok=False)
                if new != text:
                    extra[p] = new

    if a.dry_run:
        for old, new in sorted(moves.items()):
            print(f"{a.src}/{old} -> {a.src}/{new}")
        print(f"{len(moves)} moves, {len(extra)} extra files with import updates")
        return

    for old, new in moves.items():
        os.makedirs(os.path.dirname(os.path.join(src, new)) or src, exist_ok=True)
        subprocess.run(["git", "mv", f"{a.src}/{old}", f"{a.src}/{new}"],
                       cwd=root, check=True)
    for old, text in rewritten.items():
        with open(os.path.join(src, moves.get(old, old)), "w",
                  encoding="utf-8", newline="") as fh:
            fh.write(text)
    for p, text in extra.items():
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    for d, _, _ in sorted(os.walk(src), key=lambda t: -len(t[0])):
        if d != src and not os.listdir(d):
            os.rmdir(d)
    print(f"moved {len(moves)} files; updated imports in {len(extra)} extra files")


if __name__ == "__main__":
    main()
