#!/usr/bin/env python3
"""Run the golden queries against the live MCP endpoint, the same path Cursor uses.

Usage: kb_eval.py queries.toml [--url http://host:8000/mcp] [--k 3]
The bearer token is read from $KB_TOKEN. Exit 1 if Hit@K drops below --min-hit.

queries.toml:
    [[case]]
    query = "聚合组成员端口为什么会震荡"
    expect = "BUG-3301"          # document id that must appear in the top K
    category = "bugs"            # optional: pass the category filter
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tomllib
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def run(url: str, token: str | None, cases: list[dict], k: int) -> list[tuple[dict, list[str]]]:
    headers = {"Authorization": f"Bearer {token}"} if token else None
    results = []
    async with streamablehttp_client(url, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            for case in cases:
                args = {"query": case["query"], "limit": k}
                if case.get("category"):
                    args["category"] = case["category"]
                resp = await session.call_tool("search_docs", args)
                text = resp.content[0].text if resp.content else "[]"
                try:
                    paths = [item["file_path"] for item in json.loads(text)]
                except (json.JSONDecodeError, TypeError, KeyError):
                    paths = []
                results.append((case, paths))
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("queries", type=Path)
    ap.add_argument("--url", default=os.environ.get("KB_URL", "http://127.0.0.1:8000/mcp"))
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--min-hit", type=float, default=0.0, help="fail below this Hit@K (0-1)")
    args = ap.parse_args()

    cases = tomllib.loads(args.queries.read_text(encoding="utf-8")).get("case", [])
    if not cases:
        print("no [[case]] entries found")
        return 1

    results = asyncio.run(run(args.url, os.environ.get("KB_TOKEN"), cases, args.k))
    hit1 = hitk = 0
    for case, paths in results:
        ids = [Path(p).name for p in paths]
        rank = next((i for i, name in enumerate(ids) if name.startswith(case["expect"])), None)
        hit1 += rank == 0
        hitk += rank is not None
        mark = "OK  " if rank == 0 else (f"#{rank + 1}  " if rank is not None else "MISS")
        print(f"{mark} {case['query']}  ->  expect {case['expect']}, got {ids[:args.k]}")

    n = len(results)
    print(f"\n{n} cases  Hit@1 {hit1 / n:.0%}  Hit@{args.k} {hitk / n:.0%}")
    return 1 if hitk / n < args.min_hit else 0


if __name__ == "__main__":
    sys.exit(main())
