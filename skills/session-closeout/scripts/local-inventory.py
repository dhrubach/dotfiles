#!/usr/bin/env python3
"""Inventory of local-only (git-ignored) files, matched to the session that owns them.

Nothing is stored: every run rebuilds the inventory from three sources.

  * ``git ls-files --others --ignored --exclude-standard`` lists every ignored file.
  * ``git check-ignore -v`` names the .gitignore rule that excludes each file. The
    comment block above that rule is reported as the reason the file stays local.
  * ``sessions/**/session.json`` claims files: anything under a session folder
    belongs to it, and so does any path (or path prefix) in its ``reports`` array.

Sections printed:

  OWNED     ignored files a session claims, grouped by session
  ORPHANS   ignored files no session claims (the ones that get lost)
  MISSING   paths a session.json lists that are ignored but no longer on disk
            (expected on a fresh clone; restore them from backup)

Generated and tooling noise (bytecode caches and the workbench config's
``noise_prefixes``) is hidden unless ``--all`` is passed.

Usage (from inside the workbench, or set WORKBENCH_ROOT):
  python local-inventory.py [--all] [--orphans] [--json]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workbench import CONFIG, ROOT  # noqa: E402

REPO_ROOT = ROOT
SESSIONS_DIR = REPO_ROOT / "sessions"
GITIGNORE = REPO_ROOT / ".gitignore"

# Path prefixes that are regenerable output or tool state rather than local records.
NOISE_PREFIXES = tuple(CONFIG["noise_prefixes"])
NOISE_PARTS = ("__pycache__",)


def git(*args: str, stdin: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    # check-ignore exits 1 when no path is ignored; that is not an error.
    if result.returncode not in (0, 1):
        sys.exit(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def is_noise(path: str) -> bool:
    return path.startswith(NOISE_PREFIXES) or any(p in path.split("/") for p in NOISE_PARTS)


def ignored_files() -> list[str]:
    out = git("ls-files", "--others", "--ignored", "--exclude-standard", "-z")
    return sorted(p for p in out.split("\0") if p)


def rule_reasons() -> dict[int, str]:
    """Map each .gitignore line number to the comment block directly above its rule group."""
    reasons: dict[int, str] = {}
    if not GITIGNORE.is_file():
        return reasons
    comment: list[str] = []
    in_rules = False
    for number, raw in enumerate(GITIGNORE.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            comment, in_rules = [], False
        elif line.startswith("#"):
            if in_rules:  # a new comment after rules starts a new group
                comment, in_rules = [], False
            comment.append(line.lstrip("# ").replace(chr(0x2014), "-"))
        else:
            in_rules = True
            reasons[number] = " ".join(comment) or "(no comment above rule)"
    return reasons


def matching_rules(paths: list[str]) -> dict[str, tuple[str, int]]:
    """Return {path: (pattern, gitignore line)} for each ignored path."""
    if not paths:
        return {}
    out = git("check-ignore", "-v", "--no-index", "-z", "--stdin", stdin="\0".join(paths) + "\0")
    fields = out.split("\0")
    rules: dict[str, tuple[str, int]] = {}
    # -z -v emits records of four fields: source, line, pattern, path.
    for i in range(0, len(fields) - 3, 4):
        source, line, pattern, path = fields[i : i + 4]
        if source.endswith(".gitignore") and line:
            rules[path] = (pattern, int(line))
    return rules


def load_sessions() -> list[dict]:
    sessions = []
    for index in sorted(SESSIONS_DIR.rglob("session.json")):
        try:
            data = json.loads(index.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"warning: skipping {index.relative_to(REPO_ROOT)}: {exc}", file=sys.stderr)
            continue
        folder = index.parent.relative_to(REPO_ROOT).as_posix()
        sessions.append(
            {
                "name": index.parent.relative_to(SESSIONS_DIR).as_posix(),
                "folder": folder + "/",
                "reports": [r for r in data.get("reports", []) if isinstance(r, str)],
            }
        )
    # Deepest folder first, so a nested session wins over its parent category.
    sessions.sort(key=lambda s: s["folder"].count("/"), reverse=True)
    return sessions


def claims(entry: str, path: str) -> bool:
    entry = entry.rstrip("/")
    return path == entry or path.startswith(entry + "/")


def owner_of(path: str, sessions: list[dict]) -> str | None:
    for s in sessions:
        if path.startswith(s["folder"]):
            return s["name"]
    # The most specific claim wins: an exact file path beats a folder, and a
    # deeper folder beats a shallower one, so a broad folder claim does not
    # swallow later files.
    best: tuple[int, str] | None = None
    for s in sessions:
        for r in s["reports"]:
            if claims(r, path):
                score = 10_000 if r.rstrip("/") == path else len(r.rstrip("/"))
                if best is None or score > best[0]:
                    best = (score, s["name"])
    return best[1] if best else None


def modified(path: str) -> str:
    stamp = (REPO_ROOT / path).stat().st_mtime
    return dt.datetime.fromtimestamp(stamp).strftime("%Y-%m-%d")


def build(include_noise: bool) -> dict:
    sessions = load_sessions()
    reasons = rule_reasons()
    files = [p for p in ignored_files() if include_noise or not is_noise(p)]
    rules = matching_rules(files)

    rows = []
    for path in files:
        pattern, line = rules.get(path, ("?", 0))
        rows.append(
            {
                "path": path,
                "owner": owner_of(path, sessions),
                "rule": pattern,
                "reason": reasons.get(line, "?"),
                "modified": modified(path),
            }
        )

    # Paths sessions list that Git would ignore but that are gone from disk.
    listed = sorted({(r, s["name"]) for s in sessions for r in s["reports"]})
    ignored_listed = matching_rules([r for r, _ in listed])
    missing = [
        {"path": r, "owner": name}
        for r, name in listed
        if r in ignored_listed and not (REPO_ROOT / r).exists()
    ]
    return {"files": rows, "missing": missing}


# ------------------------------------------------------------------- output

def print_report(inv: dict, orphans_only: bool) -> None:
    rows = inv["files"]
    owned = [r for r in rows if r["owner"]]
    orphans = [r for r in rows if not r["owner"]]

    if not orphans_only:
        print(f"OWNED  ({len(owned)} files)")
        by_owner: dict[str, list[dict]] = {}
        for r in owned:
            by_owner.setdefault(r["owner"], []).append(r)
        for name in sorted(by_owner):
            print(f"\n  {name}")
            for r in by_owner[name]:
                print(f"    {r['modified']}  {r['path']}")
        print()

    print(f"ORPHANS  ({len(orphans)} files, no session claims them)")
    by_reason: dict[str, list[dict]] = {}
    for r in orphans:
        by_reason.setdefault(f"{r['rule']}  -  {r['reason']}", []).append(r)
    for heading in sorted(by_reason):
        print(f"\n  rule {heading}")
        for r in by_reason[heading]:
            print(f"    {r['modified']}  {r['path']}")
    print()

    if not orphans_only:
        print(f"MISSING  ({len(inv['missing'])} paths listed in a session.json but not on disk)")
        for m in inv["missing"]:
            print(f"    {m['path']}  (session {m['owner']})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--all", action="store_true", help="include generated/tooling noise")
    parser.add_argument("--orphans", action="store_true", help="print only unclaimed files")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    inv = build(include_noise=args.all)
    if args.json:
        print(json.dumps(inv, indent=2))
    else:
        print_report(inv, orphans_only=args.orphans)
    return 0


if __name__ == "__main__":
    sys.exit(main())
