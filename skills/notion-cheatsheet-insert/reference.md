# Notion cheat-sheet insert - reference

## Page registry (kept local)

The real page IDs live in `reference.local.md` next to this file. It is git-ignored, so each
machine keeps its own copy. Create it from this template:

```markdown
# Notion cheat-sheet page registry (local, git-ignored)

| Page | Notion page ID | URL |
| --- | --- | --- |
| Keyboard Shortcuts (personal) | `<page-id>` | https://app.notion.com/p/<page-id-without-dashes> |
| Notes - Development | `<page-id>` | https://app.notion.com/p/<page-id-without-dashes> |

Parent wiki (context only): `<database-id>`
```

If a fetch 404s or the title moved, `notion-search` for the exact title and update the local
registry.

## Keyboard Shortcuts (personal)

### Existing tool sections

- VS Code
- Wezterm
- Windows
- Candidates (parking lot: Tool / Shortcut / Action / Trying because)
- Category catalogue (lozenge legend; do not put data rows here)

Jump uses Notion `<table_of_contents/>` under **Jump**. Do not recreate manual `#anchor` bullet lists.

### Category catalogue (apply exactly one)

| Category | Lozenge markdown |
| --- | --- |
| Edit | `<span color="green_bg">Edit</span>` |
| Multitask / Windows | `<span color="purple_bg">Multitask / Windows</span>` |
| Navigate | `<span color="blue_bg">Navigate</span>` |
| Search / Find | `<span color="yellow_bg">Search / Find</span>` |
| Tool-specific | `<span color="orange_bg">Tool-specific</span>` |

### Category heuristics

| Kind of binding | Typical category |
| --- | --- |
| Move focus / go to tab / go to file region | Navigate |
| Toggle panels, tabs, splits, windows | Multitask / Windows |
| Find, command palette, search | Search / Find |
| Text editing, clipboard in editor | Edit |
| Feature unique to the tool (markdown preview, agent UI, ...) | Tool-specific |

### Row template

```html
<tr>
<td>`SHORTCUT`</td>
<td>ACTION</td>
<td>CONTEXT_OR_EMPTY</td>
<td>CATEGORY_SPAN</td>
</tr>
```

Empty Wezterm/Windows placeholder rows (all blank `<td></td>`) should be replaced when adding the first real row.

### Adding a new tool section

Only when the user asks:

1. Add `## ToolName` after the last tool section (before Candidates).
2. One official-docs link line.
3. Empty or first-row table with Shortcut / Action / Context / Category.
4. TOC updates automatically via Jump.

## Notes - Development

### Top-level cheat sheets

| Heading | Purpose |
| --- | --- |
| `# <span color="green">**Git CheatSheet**</span>` | Git Task/Command tables |
| `# <span color="green">**Shell CheatSheet**</span>` | Bash Task/Command tables |

### Shell subsections (brown)

- Navigation
- Files
- Inspect & search
- Bash shell
- Process

### Git subsections (brown), examples already on the page

- Remotes & branches
- Reset local branch to match remote
- Config
- Log (graph + dates)

Create a new brown `##` subsection only if the user asks and no existing one fits.

### Row template

```html
<tr>
<td>TASK</td>
<td>`command` or `cmd1` then `cmd2` or `alt`</td>
</tr>
```

Match colgroup widths used nearby (`300` / `496`) when creating a new table.

### Shell scope reminders

- Portable bash (Git Bash + WSL)
- No network/disk rows unless user asks
- No Git commands in Shell CheatSheet

## Notion edit tips

1. Always fetch before edit; use exact strings from the fetch for `old_str`.
2. Surgical `update_content` > full-page `replace_content`.
3. If a row with backticks fails to match, widen the unique snippet or replace the whole tool table.
4. After insert, fetch once and verify the new row appears under the intended heading.
