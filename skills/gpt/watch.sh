#!/bin/zsh
# watch.sh <答案> [旧版日志参数或 gemini] [静默秒数]，只读本任务的状态。
set -u
source "${0:A:h}/job.zsh" || exit 1
out=${1:a}
quiet=${3:-180}
start=$(date +%s)
last=$start
previous=0
owner=""
# Monitor 和派工并行启动，给入口时间发布新状态。
sleep 2
while true; do
  now=$(date +%s)
  if [[ ! -s $out.job ]]; then
    if (( now-start > 60 )); then echo "没有收到该派工的启动信息：$out"; exit 1; fi
    sleep 2
    continue
  fi
  read -r launcher phase child < "$out.job" || exit 1
  if [[ -n $owner && $owner != $launcher ]]; then
    echo "同名任务已重新启动，结束上一轮监测。"; exit 1
  fi
  owner=$launcher
  if [[ $phase == done && -s $out ]]; then echo "交稿了：$out"; exit 0; fi
  if ! kill -0 "$owner" 2>/dev/null; then
    echo "本轮派工已退出，未交稿。请看 $out.log 或 $out.err"; exit 1
  fi
  if [[ $phase == running ]] && kill -0 "$child" 2>/dev/null; then
    bytes=$(job_bytes "$child")
    (( bytes != previous )) && last=$now
    previous=$bytes
  fi
  stamp=$(job_activity)
  (( stamp > last )) && last=$stamp
  if (( now-last >= quiet )); then
    echo "本任务进程 $child 已 $((now-last)) 秒无新记录或收包，请核对 $out.log"
    last=$now
  fi
  sleep 15
done
