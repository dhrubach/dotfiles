# Terminal setup (WezTerm + review tools)

How to rebuild the terminal-based code review setup on a new Windows machine. WezTerm is the terminal. Code files, markdown, and git diffs are reviewed inside it with bat, delta, lazygit, yazi, and glow.

Last verified: 2026-10-01 on Windows 11 x64.

## Tools

| Tool | Purpose | winget ID | Version |
|------|---------|-----------|---------|
| WezTerm | Terminal emulator | `wez.wezterm` | 20240203-110809-5046fc22 |
| Git for Windows | git, plus Git Bash, `less`, and `file.exe` used by the tools below | `Git.Git` | 2.53.0 |
| glow | Renders markdown in the terminal | `charmbracelet.glow` | 3.0.0 |
| bat | `cat` with syntax highlighting and line numbers | `sharkdp.bat` | 0.26.1 |
| delta | Pager for git diffs (side-by-side, syntax highlighting) | `dandavison.delta` | 0.19.2 |
| lazygit | Full-screen git UI for browsing, staging, and committing | `JesseDuffield.lazygit` | 0.65.1 |
| yazi | File manager with a preview pane (also installs `ya`, its package manager) | `sxyazi.yazi` | 26.9.1 |
| fzf | Fuzzy finder | `junegunn.fzf` | 0.74.4 |
| ripgrep (`rg`) | Fast text search | `BurntSushi.ripgrep.MSVC` | 15.2.0 |

## Prerequisites

- **Windows 10 or 11, x64, with winget.** winget ships with the App Installer from the Microsoft Store.
- **Git for Windows installed per-user at `%LOCALAPPDATA%\Programs\Git`.** Two settings assume this path: `default_prog` in `wezterm/wezterm.lua` (Git Bash as the shell, built from `%LOCALAPPDATA%`) and the `YAZI_FILE_ONE` environment variable. If Git lives somewhere else, update both.
- **FiraCode Nerd Font, installed per-user.** `wezterm.lua` asks for it by name. The font files live in `%LOCALAPPDATA%\Microsoft\Windows\Fonts`. Download it from the Nerd Fonts releases on GitHub (`ryanoasis/nerd-fonts`, `FiraCode.zip`), then right-click the `.ttf` files and choose **Install**.
- **This repo cloned to `%USERPROFILE%\source\repos\dotfiles-personal`.** The git include path and the hardlink commands below assume it. Hardlinks also require the repo and `%USERPROFILE%` to be on the same NTFS volume.

## Install and config locations

