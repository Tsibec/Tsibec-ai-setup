#!/bin/zsh
# Ask Gemini (the agy CLI from Google Antigravity) from Claude Code. macOS + zsh; ffmpeg needed for video.
# Usage: ask.sh -o answer.md [-c | -b] [-m model] [-d dir]... [-a image/video/PDF/file]... [-k] [-r session_id] [-j schema.json] [-t seconds] [-s seconds] (prompt | -f prompt_file)
#   -t total time limit (default 1200); -s seconds with no log writes and no data received before it's judged stuck
#      (default 240). Either way agy is force-stopped and the reason is written to the error output.
#   Default (analysis): plan mode, reads only the -d folders and -a files; can't change files or run commands.
#   -c (creative): normal mode, free to riff, but runs only in an empty temporary folder; -a files are copied in first,
#      so it can't touch the project. Can't be combined with -d.
#   -b (browser): turns on the "browser" MCP server registered in agy (Chrome DevTools MCP, normally off) for this run,
#      in an empty temporary folder with --sandbox and only mcp(browser/*) allowed, so Gemini opens the local preview
#      and clicks through it. Headless, throwaway blank profile, only localhost / 127.0.0.1. Can't be combined with -d
#      or -c; start the preview first; default model neon (carbon often stalls on images).
#   -k: turn the -a video into one grid image (for when a video review gets stuck); each frame's time goes into the prompt.
#   -r: continue a session; for a revision only say what to change. The session id is printed after every run.
#      Creative and browser modes use a new temporary folder each time, so pass needed attachments again with -a.
#   -j: answer in the JSON format given (--json-schema); the answer file is JSON.
#   With images or video the default model is gemini-4-carbon-medium (retry with -m gemini-4-carbon-high if unsure);
#   otherwise gemini-4-neon-high.
# Set AGY_BIN if agy isn't on PATH (for example the one inside the Gemini app).
set -u
AGY=${AGY_BIN:-agy}
out="" model="" timeout=1200 stall=240 prompt_file="" creative=0 browser=0 sheet=0 resume="" schema="" dirs=() files=()
while getopts "o:cbkm:d:a:r:j:t:s:f:" opt; do
  case $opt in
    o) out=$OPTARG ;; c) creative=1 ;; b) browser=1 ;; k) sheet=1 ;; m) model=$OPTARG ;; d) dirs+=("${OPTARG:A}") ;;
    a) files+=("${OPTARG:A}") ;; r) resume=$OPTARG ;; j) schema=${OPTARG:A} ;;
    t) timeout=$OPTARG ;; s) stall=$OPTARG ;; f) prompt_file=$OPTARG ;;
    *) echo "Bad option; see the usage at the top of ask.sh" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[[ -z $out ]] && { echo "Missing -o answer file" >&2; exit 2; }
