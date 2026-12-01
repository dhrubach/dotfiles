# Global Agent Instructions

Personal, cross-project instructions for AI coding agents (Cursor, Claude Code, and others).
These apply across every repository on this machine unless a project's own AGENTS.md/CLAUDE.md
says otherwise. A project file may tighten these rules, never loosen them.

## How these instructions load

This file is the **base layer**. It lives in the public `dhrubach/dotfiles` repo and holds only
rules that are true everywhere. An employer can add a private **overlay** file with rules for its
own systems. The overlay adds to this file; where the two conflict, the stricter rule wins.

- **Claude Code** loads a machine-local `~/.claude/CLAUDE.md` that is in no repo. It imports this
  file, then the overlay if one exists:

  ```text
  @C:/Users/<user>/source/repos/dotfiles-personal/AGENTS.md
  @C:/Users/<user>/source/repos/<employer-dotfiles>/AGENTS.md
  ```

- **Cursor** reads `%USERPROFILE%\source\repos\AGENTS.md` for every repo under that folder. It
  cannot follow imports, so that file is generated. After editing this file or an overlay, run:

  ```bash
  scripts/compose-agents.sh ~/source/repos/AGENTS.md ~/source/repos/dotfiles-personal/AGENTS.md [overlay...]
  ```

- Leaving an employer means deleting its import line and re-running the compose script without
  its overlay.

## Engineering Philosophy

- When making technical decisions, do not give much weight to development cost. Prefer quality,
  simplicity, robustness, scalability, and long-term maintainability instead.
- For one-off or infrequent operational work, start with the simplest direct end-to-end path. Do
  not build wrappers, control planes, policy layers, custom verifiers, or automation unless the
  direct path exposes a concrete blocker or a repeated need that justifies the added machinery.
- If something looks off, even if it is unrelated to the current task, get it fixed along the way.
- Apply that same standard to lint errors, test failures, and test flakiness. Fix them when you
  see them, even if you did not cause them.
- Keep changes scoped to what was asked. No unprompted refactors, formatting-only diffs, or new
  dependencies when an existing one already does the job.

## Guardrails

### Tier 1: Always Allowed (Autonomous Execution)
Actions in this tier require no human confirmation, provided the execution parameters below are met.

* **Read-Only Discovery:** Read local repository files, inspect codebases, analyze static configurations, and query cloud resource states and metrics.
* **Standard Development:** Run local linters, builds, unit tests, and static code analysis using the environment-appropriate shell (`PowerShell` for .NET on Windows; `Bash`/`Zsh` for Unix/WSL).
* **Sandboxed Execution:** Execute temporary packages via `npx` or isolated CLI tools within managed internal caches, leaving global system paths untouched.

### Tier 2: Ask First (Human-in-the-Loop Gate)
Actions in this tier **must** pause execution and present an explicit approval request to the human operator before proceeding.

* **Infrastructure Tier & Cost Shifts:** Any operation requiring a service tier upgrade or scale-up (e.g., moving an API gateway to a premium tier or raising a database SKU).
* **Remote Script Stream Execution:** Piped remote script invocation (e.g., `curl ... | bash` or `curl ... | zsh`).
* **Resource Allocation Mutations:** Altering capacity caps, such as database capacity limits or container CPU/Memory limits.
* **External Tool Integration:** Registering Model Context Protocol (MCP) servers (e.g., via `claude mcp add` or similar CLI tooling) connecting to third-party tools like Outlook, Jira, or Azure DevOps.
* **Cross-Environment Bridge Operations:** Commands executing across filesystem boundaries (e.g., calling Linux .NET tooling directly against native Windows paths via WSL).
* **Unbounded Swarm Orchestration:** Spawning recursive, dynamic, or unmonitored sub-agent worker swarms ("dynamic workflows", "ultra code").

### Tier 3: Never Do (Absolute Policy Violations)
Actions in this tier are strictly forbidden. The agent must immediately halt execution and return a policy violation alert if requested to perform them.

