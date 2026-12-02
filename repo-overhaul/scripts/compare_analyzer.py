"""Compare two analyzer/linter outputs, ignoring file paths and positions.

Usage: python -I compare_analyzer.py before.txt after.txt

A restructure moves files, so the same issue appears under a new path. This
strips `path/to/file.ext:line:col` (and `path(line,col)`) locations, reduces
quoted paths inside messages (such as "Unused import: '../x.dart'") to the
bare file name, keeps severity, message and rule name, and compares the two
lists as multisets. Every line that names a severity counts, whether or not it
is indented (Flutter prints warnings unindented). Summary lines ("90 issues
found", "Analyzing ...") are ignored. Exits 0 when identical; otherwise prints
what appeared or disappeared and exits 1.
"""
import collections
import re
import sys

LOCATION = re.compile(
    r"(?:[A-Za-z]:)?[\w./\\-]+\.[A-Za-z0-9]+(?::\d+(?::\d+)?|\(\d+(?:,\d+)?\))")
QUOTED_PATH = re.compile(
    r"'(?:package:\w+/)?(?:[\w.-]+/)*([\w.-]+\.[A-Za-z0-9]+)'")
SUMMARY = re.compile(
    r"(issues? found|^\s*Analyzing\s|^\s*$|^\s*No issues found|^\s*✖"
    r"|^\s*\d+ (errors?|warnings?|problems?)\b)", re.I)
ISSUE = re.compile(r"\b(info|warning|error|hint|note)\b", re.I)


def norm(path):
    out = collections.Counter()
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip()
            if SUMMARY.search(line) or not ISSUE.search(line):
                continue
            line = QUOTED_PATH.sub(r"'\1'", line)
            line = LOCATION.sub("<loc>", line)
            out[re.sub(r"\s+", " ", line).strip()] += 1
    return out


def main():
    before, after = norm(sys.argv[1]), norm(sys.argv[2])
    gone, new = before - after, after - before
    print(f"before: {sum(before.values())} issues, after: {sum(after.values())} issues")
    if not gone and not new:
        print("IDENTICAL issue set (paths ignored)")
        return
    for title, c in (("Disappeared", gone), ("Appeared", new)):
        if c:
            print(f"\n{title}:")
            for k, n in c.items():
                print(f"  {n}x {k}")
    sys.exit(1)


if __name__ == "__main__":
    main()