winget installs every tool except WezTerm under `%LOCALAPPDATA%\Microsoft\WinGet\Packages\<winget ID>_Microsoft.Winget.Source_8wekyb3d8bbwe\`. It adds a link to each executable in `%LOCALAPPDATA%\Microsoft\WinGet\Links\`, which winget puts on the user PATH.

| Tool | Install directory | Config file the tool reads | Source in this repo |
|------|-------------------|----------------------------|---------------------|
| WezTerm | `C:\Program Files\WezTerm` | `%USERPROFILE%\.config\wezterm\wezterm.lua` | `wezterm/wezterm.lua` (hardlink) |
| Git | `%LOCALAPPDATA%\Programs\Git` | `%USERPROFILE%\.gitconfig` | `git/delta.gitconfig` (pulled in by `[include]`) |
| glow | `...\charmbracelet.glow_...\glow_3.0.0_Windows_x86_64\` | `%LOCALAPPDATA%\glow\Config\glow.yml` | `glow/glow.yml` (hardlink) |
| bat | `...\sharkdp.bat_...\bat-v0.26.1-x86_64-pc-windows-msvc\` | `%APPDATA%\bat\config` (not created; defaults are used) | none |
| delta | `...\dandavison.delta_...\delta-0.19.2-x86_64-pc-windows-msvc\` | `[delta]` section of git config | `git/delta.gitconfig` |
| lazygit | `...\JesseDuffield.lazygit_...\` | `%LOCALAPPDATA%\lazygit\config.yml` | `lazygit/config.yml` (hardlink) |
| yazi | `...\sxyazi.yazi_...\yazi-x86_64-pc-windows-msvc\` | `%APPDATA%\yazi\config\yazi.toml` and `%APPDATA%\yazi\config\plugins\` | `yazi/yazi.toml`, `yazi/plugins/glow.yazi/main.lua` (hardlinks) |
| fzf | `...\junegunn.fzf_...\` | none | none |
| ripgrep | `...\BurntSushi.ripgrep.MSVC_...\ripgrep-15.2.0-x86_64-pc-windows-msvc\` | none | none |

`lazygit --print-config-dir` and `bat --config-file` print the config paths each tool expects.

## What each config does

- **`wezterm/wezterm.lua`**: font, colours, and tab bar. It starts Git Bash as the shell. Custom keys: `Ctrl+Shift+H` / `Ctrl+Shift+V` split the pane, `Ctrl+Shift+W` closes it, `Ctrl+Shift+G` opens lazygit in a split on the right, and `Ctrl+Shift+Y` opens yazi in a split below.
- **`git/delta.gitconfig`**: makes delta git's pager, with side-by-side view, line numbers, and `n`/`N` to jump between files. It also sets the `zdiff3` merge conflict style.
- **`lazygit/config.yml`**: renders diffs in lazygit through delta. lazygit 0.65 uses `git.diffRenderers` for this. Older guides show `git.paging`, which no longer exists.
- **`yazi/yazi.toml`**: previews `*.md` files with the local `glow` plugin.
- **`yazi/plugins/glow.yazi/main.lua`**: a local copy of `Reledia/glow.yazi` (MIT), patched for yazi 26.x. The upstream plugin calls `ya.mgr_emit`, `ya.preview_widgets`, and `Command():args`, which yazi 26.x removed. Do not install it with `ya pkg add`. `ya pkg upgrade` does not manage this local copy.
- **`glow/glow.yml`**: glow style (`dracula`), 120-column width, and line numbers.
- **`YAZI_FILE_ONE` user environment variable**: points yazi at Git's `file.exe`. yazi uses it to detect file types. Without it, yazi shows "Cannot find `file` to detect the file's MIME type".

## Setup steps

Run these from WezTerm or a normal Windows terminal. Do not run them from the Claude desktop app (see [Gotchas](#gotchas)).

1. Install the tools:

   ```
   winget install --id wez.wezterm --exact
   winget install --id Git.Git --exact
   winget install --id charmbracelet.glow --exact
   winget install --id sharkdp.bat --exact
   winget install --id dandavison.delta --exact
   winget install --id JesseDuffield.lazygit --exact
   winget install --id sxyazi.yazi --exact
   winget install --id junegunn.fzf --exact
   winget install --id BurntSushi.ripgrep.MSVC --exact
   ```

2. Install FiraCode Nerd Font (see [Prerequisites](#prerequisites)).

3. Link the configs into place (in `cmd`). `fsutil hardlink create` fails if the target file already exists. Delete or rename any existing file first.

   ```
   set DOT=%USERPROFILE%\source\repos\dotfiles-personal
   mkdir "%USERPROFILE%\.config\wezterm" "%LOCALAPPDATA%\lazygit" "%LOCALAPPDATA%\glow\Config" "%APPDATA%\yazi\config\plugins\glow.yazi"
   fsutil hardlink create "%USERPROFILE%\.config\wezterm\wezterm.lua" "%DOT%\wezterm\wezterm.lua"
   fsutil hardlink create "%LOCALAPPDATA%\lazygit\config.yml" "%DOT%\lazygit\config.yml"
   fsutil hardlink create "%LOCALAPPDATA%\glow\Config\glow.yml" "%DOT%\glow\glow.yml"
   fsutil hardlink create "%APPDATA%\yazi\config\yazi.toml" "%DOT%\yazi\yazi.toml"
   fsutil hardlink create "%APPDATA%\yazi\config\plugins\glow.yazi\main.lua" "%DOT%\yazi\plugins\glow.yazi\main.lua"
   ```

4. Add the delta include to `%USERPROFILE%\.gitconfig`:

   ```
   git config --global include.path "~/source/repos/dotfiles-personal/git/delta.gitconfig"
   ```

5. Set the yazi environment variable (in PowerShell):

   ```
   [Environment]::SetEnvironmentVariable('YAZI_FILE_ONE', "$env:LOCALAPPDATA\Programs\Git\usr\bin\file.exe", 'User')
   ```

6. Close every WezTerm window and reopen WezTerm so it picks up the new PATH and environment variable.

## Verify

- `git diff` in any repo with changes shows delta's side-by-side view.
- `git config --global --includes --show-origin core.pager` reports `delta` from `git/delta.gitconfig`.
- `Ctrl+Shift+G` in a repo opens lazygit, and its diff panel shows delta styling.
- `Ctrl+Shift+Y` opens yazi. Selecting a `.md` file shows a glow-rendered preview with no MIME-type error.
- `fsutil hardlink list "%USERPROFILE%\source\repos\dotfiles-personal\lazygit\config.yml"` lists both paths. Repeat for each hardlinked file.

## Gotchas

- **The Claude desktop app redirects writes to `AppData`.** It runs as a packaged (MSIX) app. Files that it or its child processes create under `%APPDATA%` or `%LOCALAPPDATA%` land in `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\` instead. Programs started from WezTerm cannot see that location. Run the setup steps from WezTerm. Paths outside `AppData` are not affected, such as `%USERPROFILE%\.gitconfig`, `%USERPROFILE%\.config\`, and this repo.
- **Some editors break hardlinks.** An editor that saves by writing a new file and renaming it replaces the link with a separate copy. After editing a hardlinked config, run `fsutil hardlink list` on it. If only one path is listed, delete the live copy and re-run its `fsutil hardlink create` line.
- **`bat` and `delta` need `less` for scrolling.** Git Bash has it on PATH. In `cmd` or PowerShell, add `%LOCALAPPDATA%\Programs\Git\usr\bin` to PATH or set `BAT_PAGER` and `DELTA_PAGER` to the full path of `less.exe`.
