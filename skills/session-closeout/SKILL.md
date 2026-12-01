---
name: session-closeout
description: >-
  Writes or updates the durable session record for the current chat in a
  workbench repo at the end of a session. Picks the right workbench and
  sessions/<folder>/ (dated one-off vs stable recurring folder, update in
  place when one exists) or, for a quick session with nothing to resume, adds
  one entry to sessions/quick-log.md instead; writes summary.md, links.md and
  transcript-notes.md, refreshes that folder's session.json index, updates the
  sessions/README.md catalog, handles the opt-in per-initiative cost log,
  scrubs secrets, validates the conventions, and checks that every local-only
  file the session created has an owner. Use when the user says "session
  closeout", "close out the session", "wrap up this session", "save this
  session", "write the session record", or otherwise asks to persist the
  chat's decisions, analysis and resume-next-time context. Counterpart to
  session-startup.
disable-model-invocation: false
---

# Session closeout

End-of-session step that turns the current chat into a durable record in a
**workbench**: a repo that keeps session records under `sessions/` and has a
`workbench.config.json` at its root. Counterpart to the `session-startup`
skill, which reads these files back.

Use it after a session that produced decisions, analysis, published pages,
tickets, reports, specs, or reusable workflow context worth resuming.

## Scripts

The session tools ship with this skill in `scripts/`:

| Script | Purpose |
| --- | --- |
| `session-index.py` | `update`, `list`, `search`, `html` for the per-session `session.json` index |
| `validate-sessions.py` | Non-destructive check of the folder and catalog conventions |
| `local-inventory.py` | Lists git-ignored files and the session that owns each one |

Run them from the workbench root as
`python <skill-dir>/scripts/<script>.py ...`, where `<skill-dir>` is this
skill's folder (`~/.claude/skills/session-closeout` or
`~/.cursor/skills/session-closeout`). A workbench may also keep thin shims in
its own `tools/` folder; `python tools/<script>.py` then works the same way.
The scripts find the workbench from `WORKBENCH_ROOT`, or from the nearest
folder with `workbench.config.json`, and read repo-specific settings
(reference patterns, links, noise paths) from that config.

## Workflow

Copy and track:

```
Closeout progress:
- [ ] 1. Pick the workbench and read its conventions
- [ ] 2. Resolve the session folder, or choose a quick-log entry
- [ ] 3. Write summary.md, links.md, transcript-notes.md
- [ ] 4. Place related artifacts
- [ ] 5. Update the sessions/README.md catalog
- [ ] 6. Secrets and data review
- [ ] 7. Cost log (only if the initiative is marked on)
- [ ] 8. Refresh the session index (session.json)
- [ ] 9. Validate and check local-only files
- [ ] 10. Report (commit only if asked)
```

### 1. Pick the workbench and read its conventions

The user's global agent instructions name the workbenches on this machine and
what each one holds (for example, personal work in one repo and an employer's
work in another). Pick the one that matches this session's content. The
folder the chat started in does not decide it. If the chat ran inside a
workbench, that is usually the one, but follow the routing rules when the
content belongs elsewhere.

Ask the user before writing when any of these hold:

- The content fits neither workbench clearly.
- The session mixes personal and employer content. Propose a split: the
  personal outcome goes to the personal workbench, and the employer detail
  stays in the employer workbench. Never copy employer detail into the
  personal one.
- The target workbench differs from the one the chat started in. Name both
  and confirm the move before writing.

When the target workbench differs from the starting one:

- Make sure you can write to it. In Claude Code, the target may sit outside
  the working directories; ask the user to run `/add-dir <target path>`.
- The target's own `AGENTS.md` did not load at startup. Read it now, before
  writing, and follow its rules on content, identity and pushing.

Before writing anything, read the workbench's `sessions/README.md`, its
`AGENTS.md`, and any `.cursor/rules/` files it has. They own the folder
naming, catalog and cost-marker rules for that repo.

### 2. Resolve the session folder

- One-off or dated work: `sessions/YYYY-MM-DD-short-topic/` (today's date,
  short kebab-case topic).
- Recurring workflow with a stable folder: update that folder. Do not create
  a dated duplicate. Put dated findings for recurring runs in the published
  destination or `reports/<topic>/`.
- If a folder already exists for this chat or topic, update it in place. Do
  not fork a second folder.
- Do not create a per-session `README.md` unless the user explicitly asks.

When updating an existing folder, keep context that is still true and replace
stale follow-ups, so the resume checklist stays accurate.

**Quick session: no folder.** Check this first. A session is quick only when
all three hold (see "Quick sessions" in `sessions/README.md`, if present):

- Nothing is left to do: no follow-ups and no resume checklist.
- It does not continue a topic that already has a folder.
- It leaves no local-only (git-ignored) file. Such a file needs a folder to
  own it.

If unsure, ask the user. For a quick session, add one entry at the top of
`sessions/quick-log.md` (create it if missing): `## YYYY-MM-DD - Short title`,
two or three sentences on what was done and why, then one bullet per repo or
system with its commit hashes, tickets or page ids. Leave out the commit that
adds the entry itself. Then run only steps 6, 9 and 10.

### 3. Write the three required files

Create or refresh all three. Use a regular dash (-), never an em dash.

**`summary.md`** - for a future agent or person who was not in this chat:

- One short opening paragraph: goal and outcome.
- What was produced or decided (tables are fine).
- Conventions or patterns to reuse (API quirks, page patterns, calibration
  rules).
- Done vs out of scope.
- Open follow-ups as an ordered, actionable resume-next-time checklist.
- Pointers to other workbench paths when content lives outside `sessions/`
  (`reports/`, `specifications/`, `canvases/`, `decisions/`, `prompts/`).
