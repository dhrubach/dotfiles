"""Shared helpers for the session tools: find the workbench root and load its config.

A *workbench* is a repo that keeps durable session records under ``sessions/``.
Its root holds an optional ``workbench.config.json`` that tells the tools what
is specific to that repo (reference patterns and links, noise paths, MCP probes).

Root resolution, first match wins:

1. the ``WORKBENCH_ROOT`` environment variable (shims in a repo's ``tools/`` set it);
2. the nearest folder at or above the current directory that holds
   ``workbench.config.json``;
3. the nearest folder at or above the current directory that holds
   ``sessions/README.md``.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

CONFIG_NAME = "workbench.config.json"

DEFAULTS: dict = {
    "name": "",
    # Session kinds the validator accepts.
    "kinds": ["recurring", "one-off", "incident"],
    # Identifiers to extract from summary.md + links.md into session.json, one field each.
    # {"field": "tickets", "label": "tickets", "pattern": "\\bABC-\\d+\\b",
    #  "url": "https://tracker.example/browse/{id}", "sort": "numeric-suffix"}
    # When the pattern has a capture group, group 1 is the id; otherwise the whole match.
    "references": [],
    # reports/ prefixes that are working files rather than reports.
    "excluded_reports": ["reports/token-usage"],
    # Ignored paths that local-inventory hides unless --all is passed.
    "noise_prefixes": [".claude/", ".env", "reports/session-catalog/", "reports/token-usage/"],
    # Read by the session-startup skill, not by these scripts.
    "mcp_probes": [],
    "startup_reads": [],
}


def find_root() -> Path:
    env = os.environ.get("WORKBENCH_ROOT")
    if env:
        root = Path(env).resolve()
        if not root.is_dir():
            sys.exit(f"WORKBENCH_ROOT does not exist: {root}")
        return root
    here = Path.cwd().resolve()
    chain = (here, *here.parents)
    for folder in chain:
        if (folder / CONFIG_NAME).is_file():
            return folder
    for folder in chain:
        if (folder / "sessions" / "README.md").is_file():
            return folder
    sys.exit(
        "No workbench found. Run from inside a repo that has workbench.config.json "
        "or sessions/README.md, or set WORKBENCH_ROOT."
    )


def load_config(root: Path) -> dict:
    config = {key: (list(value) if isinstance(value, list) else value) for key, value in DEFAULTS.items()}
    path = root / CONFIG_NAME
    if path.is_file():
        try:
            config.update(json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError as exc:
            sys.exit(f"{path} is not valid JSON: {exc}")
    for ref in config["references"]:
        for key in ("field", "pattern"):
            if not ref.get(key):
                sys.exit(f"{path}: every references entry needs `{key}`")
        ref.setdefault("label", ref["field"].replace("_", " "))
        ref.setdefault("url", "")
        ref.setdefault("sort", "text")
    return config


ROOT = find_root()
CONFIG = load_config(ROOT)
