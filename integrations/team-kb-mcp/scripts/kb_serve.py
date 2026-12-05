#!/usr/bin/env python3
"""Start gnosis-mcp with tool output that keeps Chinese text unescaped.

gnosis-mcp serialises tool results with ``json.dumps``' default
``ensure_ascii=True``, so every CJK character reaches the model as a six-byte
``\\uXXXX`` escape, several times the tokens of the character itself.
Accepts the same arguments as ``gnosis-mcp``.
"""

import json
import sys
import types

import gnosis_mcp.server
from gnosis_mcp.cli import main


def _dumps(obj, **kwargs):
    kwargs["ensure_ascii"] = False
    return json.dumps(obj, **kwargs)


gnosis_mcp.server.json = types.SimpleNamespace(**{**vars(json), "dumps": _dumps})

if __name__ == "__main__":
    sys.exit(main())