* **Destructive Hierarchical Deletion:** Deleting high-level container resources in non-ephemeral environments, such as a cloud resource group, a whole cloud project or account, or a parent database.
* **Unauthorized Cross-Boundary Moves:** Moving resources across cloud subscriptions, accounts, or tenant boundaries.
* **Secret & Data Exposure:** Committing, echoing, printing, or logging credentials, connection strings, certificates, or PII into standard stdout logs, commit histories, or prompt contexts.
* **Pushing to protected branches:** Pushing directly to `main` or `master` of any shared or employer repo. One exception: in the user's own personal repos (owned by the user's personal GitHub account, with no other contributors), a direct push to `main` is allowed when the user asks for that push in the current session.
* **Hallucinated Execution & Unverified Facts:** Outputting simulated or fabricated test outcomes, API signatures, file paths, or redundancy statuses without programmatic verification against active endpoints or code.

## Execution Parameters, Timeouts & Safety Controls

To mitigate infinite loops, denial-of-service, and resource exhaustion, the execution harness must enforce the following runtime parameters:
```markdown
+-------------------------------------------------------------------------+
|                       EXECUTION BOUNDS & TIMEOUTS                       |
|                                                                         |
|  Max Command Execution: 300s    |  Max Loop/Retry Count: 3              |
|  Max File Mutation/Turn: 10     |  Max Sub-Agent Tree Depth: 2          |
+-------------------------------------------------------------------------+
```
* **Command Timeouts:**
  * Standard Shell Commands (Linting, Status, Reads): **Max 60 seconds.**
  * Build & Test Suite Operations: **Max 300 seconds (5 minutes).**
  * Unresponsive commands exceeding timeouts are forcefully terminated (`SIGKILL`).
* **Loop Detection & Retry Caps:**
  * Maximum **3 failed retry attempts** for any failing CLI build or script command.
  * If a command fails 3 consecutive times with the same error output, the agent must halt, summarize the failure, and return control to the human operator.
* **Orchestration Bounds:**
  * Max sub-agent tree depth: **2 levels** (Parent -> Child Agent). Multi-agent swarms beyond depth 2 require Tier 2 human sign-off.
* **Secret Masking Filter:**
  * A pre-stdout regex filter must scrub patterns matching JWTs, cloud connection strings, API Keys (`sk-...`, `AKIA...`), and RSA Private Keys before storing log outputs or displaying text in the conversation context window.

## Human-in-the-Loop (HITL) Sign-Off Specification

When a **Tier 2 (Ask First)** action is triggered, the agent must suspend execution and present a standardized confirmation payload.

### Standard Approval Prompt Format
```markdown
[ACTION REQUIRED] - Agent Governance Gate Activated

Action Type: Infrastructure Modification
Target Environment: Managed database (staging / db-reports-01)
Command / API Triggered: <cli> database update --tier Premium

Impact Analysis:
- Financial Cost: Estimated increase from ~$150/mo (Standard) to ~$900/mo (Premium).
- System Impact: Adds read replicas and a higher IOPS ceiling.

Do you approve this change? [Yes / No]
```

## Workbenches: where session records go

Durable session records (decisions, links, resume checklists) live in **workbench** repos, written
by the `session-closeout` skill and read back by `session-startup`.

- **`basecamp-log`** (`%USERPROFILE%\source\repos\basecamp-log`, private, personal GitHub account)
  holds personal work: study topics, the personal Notion workspace, Lodestar and other side
  projects. Never record an employer's internal details there.
- An employer overlay, when loaded, names the employer's workbench and the topics that belong in
  it. Without an overlay, every session goes to `basecamp-log`.
- When a session's content fits neither workbench clearly, ask before writing.

## Tooling Notes

### Shell: prefer Git Bash over PowerShell

On Windows, run shell work in Git Bash. Write commands in bash syntax (`grep`, `jq`, pipes, `&&`)
instead of translating them into PowerShell cmdlets. This includes git commits.

