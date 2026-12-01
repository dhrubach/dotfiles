#!/usr/bin/env bash
# Block pushes that would publish private terms from this public repo.
#
# The blocklist lives OUTSIDE the repo, so the list of private terms is never published:
#   ${LEAK_BLOCKLIST:-~/.config/dotfiles/leak-blocklist.txt}
# One extended regex per line; blank lines and lines starting with # are ignored.
# Terms match as whole words, case-insensitive.
#
# Usage:
#   scripts/leak-check.sh --all     scan the working tree (tracked and untracked, not ignored)
#   scripts/leak-check.sh --hook    pre-push mode: reads "<lref> <lsha> <rref> <rsha>" on stdin and
#                                   scans the tree being pushed, plus every new commit's
#                                   message and diff (history becomes public too)
# Install as a hook:
#   printf '#!/bin/sh\nexec "$(git rev-parse --show-toplevel)/scripts/leak-check.sh" --hook\n' > .git/hooks/pre-push
set -uo pipefail

# Always scan the repo this script belongs to, whatever the caller's working directory.
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1

blocklist=${LEAK_BLOCKLIST:-$HOME/.config/dotfiles/leak-blocklist.txt}
if [ ! -f "$blocklist" ]; then
  echo "leak-check: blocklist not found at $blocklist; refusing to continue" >&2
  exit 1
fi
# Strip CR first: a blocklist saved on Windows has CRLF endings, and a trailing \r in each
# pattern would make every term unmatchable (the check would then pass everything).
pattern=$(tr -d '\r' < "$blocklist" | grep -vE '^[[:space:]]*(#|$)' | paste -sd'|' -)
[ -n "$pattern" ] || { echo "leak-check: blocklist is empty; refusing to continue" >&2; exit 1; }

found=0
# Call as: report LABEL < <(command). Process substitution keeps report in this shell;
# a pipeline (command | report) would run it in a subshell and lose found=1.
report() { # $1 = label; stdin = matches
  local out; out=$(cat)
  if [ -n "$out" ]; then
    found=1
    echo "leak-check: blocked terms in $1:" >&2
    printf '%s\n' "$out" | head -40 | sed 's/^/  /' >&2
  fi
}

case "${1:-}" in
  --all)
    report "working tree" < <(git ls-files -co --exclude-standard -z \
      | xargs -0 grep -nIiwE "$pattern" -- 2>/dev/null)
    report "file names" < <(git ls-files -co --exclude-standard | grep -iwE "$pattern")
    ;;
  --hook)
    zero=$(git hash-object --stdin </dev/null | tr '0-9a-f' '0')
    while read -r lref lsha rref rsha; do
      [ "$lsha" = "$zero" ] && continue                  # branch deletion
      report "tree $lref" < <(git grep -nIiwE "$pattern" "$lsha" -- 2>/dev/null)
      report "file names $lref" < <(git ls-tree -r --name-only "$lsha" | grep -iwE "$pattern")
      if [ "$rsha" = "$zero" ]; then range=("$lsha" --not --remotes); else range=("$rsha..$lsha"); fi
      report "commit messages" < <(git log --format='%H %B' "${range[@]}" | grep -iwE "$pattern")
      report "commit diffs" < <(git log -p --format= "${range[@]}" | grep -E '^\+' | grep -iwE "$pattern")
    done
    ;;
  *)
    echo "usage: $0 --all | --hook" >&2; exit 2 ;;
esac

if [ $found -ne 0 ]; then
  echo "leak-check: push blocked. Remove the terms (and rewrite unpushed history if they are in a diff)." >&2
  exit 1
fi
echo "leak-check: clean"
