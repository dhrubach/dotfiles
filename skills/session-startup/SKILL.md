---
name: session-startup
description: >-
  Warms up a session on a topic that already has history in a workbench repo,
  before any new work starts. Locates the matching sessions/<topic>/ folder,
  reads summary.md, links.md and transcript-notes.md in full, pulls in the
  linked and latest reports and relevant tool READMEs, then runs a quick MCP
  connectivity check scoped to the servers that topic actually uses, and stops
  to report if any need reauthentication. Use at the start of a session when
  the user says things like "let's pick back up on X", "resume the X
  session", "catch me up on X", "before we start review the X session", or
  otherwise asks to continue prior work on a known workbench topic.
disable-model-invocation: false
---

# Session startup

Prep step before new work begins on a topic that already has context in a
**workbench** (a repo with `sessions/` and a `workbench.config.json`).
Produces a readiness report. It does not do the topic's work, publish
anything, or change any external state.

## When to use

- The user references a topic that plausibly has a session folder and wants
  to continue or resume it.
- First message of a session on a recurring workflow, before invoking that
  workflow's own skill or prompt.

Not for brand-new topics with no prior session folder. Start the work
normally in that case.

## Workflow

Copy and track:

```
Startup progress:
- [ ] 1. Pick the workbench and resolve the session folder
- [ ] 2. Read summary.md, links.md, transcript-notes.md in full
- [ ] 3. Read linked + latest reports
- [ ] 4. Read relevant tool scripts / READMEs
- [ ] 5. MCP connectivity check (scoped to detected servers)
- [ ] 6. Report readiness
```

### 1. Pick the workbench and resolve the session folder

The user's global agent instructions name the workbenches on this machine and
what each holds. Pick the one the topic belongs to; if unsure, search both.

Start with the session index. From the workbench root, run
`python <closeout-skill-dir>/scripts/session-index.py search <topic terms>`,
where `<closeout-skill-dir>` is the `session-closeout` skill folder next to
this one (or `python tools/session-index.py` where the workbench has shims).
It ranks matches across title, purpose, keywords, the configured reference
ids and report paths. Add `--deep` to also scan the markdown. Then
fuzzy-match the user's wording against folder names under `sessions/`
(stable topic names for recurring work, `YYYY-MM-DD-short-topic` for
one-off work).

- If several dated folders share a topic, use the current stable folder.
  Check each candidate's `transcript-notes.md` for a "Superseded sessions"
  note before treating an older dated folder as current.
- If nothing matches with reasonable confidence, list the closest 2-3
  candidates and ask. Do not guess and do not silently create a folder.

### 2. Read the session files in full

Read all three files end to end, not a skim:

- `summary.md`: goal, outcome, conventions to reuse, resume checklist.
- `links.md`: URLs, local workbench paths, stable ids.
- `transcript-notes.md`: decisions, constraints, tooling notes, gotchas.

### 3. Read linked and latest reports

- Read every `reports/...` path cited in `links.md`.
- For the matching `reports/<topic>/` folder (see `reports/README.md` if
  present; folder names do not always match the session name), also read the
  1-2 most recent dated artifacts.
- Do not read an entire long-lived reports folder. Linked plus latest is
  enough to resume.

### 4. Read relevant tool scripts and READMEs

- Any script inside the session folder itself.
- The `README.md` of any `tools/<subfolder>/` referenced by path in the
  session files. Read a specific script only if the notes name it or the next
  task needs it.
- Every entry in the workbench config's `startup_reads` whose `signal`
  appears in the session text (for example, a shared publishing toolkit
  README whenever the topic publishes pages).

### 5. MCP connectivity check - scoped, not exhaustive

Scan the text read in steps 2-4 for signals of which MCP servers this topic
uses, then run **one lightweight read-only probe per detected server**. The
generic probe calls are in [reference.md](reference.md). The workbench
config's `mcp_probes` list adds repo-specific pass criteria (which site,
tenant or project must appear); apply them when present.

Skip servers the topic does not reference.

**If a probe fails with an auth-shaped error** (see reference.md): stop
immediately and report which server needs reauthentication. Do not continue
to the remaining probes, and do not report startup as clean.

If a probe fails in a way that does not look auth-related (timeout, malformed
response), report it as a warning in step 6. It may be transient.

### 6. Report readiness

Reply with a short readiness summary:

- **Session:** workbench, folder name, last-updated context.
- **Read:** file and report counts.
- **MCP status:** table of server -> Connected / Needs reauth / Not used.
- **Resume-next-time:** the checklist from `summary.md`, verbatim if current.
- Close by asking what to work on. Do not auto-continue into the topic's task
  without the user directing it.
