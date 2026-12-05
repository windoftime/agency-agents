#!/usr/bin/env python3
"""Validate every document in a knowledge repo. Exit 1 on any error.

Usage: kb_lint.py <repo_root> --category standards|requirements|bugs
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_common  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path)
    ap.add_argument("--category", choices=sorted(kb_common.CATEGORIES), required=True)
    args = ap.parse_args()

    seen_ids: dict[str, Path] = {}
    failures = 0
    count = 0
    for path in kb_common.iter_markdown(args.root):
        count += 1
        rel = path.relative_to(args.root)
        try:
            doc = kb_common.parse(path)
        except (kb_common.FrontmatterError, UnicodeDecodeError) as exc:
            print(f"{rel}: {exc}")
            failures += 1
            continue
        errors = kb_common.validate(doc, args.category)
        doc_id = doc.meta.get("id")
        if doc_id:
            if doc_id in seen_ids:
                errors.append(f"id {doc_id!r} already used by {seen_ids[doc_id]}")
            else:
                seen_ids[doc_id] = rel
        for err in errors:
            print(f"{rel}: {err}")
        failures += bool(errors)

    print(f"checked {count} document(s), {failures} with errors")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
