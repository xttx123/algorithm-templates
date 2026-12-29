"""Find C++ template paths offline. Does not open or execute C++ files."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]


def entries():
    text = (ROOT / "INDEX.md").read_text(encoding="utf-8")
    return [unquote(url) for url in re.findall(r"^- \[[^\n]+?\]\(([^)\n]+)\)$", text, re.M)]


def check(index, files):
    listed = Counter(index)
    actual = set(files)
    return {
        "files": len(actual),
        "missing_from_index": sorted(actual - listed.keys()),
        "stale_links": sorted(listed.keys() - actual),
        "duplicate_links": sorted(p for p, count in listed.items() if count > 1),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*", help="case-insensitive substrings, matched together")
    parser.add_argument("--check", action="store_true", help="compare the whole index to local *.cpp paths")
    args = parser.parse_args()
    paths = entries()
    if args.check:
        if args.terms:
            parser.error("--check takes no search terms")
        files = (p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.cpp")
                 if p.is_file() and not p.is_symlink() and ".git" not in p.parts)
        report = check(paths, files)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return int(not paths or any(report[k] for k in ("missing_from_index", "stale_links", "duplicate_links")))
    terms = [term.casefold() for term in args.terms]
    found = [p for p in paths if all(term in p.casefold() for term in terms)]
    print(json.dumps({"count": len(found), "paths": found}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
