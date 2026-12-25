# 三个派工入口共用。以答案绝对路径隔离整轮输出，锁随启动脚本退出释放。
job_state() {
  print -r -- "$$ $1 $2" > "$out.job.tmp" && mv -f "$out.job.tmp" "$out.job"
}

job_begin() {
  out=${out:a}
  mkdir -p "${out:h}" || return 1
  zmodload zsh/system || return 1
  : >> "$out.lock" || return 1
  zsystem flock -t 0 -f job_fd "$out.lock" || {
    echo "已有派工使用这个答案路径，请换一个：$out" >&2
    return 1
  }
  job_state starting 0 || return 1
  # 不让旧报告或上次中断的半成品冒充新交稿。
  rm -f "$out" "$out.part" "$out.log" "$out.err" "$out.ready" || return 1
}

job_publish() {
  [[ -s $1 ]] && mv -f "$1" "$out" && job_state done 0
}

job_bytes() {
  nettop -p "$1" -L 1 -x -J bytes_in 2>/dev/null |
      awk -F, '/^(tcp|udp)/ && !/127\.0\.0\.1|localhost|::1/ {s+=$2} END{print s+0}'
}

job_activity() {
  local item stamp latest=0
  for item in "$out.log" "$out.err" "$out.part"; do
    [[ -f $item ]] || continue
    stamp=$(stat -f %m "$item") || continue
    (( stamp > latest )) && latest=$stamp
  done
  echo "$latest"
}
