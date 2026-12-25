#!/bin/zsh
# 在 Claude Code 里调 GPT（Codex 命令行）。
# 用法：ask.sh -o 答案 [-C 项目目录] [-m 模型] [-e 档位] [-i 图片]... [-t 秒] [-b] [-w] [-W] [-r 会话id] [-j 格式.json] (提示词 | -f 提示词文件)
#   默认只读沙盒：能读项目、跑只读命令，不能改文件。
#   -W：写模式。首轮由 Codex 从 -C 项目最近一次提交复制出独立副本（~/.codex/worktrees/ 下的 git worktree），
#       只在副本里改文件、跑检查，主项目不动；-C 要是 git 项目。跑完打印副本路径，用同目录 wt.sh 看改动、搬回主项目或删掉。
#       写模式默认按同目录「交稿格式.json」交 JSON 报告（改了什么、自查结果、没做或拿不准的、要人看的地方）。
#   -r：接着某次会话聊，返修时只说这次改哪里。会话 id 每次跑完都会打印；写模式续聊时 -C 填上一轮打印的副本路径。
#   -j：按 JSON 格式文件交稿（--output-schema），答案文件就是 JSON。
#   -b：临时挂上浏览器插件（Chrome DevTools MCP），让 GPT 自己打开本地预览点页面、看控制台。
#       浏览器是无界面、临时空白资料的，只准访问 localhost / 127.0.0.1；工具调用自动放行。预览服务要先开好。
#   -w：开实时网络搜索（查官方文档、社区讨论用）。
set -u
CODEX=${CODEX_BIN:-/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex}
here=${0:A:h}
out="" dir=$PWD model=gpt-6.3-astra effort="" timeout=1200 prompt_file="" images=() browser=() search=()
write=0 resume="" schema=""
while getopts "o:C:m:e:i:t:f:bwWr:j:" opt; do
  case $opt in
    o) out=$OPTARG ;; C) dir=${OPTARG:A} ;; m) model=$OPTARG ;; e) effort=$OPTARG ;;
    i) images+=(-i "${OPTARG:A}") ;; t) timeout=$OPTARG ;; f) prompt_file=$OPTARG ;;
    w) search=(-c 'web_search="live"') ;; W) write=1 ;; r) resume=$OPTARG ;; j) schema=${OPTARG:A} ;;
    b) browser=(-c 'mcp_servers.browser.command="npx"'
                -c 'mcp_servers.browser.args=["-y","chrome-devtools-mcp@1.15.0","--headless","--isolated","--no-usage-statistics","--allowedUrlPattern=http://localhost:*/*","--allowedUrlPattern=http://127.0.0.1:*/*","--screenshotMaxWidth=800"]'
                -c 'mcp_servers.browser.default_tools_approval_mode="approve"') ;;
    *) echo "参数不对，看 ask.sh 开头的用法" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[[ -z $out ]] && { echo "缺 -o 答案文件" >&2; exit 2; }
# 档位默认：干活 low；带 -b 点页面算审查，用 medium；high 只在用户特别要求时 -e 传
[[ -z $effort ]] && { (( ${#browser} )) && effort=medium || effort=low; }
if [[ -n $prompt_file ]]; then prompt=$(<"$prompt_file"); else prompt="$*"; fi
[[ -z $prompt ]] && { echo "缺提示词" >&2; exit 2; }
source "${0:A:h}/../gpt/job.zsh" || exit 1
job_begin || exit 1

if (( write )); then
  sandbox=(-s workspace-write)
  [[ -z $schema ]] && schema=$here/交稿格式.json
  if [[ -z $resume ]]; then
    git -C "$dir" rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "写模式（-W）要求 -C 是 git 项目：$dir" >&2; exit 2; }
    [[ -n $(git -C "$dir" status --porcelain) ]] && echo "注意：$dir 有没提交的改动，副本是从最近一次提交复制的，不含这些改动" >&2
    base=$(git -C "$dir" rev-parse HEAD) || exit 2
    sandbox+=(--worktree)
    prompt+=$'\n\n[沙盒约束] 禁止在沙盒内启动 Blender、Chrome、Edge 或 Playwright 等 GUI 进程，写出代码即可。'
  else
    context=$("$here/wt.sh" check "$dir" --session "$resume") || exit 2
    print -r -- "$context"
    prompt+=$'\n'"$context"
  fi
  prompt+=$'\n只修改当前派工副本。由主项目负责人合入、提交和推送，不在副本代为发布。'
else
  sandbox=(-s read-only)
fi
opts=(); [[ -n $schema ]] && opts=(--output-schema "$schema")
tail=("$prompt"); [[ -n $resume ]] && tail=(resume "$resume" "$prompt")

# < /dev/null 必须有：不然后台跑时卡在 Reading additional input from stdin
"$CODEX" exec -C "$dir" "${sandbox[@]}" --skip-git-repo-check -m "$model" \
  -c "model_reasoning_effort=\"$effort\"" -c features.plugin_discovery_prefetch=false -c features.multi_agent=false \
  "${browser[@]}" "${search[@]}" "${images[@]}" "${opts[@]}" -o "$out.part" "${tail[@]}" < /dev/null > "$out.log" 2>&1 &
pid=$!
job_state running "$pid"
# 计时器的输出接到 /dev/null：不然脚本退出后残留的 sleep 会占着管道，后台任务迟迟收不到完成通知
( sleep "$timeout"; kill $pid 2>/dev/null ) >/dev/null 2>&1 &
watchdog=$!
wait $pid; code=$?
pkill -P $watchdog 2>/dev/null; kill $watchdog 2>/dev/null
id=$(sed -n 's/^session id: //p' "$out.log" | head -1)
wd=$(sed -n 's/^workdir: //p' "$out.log" | head -1)
if (( write )) && [[ -z $resume && -n $wd && -d $wd ]]; then
  "$here/wt.sh" record "$wd" --base "$base" --session "$id" || code=1
fi
if [[ $code -ne 0 || ! -s $out.part ]] || (( write && ! ${#wd} )); then
  echo "GPT 没给出答案（退出码 $code，超时上限 ${timeout} 秒）。过程日志：$out.log" >&2
  tail -8 "$out.log" >&2
  (( write )) && [[ -n $wd ]] && echo "副本还在：$wd（续聊用 -r $id -C $wd；不要了用 $here/wt.sh drop $wd）" >&2
  exit 1
fi
job_publish "$out.part" || exit 1
echo "答案在：$out（$model / $effort），过程日志：$out.log"
echo "会话 id：$id（返修用 -r 接着聊）"
if (( write )); then
  echo "副本：$wd"
  git -C "$wd" status --short | head -20
  echo "看改动：$here/wt.sh diff $wd；搬回主项目：$here/wt.sh apply $wd；不要了：$here/wt.sh drop $wd"
fi