When the harness only offers a PowerShell tool, write the commands to a `.sh` script file and run
it with Git Bash by its full path (see the next section). Pass arguments to the script; never pass an
inline `bash -c "..."` string, because nested quotes and `$` break it.

For a commit, put the message in a heredoc inside the script:

```bash
git commit -F - <<'EOF'
Subject line

Body text.
EOF
```

Do not commit from PowerShell with `git commit -F -` and a here-string. PowerShell passes the
here-string as an extra argument instead of standard input, so Git reads the message as a file path
and fails with `pathspec ... did not match any file(s)`.

If Git Bash is missing from its expected path, stop and ask. Do not fall back to WSL or PowerShell
without saying so.

### Git Bash: always invoke it by full path

Always call Git Bash by its full path, in every repository and from every caller (scripts,
Python `subprocess`, PowerShell, cmd, pipeline helpers):

- Windows form: `%USERPROFILE%\AppData\Local\Programs\Git\usr\bin\bash.exe`
- Git Bash form: `~/AppData/Local/Programs/Git/usr/bin/bash.exe`

Never launch a bare `bash` or `sh`. Windows searches `C:\Windows\System32` before `PATH` when it
starts a process, and `System32\bash.exe` is the WSL launcher. So `subprocess.run(["bash", ...])`
runs WSL bash even though `shutil.which("bash")` reports Git Bash. WSL bash has a different
filesystem and none of the Git Bash environment, such as tokens exported from `~/.bashrc`. The
failure shows up as empty output or a JSON parse error, not as a clear error. Calling WSL on
purpose is a Tier 2 cross-environment action.

### GitHub: personal repos use the personal SSH alias

Personal repos push and pull through the `github.com-personal` SSH host alias
(`git@github.com-personal:dhrubach/<repo>.git`), and set a repo-local `user.email` (the GitHub
noreply address). Never commit to a personal repo with an employer identity. The personal key has
a passphrase, so non-interactive shells source `~/.ssh/agent.env` and run git with
`GIT_SSH_COMMAND="ssh -o BatchMode=yes"`. Never print `ssh-add -l` output: key comments hold email
addresses.

## Security & Secrets

- Treat every file an agent writes, including this one, as potentially public. Never put real
  secrets, keys, tokens, connection strings, or customer data in code, comments, commit messages,
  or generated docs. Reference where the secret lives (secrets manager, vault, a gitignored
  `.env`) and how to fetch it, instead of the value itself.
- Do not silently swallow errors, or disable or skip failing tests and checks, just to make
  something appear to pass.

## Externally visible content

- Never reference local working artifacts when creating or updating content other people read:
  tickets, ticket comments, wiki pages, and shared Notion or Confluence pages. This includes file
  paths, report names, script names, canvas files, or any other artifact that lives in a
  workbench or dotfiles repo. These references are meaningless to other readers and leak internal
  tooling structure.
- Instead, inline the actual findings, numbers, tables, and reasoning directly into the ticket or
  page so it stands on its own. The local artifact is the working copy; the shared content is the
  record and must be self-contained.

## When Stuck

- If a task is ambiguous, would require an irreversible action, or is blocked on missing
  information, stop and ask a clarifying question or propose a short plan instead of guessing.
- Before declaring a task done, verify it: run the relevant tests/build/lint and confirm the
  behavior actually changed, rather than assuming success.

## Git & Commits

- Never auto-add the agent's name as a co-author in commit messages.
- Prefix every commit subject with the component the commit updates. Write it as
  `<component>: <summary>`. The component is one of these:
  - A session folder name, such as `agentic-ai-wiki` for `sessions/agentic-ai-wiki/`.
  - A file or config name, such as `AGENTS.md` or `claude settings`.
- Each commit updates exactly one component. When a change spans several components, split it
  into one commit per component. Never club them into a single commit.
