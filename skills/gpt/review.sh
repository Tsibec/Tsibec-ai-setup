#!/bin/zsh
# Have GPT review changes with Codex's built-in code review (codex review), read-only. macOS + zsh.
# Usage: review.sh -o review.md -C project_dir [-u | -b branch | -c commit] [-m model] [-e effort] [-t seconds] [extra instructions]
#   -u review uncommitted changes (default); -b review everything relative to a branch; -c review one commit
set -u
CODEX=${CODEX_BIN:-codex}
out="" dir=$PWD model=${GPT_MODEL:-gpt-6.3-astra} effort=medium timeout=1200 target=(--uncommitted)  # routine review: medium; pass -e high only when the user asks for it
tdesc="Review the uncommitted changes in the working tree (git diff HEAD, plus untracked new files)."
while getopts "o:C:ub:c:m:e:t:" opt; do
  case $opt in
    o) out=$OPTARG ;; C) dir=${OPTARG:A} ;; u) target=(--uncommitted); tdesc="Review the uncommitted changes in the working tree (git diff HEAD, plus untracked new files)." ;;
    b) target=(--base "$OPTARG"); tdesc="Review all changes on the current branch relative to $OPTARG (git diff $OPTARG...HEAD)." ;;
    c) target=(--commit "$OPTARG"); tdesc="Review the changes in commit $OPTARG (git show $OPTARG)." ;;
    m) model=$OPTARG ;; e) effort=$OPTARG ;; t) timeout=$OPTARG ;;
    *) echo "Bad option; see the usage at the top of review.sh" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[[ -z $out ]] && { echo "Missing -o review file" >&2; exit 2; }
mkdir -p "${out:h}"
# codex review won't take extra instructions together with --uncommitted/--base/--commit:
# with extra instructions, put the scope into the instructions and drop the scope flag
extra=(); [[ $# -gt 0 ]] && { extra=("$tdesc"$'\n\nExtra instructions: '"$*"); target=(); }

cd "$dir" || exit 2
"$CODEX" review "${target[@]}" -c "model=\"$model\"" -c "model_reasoning_effort=\"$effort\"" \
  -c 'sandbox_mode="read-only"' -c features.plugin_discovery_prefetch=false \
  "${extra[@]}" < /dev/null > "${out}.part" 2> "${out:r}.log" &
pid=$!
# The timer's output goes to /dev/null: otherwise a leftover sleep keeps the pipe open and the completion notice arrives late
( sleep "$timeout"; kill $pid 2>/dev/null ) >/dev/null 2>&1 &
watchdog=$!
wait $pid; code=$?
pkill -P $watchdog 2>/dev/null; kill $watchdog 2>/dev/null
if [[ $code -ne 0 || ! -s ${out}.part ]]; then
  echo "No review came back (exit code $code, time limit ${timeout}s). Log: ${out:r}.log; partial output: ${out}.part" >&2
  tail -8 "${out:r}.log" >&2
  exit 1
fi
# Write to .part and rename when finished: the review streams out as it runs, and writing straight to the answer
# file would make watch.sh report "done" too early
mv "${out}.part" "$out"
echo "Review: $out ($model / $effort)"
