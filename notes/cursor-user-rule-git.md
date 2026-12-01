# Cursor User Rule — Git (WSL + Windows)

## Paste into Cursor

1. Open **Cursor Settings** (e.g. `Ctrl + ,`).
2. Go to **Rules** → **User Rules** (global rules for all projects).
3. Paste the paragraph below (single block).

---

## Rule text (one paragraph)

When discussing Git, assume I use both **Git for Windows** and **Git in WSL (Ubuntu)** on the same PC, often with **HTTPS** remotes including **Azure DevOps**; call out **credential helper** parity (Git Credential Manager in WSL or Linux GCM), ensure **Git LFS** is installed with `git lfs install` in WSL when the repo uses LFS, align **line endings** with `.gitattributes` and `core.autocrlf`, and for commands or troubleshooting prefer the cheatsheet in my dotfiles repo at `notes/git-wsl-windows-cheatsheet.md` (I can @-mention that file in chat).

---

## Absolute path (this machine)

`%USERPROFILE%\source\repos\dotfiles-personal\notes\git-wsl-windows-cheatsheet.md`
