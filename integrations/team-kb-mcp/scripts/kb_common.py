"""Document schema and frontmatter parsing shared by kb_lint and kb_stage.

Frontmatter is restricted to single-line ``key: value`` pairs because that is
all gnosis-mcp's own parser understands; a YAML block list would be silently
truncated at index time.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

CATEGORIES = {
    "standards": {
        "id_prefix": "STD",
        "statuses": {"draft", "active", "deprecated"},
        "required": ["id", "title", "category", "status", "module", "versions", "owner", "updated"],
    },
    "requirements": {
        "id_prefix": "REQ",
        "statuses": {"draft", "approved", "implemented", "deprecated"},
        "required": ["id", "title", "category", "status", "module", "versions", "owner", "updated"],
    },
    "bugs": {
        "id_prefix": "BUG",
        "statuses": {"open", "fixed", "wontfix", "deprecated"},
        "required": ["id", "title", "category", "status", "module", "versions", "updated"],
    },
}

# Documents in these states are kept in git for history but never indexed.
EXCLUDED_STATUSES = {"deprecated"}

OPTIONAL_KEYS = {"tags", "fixed_in", "commit", "supersedes", "superseded_by", "audience"}

_FM_LINE_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$")
_ID_RE = re.compile(r"^(STD|REQ|BUG)-\d{3,6}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FENCE_RE = re.compile(r"^(```|~~~)")


@dataclass
class Doc:
    path: Path
    meta: dict[str, str]
    body: str
    raw_frontmatter: str


class FrontmatterError(ValueError):
    pass


def parse(path: Path) -> Doc:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise FrontmatterError("missing frontmatter (file must start with '---')")
    end = text.find("\n---", 3)
    if end == -1:
        raise FrontmatterError("unterminated frontmatter")
    block = text[4:end]
    body = text[end + 4 :].lstrip("\n")
    meta: dict[str, str] = {}
    for lineno, line in enumerate(block.splitlines(), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _FM_LINE_RE.match(line)
        if not m:
            raise FrontmatterError(
                f"line {lineno}: only single-line 'key: value' is supported, got {line!r}"
            )
        key, val = m.group(1), m.group(2).strip().strip("\"'")
        if key in meta:
            raise FrontmatterError(f"line {lineno}: duplicate key {key!r}")
        meta[key] = val
    return Doc(path=path, meta=meta, body=body, raw_frontmatter=block)


def validate(doc: Doc, expected_category: str | None = None) -> list[str]:
    errors: list[str] = []
    meta = doc.meta
    category = meta.get("category", "")
    if category not in CATEGORIES:
        return [f"category must be one of {sorted(CATEGORIES)}, got {category!r}"]
    if expected_category and category != expected_category:
        errors.append(f"category is {category!r} but this repo holds {expected_category!r}")
    spec = CATEGORIES[category]

    for key in spec["required"]:
        if not meta.get(key):
            errors.append(f"missing required field {key!r}")
    unknown = set(meta) - set(spec["required"]) - OPTIONAL_KEYS
    for key in sorted(unknown):
        errors.append(f"unknown field {key!r}")

    doc_id = meta.get("id", "")
    if doc_id:
        if not _ID_RE.match(doc_id) or not doc_id.startswith(spec["id_prefix"] + "-"):
            errors.append(f"id {doc_id!r} must look like {spec['id_prefix']}-0001")
        if not doc.path.stem.startswith(doc_id):
            errors.append(f"file name must start with the id {doc_id!r}")

    status = meta.get("status", "")
    if status and status not in spec["statuses"]:
        errors.append(f"status must be one of {sorted(spec['statuses'])}, got {status!r}")

    updated = meta.get("updated", "")
    if updated and not _DATE_RE.match(updated):
        errors.append(f"updated must be YYYY-MM-DD, got {updated!r}")

    if not re.search(r"^# \S", doc.body, re.MULTILINE):
        errors.append("body needs a '# ' title heading")
    return errors


def tag_line(meta: dict[str, str]) -> str:
    parts = [
        meta.get("id", "?"),
        f"状态: {meta.get('status', '?')}",
        f"适用版本: {meta.get('versions', '?')}",
        f"模块: {meta.get('module', '?')}",
    ]
    if meta.get("fixed_in"):
        parts.append(f"修复版本: {meta['fixed_in']}")
    if meta.get("superseded_by"):
        parts.append(f"已被替代: {meta['superseded_by']}")
    return "> " + " | ".join(parts)


def inject_tag_lines(body: str, line: str) -> str:
    """Put ``line`` under the H1 and every H2 so each indexed chunk carries it.

    gnosis-mcp chunks on H2 boundaries, so a header only at the top would leave
    every later section without its document id and status.
    """
    out: list[str] = []
    in_fence = False
    after_heading = False
    for raw in body.splitlines():
        if after_heading:
            out.append("")
            after_heading = False
            if not raw.strip():
                continue
        out.append(raw)
        if _FENCE_RE.match(raw.strip()):
            in_fence = not in_fence
            continue
        if not in_fence and (raw.startswith("# ") or raw.startswith("## ")):
            out.extend(["", line])
            after_heading = True
    return "\n".join(out).rstrip("\n") + "\n"


def iter_markdown(root: Path):
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if rel.parts[0] in {"templates", "_templates"} or p.name.upper() in {"README.MD", "CHANGELOG.MD"}:
            continue
        yield p
