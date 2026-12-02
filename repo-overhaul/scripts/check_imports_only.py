"""Fail if staged changes to source files touch anything but import lines.

Usage: python -I check_imports_only.py --lang dart [--paths lib] [--unstaged]

Reads `git diff --cached -M` (or the working tree with --unstaged) for the
given paths, using rename detection so a moved file only shows its edited
lines. Every added or removed line must match the language's import pattern
(blank lines are allowed). Prints any other changed line and exits 1.
"""
import argparse
import re
import subprocess
import sys

PATTERNS = {
    "dart": r"^\s*(import|export|part)\s+['\"]",
    "ts": r"^\s*(import\s|export\s+(\*|\{[^}]*\})\s+from\s|}\s*from\s+['\"])",
    "js": r"^\s*(import\s|export\s+(\*|\{[^}]*\})\s+from\s|}\s*from\s+['\"]|(const|let|var)\s+.*=\s*require\()",
    "python": r"^\s*(import\s|from\s+\S+\s+import\s)",
    "go": r"^\s*(import\s|\"[^\"]+\"$|[a-zA-Z_]+\s+\"[^\"]+\"$|\)$|import \($)",
    "kotlin": r"^\s*(import|package)\s",
    "java": r"^\s*(import|package)\s",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True, choices=sorted(PATTERNS))
    ap.add_argument("--paths", nargs="*", default=[])
    ap.add_argument("--unstaged", action="store_true")
    a = ap.parse_args()

    cmd = ["git", "diff", "-M", "--unified=0"]
    if not a.unstaged:
        cmd.append("--cached")
    if a.paths:
        cmd += ["--", *a.paths]
    diff = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout

    ok = re.compile(PATTERNS[a.lang])
    bad, changed, current = [], 0, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else line[4:]
            continue
        if line.startswith("--- ") or not line[:1] in "+-":
            continue
        body = line[1:]
        changed += 1
        if body.strip() and not ok.search(body):
            bad.append(f"{current}: {line}")

    if bad:
        print("Non-import changes found:")
        print("\n".join(bad[:200]))
        sys.exit(1)
    print(f"OK: {changed} changed lines, all import lines")


if __name__ == "__main__":
    main()