(( creative && ${#dirs} )) && { echo "Creative mode (-c) takes no project folder (-d); pass reference files with -a" >&2; exit 2; }
(( browser && (creative || ${#dirs}) )) && { echo "Browser mode (-b) can't be combined with -c or -d" >&2; exit 2; }
[[ -n $schema && ! -f $schema ]] && { echo "Schema file not found: $schema" >&2; exit 2; }
if [[ -n $prompt_file ]]; then prompt=$(<"$prompt_file"); else prompt="$*"; fi
[[ -z $prompt ]] && { echo "Missing prompt" >&2; exit 2; }
mkdir -p "${out:h}"
rm -f "$out"   # an old answer with the same name would make watch.sh report "done" right away

if (( creative || browser )); then
  work=$(mktemp -d "${out:h}/gemini-work.XXXX")
fi

# Videos over 2 MB are shrunk first (270 wide, 15 fps), otherwise slow and prone to drop; with -k, made into a grid image instead
media=() notes=() has_av=0
for f in "${files[@]}"; do
  [[ -f $f ]] || { echo "File not found: $f" >&2; exit 2; }
  if [[ ${f:e:l} == (mp4|mov|m4v|webm|mkv) ]]; then
    has_av=1
    if (( sheet )); then
      # At most 16 frames, 4 per row: one every 0.5 s up to 8 s, spread evenly for longer clips
      dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
      typeset -F 4 fps; (( fps = dur > 8 ? 16.0 / dur : 2.0 ))
      integer n=$(( dur * fps + 0.999 ))
      grid="${out:h}/${f:t:r}-grid.jpg"
      ffmpeg -loglevel error -y -i "$f" -vf "fps=$fps,scale=320:-2,tile=4x$(( (n + 3) / 4 ))" -frames:v 1 "$grid" || exit 1
      notes+=("${grid:t} is a grid made from the video ${f:t}: 4 frames per row, left to right and top to bottom; frame 1 is at 0 s and each next frame is $(printf '%.2f' $(( 1.0 / fps ))) s later.")
      f=$grid
    elif [[ $(stat -f %z "$f") -gt 2000000 ]]; then
      small="${out:h}/${f:t:r}-small.mp4"
      ffmpeg -loglevel error -y -i "$f" -vf "scale=270:-2,fps=15" -c:v libx264 -crf 30 -c:a aac -b:a 48k "$small" || exit 1
      f=$small
    fi
  elif [[ ${f:e:l} == (png|jpg|jpeg|gif|webp|heic|pdf) ]]; then
    has_av=1
  fi
  if (( creative || browser )); then cp "$f" "$work/"; f="$work/${f:t}"; else dirs+=("${f:h}"); fi
  media+=("$f")
done
[[ -z $model ]] && { (( has_av && !browser )) && model=gemini-4-carbon-medium || model=gemini-4-neon-high; }
(( ${#media} )) && prompt+=$'\n\nReference files (read only these):\n'"${(F)media}"
(( ${#notes} )) && prompt+=$'\n'"${(F)notes}"

if (( browser )); then
  prompt+=$'\n\n(Use only the browser tools of the "browser" MCP server to look at pages. Don\'t run terminal commands or create or change any files; put the results directly in your answer.)'
  args=(-p "$prompt" --sandbox --settings '{"permissions":{"allow":["mcp(browser/*)"]}}')
  cd "$work" || exit 2
  "$AGY" mcp enable browser >/dev/null 2>&1
  trap '"$AGY" mcp disable browser >/dev/null 2>&1' EXIT
elif (( creative )); then
  prompt+=$'\n\n(Put the content directly in your answer; don\'t create or change any files.)'
  args=(-p "$prompt")
  cd "$work" || exit 2
else
  # In read-only mode a command gets refused and the whole run ends with no answer, so say it up front
  prompt+=$'\n\n(Only read files. Don\'t run any commands or code; answer from what you read.)'
  args=(-p "$prompt" --mode plan)
  for d in "${(u)dirs[@]}"; do args+=(--add-dir "$d"); done
  cd "${out:h}" || exit 2
fi
[[ -n $resume ]] && args+=(--conversation "$resume")
[[ -n $schema ]] && args+=(--json-schema "$schema")
args+=(--output-format json --model "$model" --print-timeout "${timeout}s")

# Output goes to .part first and the answer is written out at the end: watch.sh reports "done" as soon as the answer file is non-empty
"$AGY" "${args[@]}" < /dev/null > "${out}.part" 2> "${out:r}.err" &
pid=$!
# Watchdog: agy sometimes hangs on the last generation step, and its own --print-timeout doesn't always make it exit.
# Every 10 s: past the total time limit, or "stall" seconds with no log writes and no data received, force-stop it.
# Watching only the log would kill good runs: during long thinking (video review, say) the log sits on the last
# streamGenerateContent for minutes while data keeps arriving; a real hang has both still.
# After a stop signal agy sometimes hangs while exiting, so kill -9 five seconds later.
# With two Gemini runs at once "the newest log" may be the other one's, so don't run two in parallel.
start=$(date +%s) logdir=~/.gemini/antigravity-cli/log
(
  lastnet=$start lastb=0
  while kill -0 $pid 2>/dev/null; do
    sleep 10
    now=$(date +%s) last=$start
    log=$(ls -t $logdir/cli-*.log(N) 2>/dev/null | head -1)
    [[ -n $log ]] && last=$(stat -f %m "$log")
    (( last < start )) && last=$start
    b=$(nettop -p $pid -L 1 -x -J bytes_in 2>/dev/null | awk -F, '/^(tcp|udp)/ && !/127\.0\.0\.1|localhost|::1/ {s+=$2} END{print s+0}')
    (( b != lastb )) && lastnet=$now; lastb=$b
    (( lastnet > last )) && last=$lastnet
    if (( now - start > timeout + 30 )); then echo "Over the ${timeout}s total limit, force-stopped" >> "${out:r}.err"; kill $pid; sleep 5; kill -9 $pid 2>/dev/null; break; fi
    if (( now - last > stall )); then echo "agy wrote no log and received no data for ${stall}s, judged stuck and force-stopped (usually the job is too heavy: too many images, a folder to dig through, a long document)" >> "${out:r}.err"; kill $pid; sleep 5; kill -9 $pid 2>/dev/null; break; fi
  done
) >/dev/null 2>&1 &
watchdog=$!
wait $pid; code=$?
pkill -P $watchdog 2>/dev/null; kill $watchdog 2>/dev/null
(( creative || browser )) && rm -rf "$work"
# agy can exit 0 even when a tool was refused, so also check that status is SUCCESS
cid=$( (( code == 0 )) && python3 -I - "${out}.part" "$out" "${schema:+1}" 2>> "${out:r}.err" <<'PY'
import json, sys
src, dst, structured = sys.argv[1], sys.argv[2], sys.argv[3] == '1'
try:
    d = json.load(open(src, encoding='utf-8'))
except Exception as e:
    sys.exit(f"Output is not complete JSON: {e}")
if d.get('status') != 'SUCCESS':
    sys.exit(f"agy status is {d.get('status')}: {str(d.get('response') or '')[:300]}")
body = json.dumps(d.get('structured_output'), ensure_ascii=False, indent=2) if structured else (d.get('response') or '')
if not body.strip() or body == 'null':
    sys.exit("The answer is empty")
open(dst, 'w', encoding='utf-8').write(body.rstrip('\n') + '\n')
print(d.get('conversation_id', ''))
PY
)
if [[ $code -ne 0 || ! -s $out ]]; then
  echo "Gemini gave no answer (exit code $code). Errors: ${out:r}.err; raw output: ${out}.part; logs: ~/.gemini/antigravity-cli/log/" >&2
  tail -5 "${out:r}.err" >&2
  exit 1
fi
rm -f "${out}.part" "${out:r}.err"
echo "Answer: $out (model $model, $( (( browser )) && echo browser mode || { (( creative )) && echo creative mode || echo read-only analysis; }))"
echo "Session id: $cid (use -r to continue)"
