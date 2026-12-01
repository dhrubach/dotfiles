#!/usr/bin/env python3
"""Validate durable session folder conventions in a workbench repo.

This script is non-destructive. It reports convention violations and exits with
status 1 when any session folder needs attention. The workbench root is found
by ``workbench.py`` (``WORKBENCH_ROOT``, else the nearest folder with
``workbench.config.json`` or ``sessions/README.md``).

At every session closeout, keep the Session catalog tables in
``sessions/README.md`` in lockstep with the folders on disk. Creating,
renaming, folding, or deleting a session folder without updating that catalog
is a validation failure.

Sessions may be grouped one level deep under a **category** folder (for
example ``sessions/incident/<session>/``). A direct child of ``sessions/`` that
holds none of the required session files but does contain subfolders is treated
as a category: it is not itself a session (it may carry a ``README.md`` index),
and each of its subfolders is validated as a session. Catalog rows for grouped
sessions link to the full path, e.g. ``incident/<session>/summary.md``.

A ``summary.md`` may carry one ``**Cost logging:** on`` or ``**Cost logging:** off``
line. Any other value, or more than one marker, fails.

Every session folder also needs a valid ``session.json`` index (schema 1, matching
folder path, a kind listed in the workbench config, ISO created <= last_worked
dates, a purpose and an achieved summary of at most two sentences each, a one-line
status, and dated milestones in date order). It is written by ``session-index.py``.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workbench import CONFIG, ROOT  # noqa: E402

REQUIRED_SESSION_FILES = ("summary.md", "links.md", "transcript-notes.md")
CATALOG_HEADING = "## Session catalog"
IGNORE_DIRS = {"__pycache__"}
FOLDER_LINK_RE = re.compile(
    r"^\|\s*\[(?P<name>[^\]]+)\]\((?P<target>[^)]+)\)\s*\|(?P<rest>.*)$"
)
COST_MARKER_RE = re.compile(r"^\*\*Cost logging:\*\* (?P<value>on|off)$")
COST_MARKER_LIKE_RE = re.compile(r"^\W*cost[ -]logging\W*:", re.IGNORECASE)
COST_MARKER_VALUES = ("on", "off")


def cost_marker_errors(summary: Path, label: str) -> list[str]:
    """Check the optional `**Cost logging:** on|off` marker in a summary.md."""
    markers = [
        line.strip()
        for line in summary.read_text(encoding="utf-8").splitlines()
        if COST_MARKER_LIKE_RE.match(line.strip())
    ]
    errors = [
        f"{label} has a malformed cost logging marker `{line}`; "
        f"use `**Cost logging:** {'` or `**Cost logging:** '.join(COST_MARKER_VALUES)}`"
        for line in markers
        if not COST_MARKER_RE.match(line)
    ]
    if len(markers) > 1:
        errors.append(f"{label} has {len(markers)} cost logging markers; keep one")
    return errors


INDEX_NAME = "session.json"
INDEX_SCHEMA = 1
INDEX_KINDS = tuple(CONFIG["kinds"])
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_SENTENCES = 2
# A sentence ends at . ! or ? followed by a space and a capital letter or digit.
# Abbreviations, versions and file names ($22.7K, .NET, foo.md) do not end one.
SENTENCE_END_RE = re.compile(r"[.!?](?=\s+[A-Z0-9])")


def sentence_count(text: str) -> int:
    return len(SENTENCE_END_RE.findall(text.strip())) + 1


def session_index_errors(session_dir: Path, folder: str, label: str) -> list[str]:
    """Check the per-session index written by session-index.py."""
    path = session_dir / INDEX_NAME
    fix = f"run `session-index.py update {folder}`"
    if not path.is_file():
        return [f"{label} is missing {INDEX_NAME}; {fix}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{label}/{INDEX_NAME} is not valid JSON ({exc}); {fix}"]
    errors: list[str] = []
    if data.get("schema") != INDEX_SCHEMA:
        errors.append(f"{label}/{INDEX_NAME} schema must be {INDEX_SCHEMA}")
    if data.get("folder") != folder:
        errors.append(f"{label}/{INDEX_NAME} folder is `{data.get('folder')}`, expected `{folder}`")
    if data.get("kind") not in INDEX_KINDS:
        errors.append(f"{label}/{INDEX_NAME} kind must be one of {', '.join(INDEX_KINDS)}")
    for key in ("purpose", "achieved", "status"):
        text = str(data.get(key) or "").strip()
        if not text:
            errors.append(f"{label}/{INDEX_NAME} has an empty {key}")
        elif "\n" in text:
            errors.append(f"{label}/{INDEX_NAME} {key} must be a single line")
        elif sentence_count(text) > MAX_SENTENCES:
            errors.append(
                f"{label}/{INDEX_NAME} {key} has {sentence_count(text)} sentences; "
                f"keep it to {MAX_SENTENCES}"
            )
    milestones = data.get("milestones")
    if not isinstance(milestones, list) or not milestones:
        errors.append(f"{label}/{INDEX_NAME} needs at least one milestone as [YYYY-MM-DD, action]")
    else:
        dates = []
        for entry in milestones:
            ok = (
                isinstance(entry, list) and len(entry) == 2
                and isinstance(entry[0], str) and ISO_DATE_RE.match(entry[0])
                and isinstance(entry[1], str) and entry[1].strip()
            )
            if not ok:
                errors.append(
                    f"{label}/{INDEX_NAME} milestone {entry!r} must be [YYYY-MM-DD, action]"
                )
            else:
                dates.append(entry[0])
        if dates != sorted(dates):
            errors.append(f"{label}/{INDEX_NAME} milestones must be in date order")
    created, last = data.get("created"), data.get("last_worked")
    for key, value in (("created", created), ("last_worked", last)):
        if not isinstance(value, str) or not ISO_DATE_RE.match(value):
            errors.append(f"{label}/{INDEX_NAME} {key} must be a YYYY-MM-DD date")
    if not errors and created > last:
        errors.append(f"{label}/{INDEX_NAME} created {created} is after last_worked {last}")
    return errors


def discover_sessions(sessions_dir: Path) -> tuple[list[Path], list[Path]]:
    """Return (session dirs, category dirs).

    A direct child of ``sessions/`` is a *session* if it contains any required
    session file. Otherwise, if it contains subdirectories, it is a *category*
    whose immediate subdirectories are the sessions. A new/empty folder with no
    required files and no subdirectories is still treated as a session so the
    missing-file check nudges it into shape.
    """
    session_dirs: list[Path] = []
    category_dirs: list[Path] = []
    for child in sorted(sessions_dir.iterdir()):
        if not child.is_dir() or child.name in IGNORE_DIRS:
            continue
        has_files = any((child / f).exists() for f in REQUIRED_SESSION_FILES)
        subdirs = [
            d for d in sorted(child.iterdir())
            if d.is_dir() and d.name not in IGNORE_DIRS
        ]
        if not has_files and subdirs:
            category_dirs.append(child)
            session_dirs.extend(subdirs)
        else:
            session_dirs.append(child)
    return session_dirs, category_dirs


def catalog_folders(readme_text: str) -> tuple[list[str], list[str]]:
    """Return (folder paths in catalog, parse errors).

    Folder identity is the path derived from each row's link target, relative to
    ``sessions/`` and normalized to forward slashes (e.g. ``incident/foo``), so a
    grouped session row links to ``incident/foo/summary.md``.
    """
    lines = readme_text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == CATALOG_HEADING:
            start = i + 1
            break
    if start is None:
        return [], [
            f"sessions/README.md is missing heading `{CATALOG_HEADING}`; "
            "add the catalog table and a purpose row for every session folder"
        ]

    names: list[str] = []
    errors: list[str] = []
    seen: set[str] = set()
    for line in lines[start:]:
        stripped = line.strip()
        if stripped.startswith("## ") and stripped != CATALOG_HEADING:
            break
        if not stripped.startswith("|"):
            continue
        if stripped.startswith("| ---") or stripped.startswith("|---"):
            continue
        if re.match(r"^\|\s*Folder\s*\|", stripped, re.IGNORECASE):
            continue

        match = FOLDER_LINK_RE.match(stripped)
        if not match:
            continue

        target = match.group("target").strip()
        rest = match.group("rest")
        purpose = rest.split("|")[0].strip() if rest else ""

        folder = target
        if folder.endswith("/summary.md"):
            folder = folder[: -len("/summary.md")]
        elif folder.endswith("/"):
            folder = folder[:-1]
        folder = folder.strip("/")

        if not folder:
            errors.append(
                f"sessions/README.md catalog row links to `{target}`, which does not "
                "resolve to a session folder"
            )
            continue

        if not purpose:
            errors.append(
                f"sessions/README.md catalog row for `{folder}` has an empty purpose; "
                "write 1-2 lines so a future agent can tell what the folder holds"
            )
        if folder in seen:
            errors.append(f"sessions/README.md catalog lists `{folder}` more than once")
        seen.add(folder)
        names.append(folder)

    if not names:
        errors.append(
            "sessions/README.md Session catalog has no folder rows; "
            "add a table row per session folder before closing out"
        )
    return names, errors


def main() -> int:
    repo_root = ROOT
    sessions_dir = repo_root / "sessions"
    readme_path = sessions_dir / "README.md"

    if not sessions_dir.is_dir():
        print(f"sessions/ directory not found under {repo_root}", file=sys.stderr)
        return 1

    errors: list[str] = []

    session_dirs, _category_dirs = discover_sessions(sessions_dir)

    for session_dir in session_dirs:
        readme = session_dir / "README.md"
        if readme.exists():
            errors.append(
                f"{readme.relative_to(repo_root).as_posix()} is not allowed; use summary.md instead"
            )
        for filename in REQUIRED_SESSION_FILES:
            required_file = session_dir / filename
            if not required_file.exists():
                errors.append(f"{session_dir.relative_to(repo_root).as_posix()} is missing {filename}")
        summary = session_dir / "summary.md"
        if summary.is_file():
            errors.extend(cost_marker_errors(summary, summary.relative_to(repo_root).as_posix()))
        errors.extend(
            session_index_errors(
                session_dir,
                session_dir.relative_to(sessions_dir).as_posix(),
                session_dir.relative_to(repo_root).as_posix(),
            )
        )

    disk_folders = {
        session_dir.relative_to(sessions_dir).as_posix() for session_dir in session_dirs
    }

    if not readme_path.is_file():
        errors.append("sessions/README.md is missing")
    else:
        catalog_names, catalog_errors = catalog_folders(readme_path.read_text(encoding="utf-8"))
        errors.extend(catalog_errors)
        catalog_set = set(catalog_names)

        for missing in sorted(disk_folders - catalog_set):
            errors.append(
                f"sessions/{missing}/ is not in the Session catalog in sessions/README.md; "
                "add a 1-2 line purpose row at session closeout"
            )
        for extra in sorted(catalog_set - disk_folders):
            errors.append(
                f"sessions/README.md catalog lists `{extra}` but that folder does not exist; "
                "remove or retarget the row when folding or deleting a session"
            )

    if errors:
        print("Session convention validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Session convention validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
