# Git: WSL + Windows cheatsheet

Personal reference for **Git for Windows** and **Git in WSL (Ubuntu)** on the same machine (HTTPS, Azure DevOps).

**Load into Cursor:** `@notes/git-wsl-windows-cheatsheet.md` or attach this file at the start of a Git-focused chat.

**Cursor User Rule:** Copy the paragraph from [`cursor-user-rule-git.md`](cursor-user-rule-git.md) into **Cursor Settings → Rules → User Rules**.

---

## WSL vs Windows Git — quick checklist

1. **HTTPS credentials:** WSL needs a `credential.helper` (e.g. Windows `git-credential-manager.exe` or GCM for Linux); otherwise every `fetch` / `ls-remote` prompts.
2. **Git LFS:** Install `git-lfs` in WSL and run `git lfs install` so `filter.lfs.*` matches Windows; repos using LFS will otherwise get pointer files or inconsistent checkouts.
3. **Line endings:** Align `core.autocrlf` / `core.eol` with **`.gitattributes`** and team policy to avoid mass `git status` noise across environments.
4. **Same clone, two gits:** Local `.git/config` is shared if you use one working tree; **system** `gitconfig` differs (Windows `etc/gitconfig` vs Linux `/etc/gitconfig` and `~/.gitconfig`).
5. **Azure DevOps HTTPS:** Keep `usehttppath=true` set for the Azure DevOps host (`credential.<host-url>.usehttppath`) in both environments if you use it.

---

## New local repo and GitHub

### Create a Git-enabled repo locally

| Task | Command |
|------|---------|
| New folder + init (`main`) | `mkdir <project> && cd <project> && git init -b main` |
| Init in existing folder | `cd <project> && git init -b main` |
| First commit | `git add .` then `git commit -m "Initial commit"` |

`git init` only enables Git locally; it does **not** create a repo on GitHub.

### Link to GitHub and push

1. On GitHub ([new repository](https://github.com/new)), create an **empty** repo (same name as your folder, e.g. `dotfiles`). Do **not** add README, `.gitignore`, or license if you already have local commits.
2. Use the **repository** URL, not your profile URL: `https://github.com/<user>/<repo>.git`.

| Task | Command |
|------|---------|
| Add remote | `git remote add origin https://github.com/<user>/<repo>.git` |
| Change remote URL | `git remote set-url origin https://github.com/<user>/<repo>.git` |
| Verify remote | `git remote -v` |
| First push (set upstream) | `git push -u origin main` |

HTTPS push uses **Git Credential Manager** on Windows (`credential.helper manager`); sign in when prompted. If you see `Repository not found`, the GitHub repo may not exist yet or you may not be authenticated as the owning user.

**Optional (GitHub CLI):** `gh repo create <user>/<repo> --private --source=. --remote=origin --push`

---

## Remotes and branches

| Task | Command |
|------|---------|
| List remote-tracking branches (after fetch) | `git fetch origin` then `git branch -r` |
| List branches on the server | `git ls-remote --heads origin` |
| Checkout from remote | `git fetch origin` then `git checkout <branch>` or `git switch <branch>` |
| Explicit tracking branch | `git fetch origin` then `git checkout -b <branch> origin/<branch>` |
| Update refs only | `git fetch origin` |

---

## Remote URL and auth

### Remote URL

| Task | Command |
|------|---------|
| All remotes (fetch + push URLs) | `git remote -v` |
| One remote (e.g. `origin`) | `git remote get-url origin` |
| Same via config | `git config --get remote.origin.url` |

### Auth mechanism (HTTPS vs SSH + credentials)

Git does not store a single “auth type” field. Infer from the **remote URL** and **credential** config.

| What | How |
|------|-----|
| **HTTPS vs SSH** | `git remote -v`: `https://...` → HTTPS; `git@host:...` or `ssh://...` → SSH |
| **Credential helper** (HTTPS; e.g. GCM on Windows) | `git config --show-origin --get-regexp '^credential\.'` |
| **Helper only** | `git config --show-origin --get-all credential.helper` |

On Windows Git, system config often sets `credential.helper manager` (Git Credential Manager). WSL uses its own `/etc/gitconfig` and `~/.gitconfig`—run the same commands **inside WSL** to compare. Azure DevOps HTTPS may also set `usehttppath=true` for its host URL.

---

## Pull

| Task | Command |
|------|---------|
| Current branch | `git pull` or `git pull origin` |
| Named branch | `git pull origin <branch>` |

---

## Restore (`git restore`)

Discard changes to **tracked** files. Paths are relative to repo root (or `cd` there first).

| Task | Command |
|------|---------|
| One file | `git restore path/to/file` |
| Multiple files | `git restore file1 file2 path/to/file3` |
| All modified tracked files (whole repo) | `git restore .` |
| Everything under a directory | `git restore path/to/dir/` |
| Unstage only (keep edits on disk) | `git restore --staged file1` or `git restore --staged .` |
| Unstage **and** discard working tree (match `HEAD`) | `git restore --staged --worktree file1` or `git restore --staged --worktree .` |

`git restore .` does **not** remove untracked files; use `git clean -fd` when you intend that (see **Match remote exactly**). Older docs used `git checkout -- <paths>` for the same working-tree reset.

---

## Match remote exactly (destructive)

| Task | Command |
|------|---------|
| Discard local commits + tracked changes | `git fetch origin` then `git reset --hard origin/<branch>` |
| Remove untracked files/dirs | `git clean -fd` (after reset, if needed) |
| Remove untracked + ignored | `git clean -fdx` (careful) |
| Recreate local branch from remote | `git fetch origin` then `git checkout -B <branch> origin/<branch>` |

Back up first (`git branch backup/foo` or `git stash`) if you might need old work.

---

## Config

| Task | Command |
|------|---------|
| List effective config | `git config --list` / `git config -l` |
| List with file origins | `git config --list --show-origin` |
| By scope | `git config --system --list`, `--global --list`, `--local --list` |

---

## Log (graph + committer date)

Committer date is usually what you want for “when this landed” (including merges).

```bash
git log --graph --decorate --date=short \
  --pretty=format:"%C(auto)%h %d %s %C(blue)[%an] %Cgreen(%ar) %C(magenta)%cd"
```

| Placeholder | Meaning |
|-------------|---------|
| `%ar` | Author date, relative |
| `%cd` | Committer date (uses `--date`) |
| `%cI` | Committer date, strict ISO 8601 |
| Merges only | Add `--merges` |

---

## Git LFS in WSL (Ubuntu)

```bash
sudo apt update
sudo apt install git-lfs
git lfs install
git lfs version
```

In an existing clone, if needed: `git lfs pull`.

---

## Related doc

- [`cursor-user-rule-git.md`](cursor-user-rule-git.md) — one-paragraph **User Rule** to paste into Cursor.
