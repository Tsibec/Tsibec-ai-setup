#!/bin/zsh
# Ask GPT (the Codex CLI) from Claude Code. macOS + zsh.
# Usage: ask.sh -o answer [-C project_dir] [-m model] [-e effort] [-i image]... [-t seconds] [-b] [-w] [-W] [-r session_id] [-j schema.json] (prompt | -f prompt_file)
#   Default is a read-only sandbox: GPT can read the project and run read-only commands, not change files.
#   -W: write mode. On the first round Codex copies the -C project's latest commit into its own git worktree
#       (under ~/.codex/worktrees/) and changes files and runs checks only there; the main project is untouched.
#       -C must be a git repo. Prints the worktree path at the end; use wt.sh in this folder to view, apply or drop it.
#       Write mode answers in JSON by default, using report-format.json (what changed, checks run, open issues, what to look at).
#   -r: continue a session; for a revision, only say what to change this time. The session id is printed after every run.
#       In write mode, when continuing, set -C to the worktree path printed last round.
#   -j: answer in the JSON format given (--output-schema); the answer file is JSON.
#   -b: attach a browser (Chrome DevTools MCP) for this run so GPT can open the local preview, click and read the console.
#       Headless, throwaway blank profile, only localhost / 127.0.0.1 allowed; tool calls auto-approved. Start the preview first.
#   -w: turn on live web search (official docs, community threads).
# Set CODEX_BIN if the codex command isn't on PATH (for example the CLI bundled inside the ChatGPT app).
set -u
CODEX=${CODEX_BIN:-codex}
here=${0:A:h}
out="" dir=$PWD model=${GPT_MODEL:-gpt-6.3-astra} effort="" timeout=1200 prompt_file="" images=() browser=() search=()
write=0 resume="" schema=""
while getopts "o:C:m:e:i:t:f:bwWr:j:" opt; do
  case $opt in
    o) out=$OPTARG ;; C) dir=${OPTARG:A} ;; m) model=$OPTARG ;; e) effort=$OPTARG ;;
    i) images+=(-i "${OPTARG:A}") ;; t) timeout=$OPTARG ;; f) prompt_file=$OPTARG ;;
    w) search=(-c 'web_search="live"') ;; W) write=1 ;; r) resume=$OPTARG ;; j) schema=${OPTARG:A} ;;
    b) browser=(-c 'mcp_servers.browser.command="npx"'
                -c 'mcp_servers.browser.args=["-y","chrome-devtools-mcp@1.15.0","--headless","--isolated","--no-usage-statistics","--allowedUrlPattern=http://localhost:*/*","--allowedUrlPattern=http://127.0.0.1:*/*","--screenshotMaxWidth=800"]'
                -c 'mcp_servers.browser.default_tools_approval_mode="approve"') ;;
    *) echo "Bad option; see the usage at the top of ask.sh" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[[ -z $out ]] && { echo "Missing -o answer file" >&2; exit 2; }
# Default effort: low for work; medium with -b (a page check counts as review); pass -e high only when the user asks for it
[[ -z $effort ]] && { (( ${#browser} )) && effort=medium || effort=low; }
if [[ -n $prompt_file ]]; then prompt=$(<"$prompt_file"); else prompt="$*"; fi
[[ -z $prompt ]] && { echo "Missing prompt" >&2; exit 2; }
mkdir -p "${out:h}"
rm -f "$out"   # an old answer with the same name would make watch.sh report "done" right away

if (( write )); then
  sandbox=(-s workspace-write)
  [[ -z $schema ]] && schema=$here/report-format.json
  if [[ -z $resume ]]; then
    git -C "$dir" rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "Write mode (-W) needs -C to be a git repo: $dir" >&2; exit 2; }
    [[ -n $(git -C "$dir" status --porcelain) ]] && echo "Note: $dir has uncommitted changes; the worktree is copied from the latest commit and won't include them" >&2
    sandbox+=(--worktree)
    prompt+=$'\n\n[Sandbox limit] Do not start GUI programs such as Blender, Chrome, Edge or Playwright inside the sandbox; just write the code.'
  fi
else
  sandbox=(-s read-only)
fi
opts=(); [[ -n $schema ]] && opts=(--output-schema "$schema")
tail=("$prompt"); [[ -n $resume ]] && tail=(resume "$resume" "$prompt")

# < /dev/null is required: otherwise a background run hangs at "Reading additional input from stdin"
"$CODEX" exec -C "$dir" "${sandbox[@]}" --skip-git-repo-check -m "$model" \
  -c "model_reasoning_effort=\"$effort\"" -c features.plugin_discovery_prefetch=false \
  "${browser[@]}" "${search[@]}" "${images[@]}" "${opts[@]}" -o "$out" "${tail[@]}" < /dev/null > "${out:r}.log" 2>&1 &
pid=$!
# The timer's output goes to /dev/null: otherwise a leftover sleep keeps the pipe open and the background task's
# completion notice arrives late
( sleep "$timeout"; kill $pid 2>/dev/null ) >/dev/null 2>&1 &
watchdog=$!
wait $pid; code=$?
pkill -P $watchdog 2>/dev/null; kill $watchdog 2>/dev/null
id=$(sed -n 's/^session id: //p' "${out:r}.log" | head -1)
wd=$(sed -n 's/^workdir: //p' "${out:r}.log" | head -1)
if [[ $code -ne 0 || ! -s $out ]]; then
  echo "GPT gave no answer (exit code $code, time limit ${timeout}s). Log: ${out:r}.log" >&2
  tail -8 "${out:r}.log" >&2
  (( write )) && [[ -n $wd ]] && echo "Worktree kept: $wd (continue with -r $id -C $wd; discard with $here/wt.sh drop $wd)" >&2
  exit 1
fi
echo "Answer: $out ($model / $effort), log: ${out:r}.log"
echo "Session id: $id (use -r to continue)"
if (( write )); then
  echo "Worktree: $wd"
  git -C "$wd" status --short | head -20
  echo "See changes: $here/wt.sh diff $wd; apply to main project: $here/wt.sh apply $wd; discard: $here/wt.sh drop $wd"
fi
