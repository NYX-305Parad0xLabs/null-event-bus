from __future__ import annotations

import re
import sys
from pathlib import Path

PATTERNS = [
    (re.compile(r"C:\\Users\\"), "Windows user-specific path"),
    (re.compile(r"/Users/[^/]+"), "macOS user-specific path"),
    (re.compile(r"/home/[^/]+"), "Linux user-specific path"),
]
IGNORED_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "env"}
SKIP_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".db", ".sqlite", ".zip", ".woff", ".woff2"}


def should_scan(path: Path) -> bool:
    if not path.is_file():
        return False
    if any(part in IGNORED_DIRS for part in path.parts):
        return False
    if path.suffix.lower() in SKIP_EXTENSIONS:
        return False
    return True


def main() -> None:
    root = Path(".")
    violations: list[str] = []
    for candidate in root.rglob("*"):
        if not should_scan(candidate):
            continue
        try:
            text = candidate.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            try:
                text = candidate.read_text(encoding="latin-1")
            except UnicodeDecodeError:
                continue
        for pattern, reason in PATTERNS:
            if pattern.search(text):
                violations.append(f"{candidate}: contains {reason} pattern {pattern.pattern}")
    if violations:
        print("Machine-specific path patterns detected:")
        for message in violations:
            print("-", message)
        sys.exit(1)


if __name__ == "__main__":
    main()
