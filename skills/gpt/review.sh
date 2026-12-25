#!/bin/zsh
# 让 GPT 用 Codex 自带的代码审查（codex review）审改动，只读。
# 用法：review.sh -o 审查.md -C 项目目录 [-u | -b 分支 | -c 提交号] [-m 模型] [-e 档位] [-t 秒] [补充要求]
#   -u 审还没提交的改动（默认）；-b 审相对某分支的全部改动；-c 审某次提交
set -u
CODEX=${CODEX_BIN:-/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex}
out="" dir=$PWD model=gpt-6.3-astra effort=medium timeout=1200 target=(--uncommitted)  # 常规审查 medium；high 只在用户特别要求时 -e 传
tdesc="审查工作区里还没提交的改动（git diff HEAD，加上未跟踪的新文件）。"
while getopts "o:C:ub:c:m:e:t:" opt; do
  case $opt in
    o) out=$OPTARG ;; C) dir=${OPTARG:A} ;; u) target=(--uncommitted); tdesc="审查工作区里还没提交的改动（git diff HEAD，加上未跟踪的新文件）。" ;;
    b) target=(--base "$OPTARG"); tdesc="审查当前分支相对 $OPTARG 的全部改动（git diff $OPTARG...HEAD）。" ;;
    c) target=(--commit "$OPTARG"); tdesc="审查提交 $OPTARG 的改动（git show $OPTARG）。" ;;
    m) model=$OPTARG ;; e) effort=$OPTARG ;; t) timeout=$OPTARG ;;
    *) echo "参数不对，看 review.sh 开头的用法" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[[ -z $out ]] && { echo "缺 -o 审查结果文件" >&2; exit 2; }
source "${0:A:h}/../gpt/job.zsh" || exit 1
job_begin || exit 1
# codex review 的补充要求不能和 --uncommitted/--base/--commit 同用：有补充要求时把审查范围写进要求里，不再传范围参数
extra=(); [[ $# -gt 0 ]] && { extra=("$tdesc"$'\n\n补充要求：'"$*"); target=(); }

cd "$dir" || exit 2
"$CODEX" review "${target[@]}" -c "model=\"$model\"" -c "model_reasoning_effort=\"$effort\"" \
  -c 'sandbox_mode="read-only"' -c features.plugin_discovery_prefetch=false -c features.multi_agent=false \
  "${extra[@]}" < /dev/null > "${out}.part" 2> "$out.log" &
pid=$!
job_state running "$pid"
# 计时器的输出接到 /dev/null：不然脚本退出后残留的 sleep 会占着管道，后台任务迟迟收不到完成通知
( sleep "$timeout"; kill $pid 2>/dev/null ) >/dev/null 2>&1 &
watchdog=$!
wait $pid; code=$?
pkill -P $watchdog 2>/dev/null; kill $watchdog 2>/dev/null
if [[ $code -ne 0 || ! -s ${out}.part ]]; then
  echo "审查没出结果（退出码 $code，超时上限 ${timeout} 秒）。过程日志：$out.log；没写完的部分：${out}.part" >&2
  tail -8 "$out.log" >&2
  exit 1
fi
job_publish "$out.part" || exit 1
echo "审查结果在：$out（$model / $effort）"
