# dotfiles

Personal configuration and agent tooling for a Windows machine: global instructions and skills for
AI coding agents (Claude Code, Cursor), a terminal code-review setup, and notes.

This repo is public and holds only what is true on any job. An employer's rules and skills live in
a separate private **overlay** repo that adds to this one and is deleted when the job ends.

## Contents

| Path | Purpose |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Base layer of the global agent instructions: engineering philosophy, guardrails, git and writing rules, tooling notes, and where session records go. |
| [`CLAUDE.md`](CLAUDE.md) | `@AGENTS.md`, so Claude Code reads the base when working inside this repo. |
| [`skills/`](skills/) | Agent skills shared by Claude Code and Cursor (see below). |
| [`scripts/compose-agents.sh`](scripts/compose-agents.sh) | Builds Cursor's merged `AGENTS.md` from the base and any overlays. |
| [`scripts/leak-check.sh`](scripts/leak-check.sh) | Pre-push check that blocks private terms from reaching this public repo. |
| [`claude/`](claude/) | Claude Code status line (`statusline.js`) and user settings (`settings.json`). |
| [`wezterm/`](wezterm/), [`git/`](git/), [`lazygit/`](lazygit/), [`yazi/`](yazi/), [`glow/`](glow/) | Terminal code-review setup: WezTerm, the delta git pager, lazygit, yazi with a glow markdown previewer, glow style. See [notes/terminal-setup.md](notes/terminal-setup.md). |
| [`notes/`](notes/) | Reference notes: Git on Windows and WSL, Cursor shortcuts and user rule, terminal setup. |
| [`legacy/`](legacy/) | Front-end tooling configs from 2020-2021 (prettier, stylelint, csscomb, VS Code). Kept for reference; nothing loads them. |

### Skills

| Skill | Summary |
| --- | --- |
| [`session-startup`](skills/session-startup/) | Resumes a topic from a workbench repo: reads its session records, linked reports and tool notes, and checks the MCP servers the topic uses. |
| [`session-closeout`](skills/session-closeout/) | Writes the session record into a workbench repo and validates it. Ships the shared session tools in `scripts/` (index, validator, local-file inventory). |
| [`notion-cheatsheet-insert`](skills/notion-cheatsheet-insert/) | Adds rows to personal Notion cheat-sheet pages. Page IDs stay in a git-ignored `reference.local.md`. |
| [`change-to-review`](skills/change-to-review/) | Takes a coding task from analysis to a self-reviewed local commit. It sorts the task by type, then runs the [agent-skills](https://github.com/addyosmani/agent-skills) workflows in order. Needs the agent-skills plugin. |

A **workbench** is a repo with a `sessions/` folder and a `workbench.config.json` that tells the
session tools its reference patterns, links and MCP probes.

## How the layers load

```text
~/.claude/CLAUDE.md            machine-local, in no repo
  @<repos>/dotfiles-personal/AGENTS.md     base (this repo)
  @<repos>/<employer-dotfiles>/AGENTS.md   overlay (private; delete the line on leaving)

<repos>/AGENTS.md              generated for Cursor by scripts/compose-agents.sh
```

Where the base and an overlay conflict, the stricter rule wins.

## Setup (new Windows machine)

Clone to `%USERPROFILE%\source\repos\dotfiles-personal`. Junctions and hardlinks need the repo and
`%USERPROFILE%` on the same NTFS volume; neither needs admin rights.

1. **Global instructions for Claude Code.** Create `%USERPROFILE%\.claude\CLAUDE.md` containing
   the import lines above (base first, then any overlay).
2. **Global instructions for Cursor.** In Git Bash:

   ```bash
   scripts/compose-agents.sh ~/source/repos/AGENTS.md ~/source/repos/dotfiles-personal/AGENTS.md [overlay...]
   ```

   Re-run it after editing the base or an overlay.
3. **Skills.** Link each skill into both agents (PowerShell):

   ```powershell
   foreach ($skill in 'session-startup','session-closeout','notion-cheatsheet-insert','change-to-review') {
     $target = "$env:USERPROFILE\source\repos\dotfiles-personal\skills\$skill"
     foreach ($dir in "$env:USERPROFILE\.claude\skills", "$env:USERPROFILE\.cursor\skills") {
       New-Item -ItemType Directory -Force $dir | Out-Null
       cmd /c mklink /J "$dir\$skill" "$target"
     }
   }
   ```

   Then recreate `skills/notion-cheatsheet-insert/reference.local.md` from the template in its
   `reference.md`.
4. **Claude Code status line and settings.** Hardlink the status line and copy the settings. The
   settings file is copied because Claude Code rewrites it often; sync changes back by hand.

   ```text
   fsutil hardlink create "%USERPROFILE%\.claude\statusline.js" "%USERPROFILE%\source\repos\dotfiles-personal\claude\statusline.js"
   copy "%USERPROFILE%\source\repos\dotfiles-personal\claude\settings.json" "%USERPROFILE%\.claude\settings.json"
   ```

5. **Terminal.** Follow [notes/terminal-setup.md](notes/terminal-setup.md). Run it from WezTerm or
   a normal terminal, not from inside the Claude desktop app, which redirects `AppData` writes.
6. **Leak check.** Create the machine-local blocklist at `~/.config/dotfiles/leak-blocklist.txt`
   (one regex per line) and install the hook:

   ```bash
   printf '#!/bin/sh\nexec "$(git rev-parse --show-toplevel)/scripts/leak-check.sh" --hook\n' > .git/hooks/pre-push
   ```

   The blocklist never goes in this repo, because listing private terms would publish them.

## Remotes

Push and pull through the `github.com-personal` SSH host alias
(`git@github.com-personal:dhrubach/dotfiles.git`) with a repo-local noreply `user.email`.

## License

[MIT](LICENSE)