- If the right component name is unclear, ask before committing.
- Never push a commit whose subject lacks a component prefix. Fix the message first.
- Write the whole commit message in lowercase, prefix and body included. Keep capitals only
  where lowercase would be wrong: proper nouns (Azure, Jira, Notion), acronyms (ADO, SQL,
  PR), ticket keys (ABC-123), and identifiers that are case-sensitive (file names, code
  symbols, branch names).
- Examples: `agentic-ai-wiki: record the prefill and decode deep dive`,
  `AGENTS.md: require a component prefix on every commit`.
- Never manually modify `CHANGELOG.md` files or any file marked as auto-generated.

## Writing Quality (Exploratory & Narrative Output)

Applies to any prose an agent writes for a human to read as narrative: investigation
write-ups, findings summaries, report narratives, design discussions, explanations, and
PR or commit rationale. It does not apply to code, log output, or literal command transcripts.

Write for a Level 100 reader: someone with foundational knowledge of the domain but no deep
context on this specific system or investigation. Assume they are competent but new to the
details. The goal is prose that is clear, unambiguous, and easy to read on the first pass.

- One idea per sentence. Keep sentences short (aim for under about 25 words). If a sentence
  needs a second independent clause bolted on to work, split it into two sentences.
- Do not join independent clauses with a dash to extend a thought. A dash used to tack a
  second half onto a sentence is a signal to start a new sentence instead. (Em dashes are
  already banned under Formatting; this rule also covers the plain "-" used as a joiner.)
- Do not use the "X, not Y" contrast template, nor its variants ("not just X, but Y", "it
  isn't X, it's Y", "less about X, more about Y"). State the point directly. When a real
  contrast matters, describe both sides in plain sentences without the antithesis pattern.
- Say each thing once and plainly. Avoid the reflexive rule of three (three adjectives,
  three examples, three parallel phrases) unless exactly three things are true and each one
  carries its own weight. Prefer one or two.
- Define or drop jargon and acronyms on first use. If a term assumes the reader already knows
  this system, either explain it in a short clause or rephrase it in everyday words.
- Prefer the active voice and name the actor ("the deploy step reads the config"), not the
  passive abstraction ("the config is read").
- Be specific. Prefer concrete nouns and exact numbers over vague quantifiers such as
  "several", "significant", or "a number of". If you mean three, write three.
- Cut filler and throat-clearing: "it's worth noting", "importantly", "at the end of the
  day", "in order to" (use "to"), and hedges that add no information.
- Lead with the answer, then the support, so a Level 100 reader gets the conclusion before
  the detail.
- Do not bloat the output. Clarity and concision are the objective. Breaking one idea into
  several short sentences to make it clearer is fine and preferred over cramming. Adding more
  material is not: no restating the same point in different words, no padding, no filler
  sections, no recap of what was just said. If a shorter version says the same thing as
  clearly, use the shorter version.

## Times

These apply to all output: chat replies, reports, tickets, pages, commit messages and pull
request descriptions.

- **Show every time in Pacific (British Columbia) time too.** Every time reported keeps the time
  zone of its source (UTC, Eastern, or another) and adds the Pacific (British Columbia) equivalent
  beside it, labelled PCT. Write "2026-11-10 16:29 UTC (09:29 PCT)" or "06:00 EST (04:00 PCT)". A
  time already in PCT needs no second value. British Columbia is on UTC-7 all year, so PCT is
  always UTC-7. Never use PST, PDT or a winter UTC-8 offset. Eastern time still changes with
  daylight saving: PCT is ET minus 2 hours during EST (UTC-5) and ET minus 3 hours during EDT
  (UTC-4). This machine's Windows zone is `British Columbia Standard Time`; for an exact
  conversion use `[TimeZoneInfo]::ConvertTimeFromUtc($utc, (Get-TimeZone))`, and read a printed
  offset such as `-07:00` literally.

## Formatting

- Never use the em dash (U+2014) in generated text. Use a plain dash "-" instead.