- When local copies of published pages may drift, name the published page as
  the source of truth.
- A `## Session cost log` section only when step 7 applies.

**`links.md`** - only what helps resume work:

- Key URLs for published pages, tickets, dashboards and pipelines (prefer
  page ids and titles).
- Local workbench paths (specs, reports, prompts, skills).
- Every local-only (git-ignored) file this session created, by its full
  `reports/...` path. A bare file name under a heading does not count:
  `session-index.py` only records paths that start with `reports/`. Files
  under this folder's `local/` need no entry; the folder already owns them.
- The agent transcript link when useful.
- Stable IDs agents need (site, space, page or database ids) when the session
  used MCP heavily.
- The plan file path if one was used.

**`transcript-notes.md`** - concise working memory, not a transcript dump:

- Decisions and constraints.
- Implementation and tooling notes: what broke and what worked.
- Placement or routing examples for information-architecture sessions.
- A resume-next-time checklist. It can overlap the summary follow-ups, but
  keep it sharper for agents.

Do not copy raw chat transcripts unless the user explicitly asks.

### 4. Place related artifacts

- Canvas source: `canvases/`.
- Reports: `reports/<topic>/` (see `reports/README.md` if present).
- Specs and designs: `specifications/`.
- Decision records: `decisions/`.
- Reusable prompts: `prompts/`, indexed in `prompts/README.md` if present.

Create a folder only when its first file needs it.

If the session ran in a different workbench from the target, find every
file it created or changed in the starting repo: reports, specs, canvases,
decisions, prompts and git-ignored files. Run `git status` there to list
them. Move each one that belongs to the target into the matching target
folder. List the moves in the step 10 report. Leave the starting repo with
none of this session's files unless the user wants them kept there.

### 5. Update the catalog

When creating, renaming, folding, or deleting a session folder, edit the
matching row in the Session catalog tables of `sessions/README.md` in the same
change. Every row needs a 1-2 line purpose. Do not leave empty session folders
behind; they fail validation.

### 6. Secrets and data review

Review every new or changed file for secrets, tokens, connection strings, raw
customer data, personal data and private exports. Redact or omit them. Follow
the workbench's own rules on what must never be recorded there (for example,
a personal workbench must not hold an employer's internal details).

### 7. Cost log - opt-in per initiative

Check the parent initiative's `summary.md` for a `**Cost logging:** on|off`
marker (see `sessions/README.md` if it documents one).

- Marker missing or `off`: skip this step unless the user explicitly asked
  for cost tracking in this session.
- Never set or change the marker yourself. Only the user does.
- Marker `on`:
  1. Find the token record at `reports/token-usage/<short-id>.json`, if the
     workbench has a token-usage hook. If not, record tokens as reported by
     the harness.
  2. Under `## Session cost log` in this session's `summary.md`, add one new
     row. Never overwrite earlier rows. Columns:
     `Session date | Session (short id) | Model | Tokens (output / fresh-in / cache-read; total) | Cost (USD) | Notes`.
     Always show the token split, because cache-read dominates the raw total.
  3. Ask the user for this session's cost. They read it from the usage view;
     you cannot compute it. If they do not give a figure, write `TBD`.

### 8. Refresh the session index

Each session folder has a `session.json` index that feeds the catalog viewer
and search. Do this after step 7, so the cost total includes this session.

1. In `sessions/<folder>/session.json`, set or refresh the fields that need
   judgement. For a new folder, run step 2 below first to create the file,
   then fill these in.
   - `title`: the `summary.md` H1.
   - `kind`: one of the kinds in the workbench config (default `recurring`,
     `one-off`, `incident`).
   - `purpose`: what the session is about, in one or two sentences. Use the
     same text in the README catalog row.
   - `achieved`: an executive summary of everything achieved so far, in one
     or two sentences, covering the whole folder.
   - `status`: where things stand now, in one line.
   - `milestones`: append this session's results as `["YYYY-MM-DD",
     "action"]` pairs in date order. Leave earlier milestones as they are.
   - `keywords`: 3-8 short search terms a future reader would type.

   Write these for a reader new to the topic. Keep ids and run detail out
   unless one names the work; the viewer lists references separately.
2. Run `session-index.py update <folder>`, where `<folder>` is the path under
   `sessions/`. It re-derives the configured reference ids, report paths and
   the cost total from this folder's own files and stamps `last_worked`.
   Fields it does not know are dropped, so keep extra data in the markdown.

Write only this folder's `session.json`. Never edit another folder's index,
and never commit `reports/session-catalog/` (gitignored build output).

### 9. Validate and check local-only files

From the workbench root:

```bash
python <skill-dir>/scripts/validate-sessions.py
python <skill-dir>/scripts/local-inventory.py --orphans
```

Fix every validator failure before stopping. The validator is
non-destructive.

Then read the orphans list: git-ignored files no session claims, grouped by
the `.gitignore` rule that hides them.

- **Orphans this session created**: claim each one. Add its full
  `reports/...` path to this folder's `links.md`, or move it into this
  folder's `local/`. Re-run step 8's `update` and this check until none
  remain.
- **Older orphans**: leave them, and report their count in step 10.

Also run `local-inventory.py` once without flags and read the MISSING
section. Restore or repoint any path this folder lists that is missing.
Report missing paths from other folders without changing them.

### 10. Report

Reply briefly: the workbench and folder written, files created or updated,
the validation result, the local-only check, and the cost question if step 7
applied.

Commit and push only if the user asks. If they do, stage only this session's
files and the related artifacts, never unrelated dirty paths, and follow the
workbench's commit and branch rules. After a cross-workbench move, commit in
each repo the move touched, with that repo's own identity and remote.
