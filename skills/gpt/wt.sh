#!/bin/zsh
# Handle the worktree left by GPT's write mode (ask.sh -W).
# Usage: wt.sh diff  <worktree>   see what changed: files and line counts first, then the full diff
#        wt.sh apply <worktree>   move the changes into the main project (not committed; Claude reviews, then commits), then delete the worktree
#        wt.sh drop  <worktree>   discard: delete the worktree
set -u
cmd=${1:-} wt=${2:-}
[[ $cmd == (diff|apply|drop) && -d $wt ]] || { echo "Usage: wt.sh diff|apply|drop <worktree>" >&2; exit 2; }
common=$(git -C "$wt" rev-parse --path-format=absolute --git-common-dir) || exit 2
main=${common:h}   # the folder above the main project's .git is the main project
git -C "$wt" add -A   # count new and deleted files as changes too
case $cmd in
  diff)
    git -C "$wt" diff --cached --stat
    echo
    git -C "$wt" diff --cached ;;
  apply)
    [[ -z $(git -C "$wt" diff --cached --name-only) ]] && { echo "No changes in the worktree, nothing to apply" >&2; exit 1; }
    git -C "$wt" diff --cached --binary | git -C "$main" apply --3way ||
      { echo "Not applied: these files also changed in the main project after the worktree was made; see the conflicts above. Worktree kept: $wt" >&2; exit 1; }
    git -C "$main" worktree remove --force "$wt" && echo "Applied to $main (not committed); worktree deleted"
    git -C "$main" status --short ;;
  drop)
    git -C "$main" worktree remove --force "$wt" && echo "Worktree deleted: $wt" ;;
esac
