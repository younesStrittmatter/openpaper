#!/usr/bin/env bash
#
# bootstrap.sh
#
# Convert the pre-fork scaffold at ~/Documents/code/extensions/openpaper/
# into a real working fork of khoj-ai/openpaper, while preserving the
# scaffold files (.brain symlink, .cursor/rules/claude.md, this script).
#
# Run this on the Mac (NOT in the Cowork sandbox). The sandbox cannot
# reach github.com:443.
#
# Prerequisites:
#   1. Fork khoj-ai/openpaper on github.com to your account first
#      (https://github.com/khoj-ai/openpaper, click Fork; or
#      `gh repo fork khoj-ai/openpaper --clone=false`).
#   2. SSH access to your fork (or change the origin URL in this
#      script to HTTPS if you prefer).
#
# Usage:
#   cd ~/Documents/code/extensions/openpaper
#   ./bootstrap.sh <your-github-username>
#
# Idempotent: re-running is safe. Skips steps that are already done.

set -euo pipefail

GH_USER="${1:-}"
if [ -z "$GH_USER" ]; then
  echo "Error: pass your GitHub username as \$1."
  echo "Usage: $0 <github-username>"
  exit 1
fi

REPO_DIR="$HOME/Documents/code/extensions/openpaper"
VAULT_PROJECT="$HOME/Documents/obsidian/second_brain/projects/extensions/openpaper"

cd "$REPO_DIR"

# Sanity: this script lives at REPO_DIR/bootstrap.sh; .brain and .cursor
# should already exist from the scaffold.
for required in .brain .cursor/rules/claude.md; do
  if [ ! -e "$required" ]; then
    echo "Error: scaffold incomplete, missing $required."
    echo "This script expects the Cowork-side scaffold to be in place."
    exit 1
  fi
done

# 1. git init if not already
if [ -d .git ]; then
  echo "[skip] .git already exists, not re-initializing."
else
  echo "[1/5] git init ..."
  git init -q -b main
fi

# 2. Configure remotes
if git remote get-url origin >/dev/null 2>&1; then
  echo "[skip] origin remote already configured: $(git remote get-url origin)"
else
  echo "[2/5] Adding origin (your fork) ..."
  git remote add origin "git@github.com:${GH_USER}/openpaper.git"
fi

if git remote get-url upstream >/dev/null 2>&1; then
  echo "[skip] upstream remote already configured."
else
  echo "[3/5] Adding upstream (khoj-ai/openpaper) ..."
  git remote add upstream https://github.com/khoj-ai/openpaper.git
fi

# 3. Fetch upstream
echo "[4/5] Fetching upstream ..."
git fetch upstream --tags

# 4. Bring in upstream default branch without nuking scaffold files.
# Strategy: read upstream/<default> into the index, then checkout-index. The
# scaffold files (.brain, .cursor/, README-BEFORE-FORK.md, bootstrap.sh)
# remain on disk because they are not in the upstream tree.
if git show-ref --verify --quiet refs/heads/main; then
  echo "[skip] local main branch already exists."
else
  UPSTREAM_DEFAULT=""
  if git symbolic-ref -q refs/remotes/upstream/HEAD >/dev/null 2>&1; then
    UPSTREAM_DEFAULT=$(git symbolic-ref refs/remotes/upstream/HEAD | sed 's@^refs/remotes/upstream/@@')
  elif git show-ref --verify --quiet refs/remotes/upstream/main; then
    UPSTREAM_DEFAULT=main
  elif git show-ref --verify --quiet refs/remotes/upstream/master; then
    UPSTREAM_DEFAULT=master
  fi
  if [ -z "$UPSTREAM_DEFAULT" ]; then
    echo "Error: could not determine upstream default branch after fetch."
    exit 1
  fi
  echo "[5/5] Creating local main from upstream/${UPSTREAM_DEFAULT} (preserves scaffold) ..."
  git read-tree "upstream/${UPSTREAM_DEFAULT}"
  git checkout-index -a -f
  git symbolic-ref HEAD refs/heads/main
  git update-ref refs/heads/main "upstream/${UPSTREAM_DEFAULT}"
  # If upstream had a CHANGELOG that conflicts with anything we create
  # later, that is for the architecture pass to handle.
fi

# 5. Verify .brain points where it should
ACTUAL=$(readlink .brain)
EXPECTED="$VAULT_PROJECT"
if [ "$ACTUAL" != "$EXPECTED" ]; then
  echo "Warning: .brain symlink points at '$ACTUAL', expected '$EXPECTED'."
  echo "Repointing ..."
  ln -sfn "$EXPECTED" .brain
fi

# 6. Remove the pre-fork README, since the state it described is no
# longer current.
if [ -f README-BEFORE-FORK.md ]; then
  rm README-BEFORE-FORK.md
  echo "[cleanup] removed README-BEFORE-FORK.md (no longer applicable)."
fi

echo ""
echo "Done. Repo is now a fork of khoj-ai/openpaper with:"
echo "  origin   = $(git remote get-url origin)"
echo "  upstream = $(git remote get-url upstream)"
echo "  branch   = $(git branch --show-current)"
echo ""
echo "Open this folder in Cursor and say: update"
echo "Cursor reads .brain/tasks/update-extension.md and starts the"
echo "architecture pass."
