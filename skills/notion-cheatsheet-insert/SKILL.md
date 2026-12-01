---
name: notion-cheatsheet-insert
description: >-
  Inserts keyboard shortcuts or shell/git commands into personal Notion
  cheat-sheet pages (Keyboard Shortcuts or Notes - Development). Looks up
  official docs when needed, matches each page's table format, and applies
  category lozenges for shortcuts. Use when the user asks to add a shortcut,
  add a shell command, update a cheat sheet, or insert rows into those Notion
  wiki pages.
disable-model-invocation: false
---

# Notion cheat-sheet insert

Quickly append rows to personal Notion reference pages. Prefer this skill over
ad-hoc Notion edits for shortcuts and commands.

## When to use

- User wants to **add / insert** a keyboard shortcut or shell/git command
- User names a tool section (VS Code, Wezterm, Windows, Shell, Git, ...)
- User points at the Keyboard Shortcuts or Notes - Development wiki pages

## Prerequisites

1. Notion MCP ready and authenticated (probe with `notion-get-self`).
2. Before MCP calls, read tool schemas (`notion-fetch`, `notion-update-page`,
   `notion-search` as needed).
3. Page IDs: `reference.local.md` in this skill's folder. It is git-ignored
   because the IDs belong to one person's workspace. If it is missing, run
   `notion-search` for the exact titles "Keyboard Shortcuts (personal)" and
   "Notes - Development", then create `reference.local.md` from the template
   in [reference.md](reference.md).
4. Column layouts and category lozenges: [reference.md](reference.md).

## Route the request

| User intent | Target page | Section |
| --- | --- | --- |
| Keyboard shortcut for an app/OS | Keyboard Shortcuts (personal) | Tool heading (VS Code, Wezterm, Windows, ...) |
| Shell / bash command | Notes - Development | **Shell CheatSheet** subsection |
| Git command | Notes - Development | **Git CheatSheet** subsection |
| Cursor-only shortcut | Keyboard Shortcuts | Add **Cursor** section only if enough Cursor-only rows; else ask |

If target page or section is ambiguous, ask once. Do not invent a new tool
section unless the user asks for one.

## Workflow

Copy and track:

```
Insert progress:
- [ ] 1. Resolve target page + section
- [ ] 2. Collect fields (ask for missing)
- [ ] 3. Look up official action text when unknown
- [ ] 4. Fetch page; locate exact table markdown
- [ ] 5. Insert row(s) via update_content
- [ ] 6. Re-fetch; confirm; reply with link + summary
```

### 1. Collect fields

**Keyboard shortcut row**

| Field | Required | Notes |
| --- | --- | --- |
| Tool section | Yes | e.g. VS Code, Wezterm, Windows |
| Shortcut keys | Yes | Windows default; chord style `Ctrl+K Ctrl+S` |
| Action | Prefer docs | Short verb phrase from official docs when possible |
| Context | Optional | Mode, caveats, related keys |
| Category | Yes | One catalogue lozenge (see reference) |

**Shell / Git command row**

| Field | Required | Notes |
| --- | --- | --- |
| Cheat sheet | Yes | Shell or Git |
| Subsection | Yes | Match existing brown headings |
| Task | Yes | What the user is trying to do |
| Command | Yes | Inline code; use `then` / `or` like existing rows |

If the user only gives keys or a command, infer Action/Task from docs or ask.

### 2. Look up usage (when needed)

| Tool | Prefer |
| --- | --- |
| VS Code / Cursor-shared | https://code.visualstudio.com/docs/reference/default-keybindings |
| Wezterm | https://wezterm.org/config/default-keys.html |
| Windows | https://support.microsoft.com/windows/keyboard-shortcuts-in-windows-dcc61a57-8ff0-cffe-9796-cb9706c75eec |
| Bash | man pages / bash help; keep portable for Git Bash + WSL |

Do not invent action text when a docs lookup is straightforward.

### 3. Edit Notion

1. `notion-fetch` the target page ID from `reference.local.md`.
2. Find the tool/subsection table. Match **exact** existing markdown (Notion is
   picky about whitespace and broken inline code).
3. Prefer `notion-update-page` with `command: update_content`:
   - Insert a new `<tr>...</tr>` **before** `</table>` of that section, or
     replace an empty placeholder row if present.
4. Avoid `replace_content` for the whole page unless a surgical edit fails.
5. Backtick-in-shortcut pitfall: write `Ctrl+Backtick` instead of nesting `` ` ``
   inside inline code.
6. Re-fetch; confirm the new row; return the page URL and a one-line summary.

### 4. Formatting rules (must match page)

**Keyboard Shortcuts** - columns: Shortcut | Action | Context | Category

```html
<tr>
<td>`Ctrl+Shift+T`</td>
<td>Spawn new tab</td>
<td>`SpawnTab="CurrentPaneDomain"`</td>
<td><span color="purple_bg">Multitask / Windows</span></td>
</tr>
```

**Notes - Development (Shell / Git)** - columns: Task | Command  
Headings: `# <span color="green">**...**</span>` / `## <span color="brown">**...**</span>`  
Tables: `header-row`, Task/Command, `or` / `then` between alternatives.

```html
<tr>
<td>Print working directory</td>
<td>`pwd`</td>
</tr>
```

Full templates and category colours: [reference.md](reference.md).

## Soft rules (from the pages)

- Shortcuts: personal high-frequency only; soft cap ~12-15 per tool.
- Platform default: Windows.
- Cursor mostly matches VS Code. Do not duplicate shared bindings into a Cursor
  section unless the user has Cursor-specific ones.
- Shell sheet: no network/disk utilities unless the user explicitly asks.
- Shell sheet: no Git rows (use Git CheatSheet).

## Reply shape

- Page link
- Section updated
- Rows added (shortcut/command + action/task)
- Docs source used (if any)
- Anything skipped or needs user confirmation
