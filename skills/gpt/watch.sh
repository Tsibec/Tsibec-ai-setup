#!/bin/zsh
# Watch a background GPT / Gemini job; meant for Claude Code's Monitor tool, which wakes Claude on every line printed.
# So it stays quiet and only reports three things: the answer arrived (answer file not empty); the process is gone
# without an answer; no activity for the set number of seconds in a row (default 180). macOS (uses nettop and stat -f).
# Usage: watch.sh <answer_file> <log_file | gemini> [quiet_seconds=180]
#   GPT: the log is the .log next to the answer (ask.sh and review.sh both write one); Gemini: pass "gemini" to watch the latest agy log.
# "Activity" = the log changed, or the process is still receiving data from the internet. While GPT or Gemini think for a
# long time the log can sit still for minutes while data keeps arriving; that isn't "no activity".
# "No activity" is only a heads-up, nothing is killed: Claude looks at the two numbers reported (log idle time, network
# idle time) plus the process CPU, and decides whether it's stuck or thinking.
# It reports again after each further quiet period; any activity resets the timer.
out=$1 log=$2 quiet=${3:-180}
[[ $log == gemini ]] && proc=agy || proc=codex
# bytes received from the internet (excluding local traffic)
netin() { nettop -p $proc -L 1 -x -J bytes_in 2>/dev/null | awk -F, '/^(tcp|udp)/ && !/127\.0\.0\.1|localhost|::1/ {s+=$2} END{print s+0}' }
start=$(date +%s) lastnet=$start lastb=$(netin) nrep=0 seen=0
while true; do
  sleep 15
  now=$(date +%s)
  if [[ -s $out ]]; then echo "Answer arrived (took $(( (now-start)/60 ))m $(( (now-start)%60 ))s): $out"; exit 0; fi
  if pgrep -x $proc >/dev/null; then seen=1
  elif (( seen || now - start > 60 )); then echo "$proc has exited without an answer: $out; check the .err / .log next to it"; exit 1; fi
  b=$(netin); (( b != lastb )) && lastnet=$now; lastb=$b
  if [[ $log == gemini ]]; then f=$(ls -t ~/.gemini/antigravity-cli/log/cli-*.log(N) 2>/dev/null | head -1); else f=$log; fi
  m=$start; [[ -n $f && -f $f ]] && m=$(stat -f %m "$f"); (( m < start )) && m=$start
  last=$(( m > lastnet ? m : lastnet ))
  if (( now - last >= quiet * (nrep + 1) )); then
    echo "No activity for $(( now-last ))s: log idle $(( now-m ))s, no data received for $(( now-lastnet ))s (running $(( (now-start)/60 )) min). Check $proc's CPU and the log tail to tell stuck from thinking"
    nrep=$(( nrep + 1 ))
  elif (( now - last < quiet )); then nrep=0; fi
done
