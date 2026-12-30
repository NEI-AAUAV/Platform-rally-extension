#!/usr/bin/env bash
# Turns on .githooks for this clone, unless that would switch off hooks you
# already have. The setting is shared by every worktree of the clone.
cd "$(dirname "$0")/.." || exit 1
current="$(git config core.hooksPath)"
[[ "$current" == ".githooks" ]] && exit 0

own_hooks="$(find "$(git rev-parse --git-common-dir)/hooks" -type f ! -name '*.sample' 2>/dev/null)"
if [[ -n "$current" || -n "$own_hooks" ]]; then
  echo "Git hook not installed: you already use hooks in ${current:-.git/hooks}."
  echo "To refuse accidental pushes to main, call .githooks/pre-push from your own pre-push hook."
  exit 0
fi
git config core.hooksPath .githooks
