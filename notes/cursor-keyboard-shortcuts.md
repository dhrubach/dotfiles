# Cursor keyboard shortcuts

Personal cheat sheet for the **Cursor IDE** and **Agents Window** (Windows / Linux defaults).

**Load into Cursor:** `@notes/cursor-keyboard-shortcuts.md` or open this file beside the editor while working.

**Mac:** swap `Ctrl` → `Cmd`, `Alt` → `Opt`. Remap anytime with `Ctrl + R` then `Ctrl + S` (or Command Palette → `Preferences: Open Keyboard Shortcuts`).

---

## Start here

| Shortcut | Action |
|----------|--------|
| `Ctrl + I` / `Ctrl + L` | Toggle AI sidepanel |
| `Ctrl + E` | Toggle Agent layout |
| `Ctrl + K` | Inline edit (editor) |
| `Ctrl + .` | Mode menu (Agent / Ask / …) |
| `Ctrl + Shift + P` → **Open Agents Window** | Open Agents Window |

---

## Essentials

| Shortcut | Action |
|----------|--------|
| `Ctrl + I` / `Ctrl + L` | Toggle AI sidepanel |
| `Ctrl + E` | Toggle Agent layout |
| `Ctrl + K` | Inline edit (editor) / search transcripts (Agents Window) |
| `Ctrl + .` | Mode menu (Agent / Ask / …) |
| `Ctrl + /` | Cycle AI models |
| `Shift + Tab` | Rotate Agent modes |
| `Tab` | Accept Tab suggestion |
| `Ctrl + Shift + P` | Command palette |

---

## Chat & Agent input (sidepanel)

| Shortcut | Action |
|----------|--------|
| `Enter` | Send / nudge (default) |
| `Ctrl + Enter` | Queue message |
| `Ctrl + Enter` (while typing) | Force send |
| `Ctrl + Shift + Backspace` | Cancel generation |
| `Ctrl + Enter` (on diffs) | Accept all changes |
| `Ctrl + Backspace` | Reject all changes |
| `Ctrl + N` / `Ctrl + R` | New chat |
| `Ctrl + T` | New chat tab |
| `Ctrl + [` / `]` | Previous / next chat |
| `Ctrl + W` | Close chat |
| `Esc` | Unfocus input |
| `Tab` | Cycle to next message |

---

## Agents Window (Cursor 3+)

| Shortcut | Action |
|----------|--------|
| `Ctrl + Shift + P` → **Open Agents Window** | Open Agents Window |
| `Ctrl + Shift + P` → **Open IDE** | Return to classic editor |
| `Ctrl + K` | Search past agent transcripts |
| `Ctrl + F` | Find within a conversation |
| `Ctrl + P` | Quick-open a file |
| `Ctrl + Shift + F` | Search across files |
| `Ctrl + Shift + M` | Toggle right-panel fullscreen |
| `Ctrl + M` (hold) | Voice input (release to transcribe) |
| `Ctrl + Shift + D` | Toggle Design Mode |
| `Shift + drag` | Select UI area (Design Mode) |
| `Ctrl + L` | Add element to chat (Design Mode) |
| `Alt + click` | Add element to input (Design Mode) |

---

## Inline edit & Tab

| Shortcut | Action |
|----------|--------|
| `Ctrl + K` | Open inline edit |
| `Ctrl + Shift + K` | Toggle input focus / add selection to Edit |
| `Enter` | Submit edit |
| `Ctrl + Shift + Backspace` | Cancel |
| `Alt + Enter` | Ask quick question |
| `Ctrl + →` | Accept next word of suggestion |

---

## Context & selection

| Shortcut | Action |
|----------|--------|
| `@` | @-mention files, folders, docs, web, … |
| `/` | Slash commands in chat |
| `Ctrl + Shift + L` | Add selection to Chat |
| `Ctrl + L` (with selection) | Add selection to new chat |
| `Ctrl + M` | Toggle file reading strategies |
| `Ctrl + Enter` (in chat) | Search codebase in chat |
| Copy → `Ctrl + V` | Paste as code reference context |
| Copy → `Ctrl + Shift + V` | Paste as plain text context |

---

## Terminal AI

| Shortcut | Action |
|----------|--------|
| `Ctrl + K` | Open terminal prompt bar |
| `Ctrl + Enter` | Run generated command |
| `Esc` | Accept command into terminal |
| Ctrl + \` | Toggle terminal panel |

---

## Everyday editor (VS Code heritage)

| Shortcut | Action |
|----------|--------|
| `Ctrl + P` | Quick open file |
| `Ctrl + Shift + P` | Command palette |
| `Ctrl + B` | Toggle primary sidebar |
| `Ctrl + J` | Toggle panel |
| `Ctrl + \` | Split editor |
| `Ctrl + F` | Find in file |
| `Ctrl + Shift + F` | Find in files |
| `Ctrl + D` | Add next occurrence to multi-cursor |
| `Alt + ↑` / `↓` | Move line up / down |
| `Shift + Alt + F` | Format document |
| `Ctrl + Shift + E` | Explorer |
| `Ctrl + Shift + G` | Source Control |
| `Ctrl + ,` | VS Code / general settings |
| `Ctrl + Shift + J` | Cursor settings |

---

## Customize

Cursor moved the two-step chord leader because `Ctrl + K` is inline edit:

1. Press `Ctrl + R` then `Ctrl + S`, **or** Command Palette → `Preferences: Open Keyboard Shortcuts`
2. Search for the command
3. Click the pencil, press your keys, press Enter to save

---

## Sources

- [Keyboard Shortcuts](https://cursor.com/docs/configuration/kbd)
- [Keyboard shortcuts (help)](https://cursor.com/help/customization/keyboard-shortcuts)
- [Agents Window](https://cursor.com/docs/agent/agents-window)

Defaults as of Jul 2026. Your bindings may differ if remapped.
