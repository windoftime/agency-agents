#!/usr/bin/env python3
"""Build the tree gnosis-mcp indexes from the checked-out knowledge repos.

- drops documents whose status is in EXCLUDED_STATUSES (e.g. deprecated)
- skips documents that fail validation instead of failing the whole sync
- writes an "id | status | versions | module" line under the H1 and every H2
  so each search hit shows which document it came from and whether it is current
- removes staged files whose source is gone, so ``ingest --prune`` drops them

Usage: kb_stage.py --dest DIR --repo NAME=CATEGORY=PATH [--repo ...]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_common  # noqa: E402

_HTML_COMMENT_RE = re.compile(r"<!--.*?-->\n?", re.DOTALL)

def stage_repo(name: str, category: str, src: Path, dest: Path) -> tuple[set[Path], dict[str, int]]:
    written: set[Path] = set()
    stats = {"indexed": 0, "excluded": 0, "invalid": 0}
    for path in kb_common.iter_markdown(src):
        rel = path.relative_to(src)
        try:
            doc = kb_common.parse(path)
            errors = kb_common.validate(doc, category)
        except (kb_common.FrontmatterError, UnicodeDecodeError) as exc:
            errors = [str(exc)]
        if errors:
            stats["invalid"] += 1
            print(f"skip {name}/{rel}: {'; '.join(errors)}", file=sys.stderr)
            continue
        if doc.meta["status"] in kb_common.EXCLUDED_STATUSES:
            stats["excluded"] += 1
            continue

        out = dest / category / name / rel
        body = _HTML_COMMENT_RE.sub("", doc.body).lstrip("\n")
        content = (
            "---\n"
            + doc.raw_frontmatter.rstrip("\n")
            + f"\nsource_repo: {name}\n---\n\n"
            + kb_common.inject_tag_lines(body, kb_common.tag_line(doc.meta))
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        if not out.exists() or out.read_text(encoding="utf-8") != content:
            out.write_text(content, encoding="utf-8")
        written.add(out)
        stats["indexed"] += 1
    return written, stats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", type=Path, required=True)
    ap.add_argument("--repo", action="append", default=[], metavar="NAME=CATEGORY=PATH")
    args = ap.parse_args()

    args.dest.mkdir(parents=True, exist_ok=True)
    keep: set[Path] = set()
    for spec in args.repo:
        try:
            name, category, src = spec.split("=", 2)
        except ValueError:
            ap.error(f"bad --repo {spec!r}, expected NAME=CATEGORY=PATH")
        if category not in kb_common.CATEGORIES:
            ap.error(f"unknown category {category!r} in --repo {spec!r}")
        written, stats = stage_repo(name, category, Path(src), args.dest)
        keep |= written
        print(f"{name} ({category}): {stats['indexed']} indexed, "
              f"{stats['excluded']} excluded by status, {stats['invalid']} invalid")

    for path in sorted(args.dest.rglob("*.md")):
        if path not in keep:
            path.unlink()
    for d in sorted((p for p in args.dest.rglob("*") if p.is_dir()), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    return 0


if __name__ == "__main__":
    sys.exit(main())
