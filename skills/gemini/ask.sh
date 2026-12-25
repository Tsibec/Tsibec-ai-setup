#!/bin/zsh
# 在 Claude Code 里问 Gemini（agy 命令行）。
# 用法：ask.sh -o 答案.md [-c | -b] [-m 模型] [-d 目录]... [-a 图片/视频/PDF/资料]... [-k] [-r 会话id] [-j 格式.json] [-t 秒] [-s 秒] (提示词 | -f 提示词文件)
#   -t 总时限（默认 1200），-s 多少秒既没写日志、也没从外网收数据就判定卡住（默认 240）。两种情况都会强制停掉 agy 并说明原因。
#   默认（分析）：plan 模式，只读 -d 目录和 -a 文件，不能改、不能跑命令。
#   -c（创意）：普通模式放开发挥，但只在一个空的临时文件夹里跑；-a 的资料先复制进去，碰不到项目。不能和 -d 一起用。
#   -b（浏览器）：临时打开 agy 里登记的 browser 插件（Chrome DevTools MCP，平时是关着的），在空的临时文件夹里、
#       开 --sandbox、只放行 mcp(browser/*) 和两个本机网址，让 Gemini 自己打开本地预览点页面。浏览器无界面、临时空白资料、
#       只准访问 localhost / 127.0.0.1。不能和 -d、-c 一起用；预览服务要先开好。
#   -k：把 -a 里的视频拼成一张网格截图再给它看（审片卡住时用），提示词里自动写明每格是第几秒。
#   -r：接着某次会话聊，返修时只说这次改哪里。会话 id 每次跑完都会打印。
#       创意、浏览器模式每次换新的临时文件夹，续聊要用到的附件再 -a 传一次。
#   -j：按 JSON 格式文件交稿（--json-schema），答案文件就是 JSON。
#   默认 gemini-helium-high，文字、图片、视频都用它。
set -u
AGY=${AGY_BIN:-/Applications/Gemini.app/Contents/Helpers/agy}
out="" model="" timeout=1200 stall=240 prompt_file="" creative=0 browser=0 sheet=0 resume="" schema="" dirs=() files=()
while getopts "o:cbkm:d:a:r:j:t:s:f:" opt; do
  case $opt in
    o) out=$OPTARG ;; c) creative=1 ;; b) browser=1 ;; k) sheet=1 ;; m) model=$OPTARG ;; d) dirs+=("${OPTARG:A}") ;;
    a) files+=("${OPTARG:A}") ;; r) resume=$OPTARG ;; j) schema=${OPTARG:A} ;;
    t) timeout=$OPTARG ;; s) stall=$OPTARG ;; f) prompt_file=$OPTARG ;;
    *) echo "参数不对，看 ask.sh 开头的用法" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[[ -z $out ]] && { echo "缺 -o 答案文件" >&2; exit 2; }
(( creative && ${#dirs} )) && { echo "创意模式（-c）不能给项目目录（-d），要参考的文件用 -a 传" >&2; exit 2; }
(( browser && (creative || ${#dirs}) )) && { echo "浏览器模式（-b）不能和 -c、-d 一起用" >&2; exit 2; }
[[ -n $schema && ! -f $schema ]] && { echo "找不到格式文件：$schema" >&2; exit 2; }
if [[ -n $prompt_file ]]; then prompt=$(<"$prompt_file"); else prompt="$*"; fi
[[ -z $prompt ]] && { echo "缺提示词" >&2; exit 2; }
source "${0:A:h}/../gpt/job.zsh" || exit 1
job_begin || exit 1

if (( creative || browser )); then
  work=$(mktemp -d "${out:h}/gemini-work.XXXX")
fi

# 视频超过 2 MB 先压小（270 宽、15fps），不然又慢又容易断；-k 时改成拼一张网格图
media=() notes=()
for f in "${files[@]}"; do
  [[ -f $f ]] || { echo "找不到文件：$f" >&2; exit 2; }
  if [[ ${f:e:l} == (mp4|mov|m4v|webm|mkv) ]]; then
    if (( sheet )); then
      # 最多 16 格、每行 4 格：8 秒以内每 0.5 秒一格，更长的均匀取
      dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
      typeset -F 4 fps; (( fps = dur > 8 ? 16.0 / dur : 2.0 ))
      integer n=$(( dur * fps + 0.999 ))
      grid="$out-${f:t:r}-网格.jpg"
      ffmpeg -loglevel error -y -i "$f" -vf "fps=$fps,scale=320:-2,tile=4x$(( (n + 3) / 4 ))" -frames:v 1 "$grid" || exit 1
      notes+=("${grid:t} 是视频 ${f:t} 拼成的网格图：每行 4 格，从左到右、从上到下，第 1 格是第 0 秒，往后每格隔 $(printf '%.2f' $(( 1.0 / fps ))) 秒。")
      f=$grid
    elif [[ $(stat -f %z "$f") -gt 2000000 ]]; then
      small="$out-${f:t:r}-small.mp4"
      ffmpeg -loglevel error -y -i "$f" -vf "scale=270:-2,fps=15" -c:v libx264 -crf 30 -c:a aac -b:a 48k "$small" || exit 1
      f=$small
    fi
  fi
  if (( creative || browser )); then cp "$f" "$work/"; f="$work/${f:t}"; else dirs+=("${f:h}"); fi
  media+=("$f")
done
[[ -z $model ]] && model=gemini-helium-high
(( ${#media} )) && prompt+=$'\n\n参考文件（只读这些）：\n'"${(F)media}"
(( ${#notes} )) && prompt+=$'\n'"${(F)notes}"

if (( browser )); then
  prompt+=$'\n\n（只用 browser 这个 MCP 的浏览器工具看页面，不要运行终端命令，不要新建或修改任何文件，结果直接写在回答里。）'
  args=(-p "$prompt" --sandbox --settings '{"permissions":{"allow":["mcp(browser/*)","execute_url(localhost)","execute_url(127.0.0.1)"]}}')
  cd "$work" || exit 2
  "$AGY" mcp enable browser >/dev/null 2>&1
  trap '"$AGY" mcp disable browser >/dev/null 2>&1' EXIT
elif (( creative )); then
  prompt+=$'\n\n（直接把内容写在回答里，不要新建或修改任何文件。）'
  args=(-p "$prompt")
  cd "$work" || exit 2
else
  # 只读模式下跑命令会被拒，被拒后整轮直接结束、没有答案，所以先说死
  prompt+=$'\n\n（只能读文件，不要运行任何命令或代码，直接根据读到的内容回答。）'
  args=(-p "$prompt" --mode plan)
  for d in "${(u)dirs[@]}"; do args+=(--add-dir "$d"); done
  cd "${out:h}" || exit 2
fi
[[ -n $resume ]] && args+=(--conversation "$resume")
[[ -n $schema ]] && args+=(--json-schema "$schema")
args+=(--log-file "$out.log" --output-format json --model "$model" --print-timeout "${timeout}s")

# 结果先写进 .part，跑完取出回答再写答案文件：watch.sh 看到答案文件非空就报「交稿了」，不能提前出现
"$AGY" "${args[@]}" < /dev/null > "${out}.part" 2> "$out.err" &
pid=$!
job_state running "$pid"
# 看门：agy 有时在最后一步生成时卡死，自带的 --print-timeout 不一定能让它退出。
# 每 10 秒看一次：超过总时限，或 stall 秒里既没写日志、也没从外网收到数据，就强制停掉。
# 只看日志会误杀：长时间思考（比如审片）时日志停在最后一次 streamGenerateContent 好几分钟，但网络一直在收数据；真卡死时两样都不动。
# agy 收到停止信号后有时卡在收尾、不退出，所以 5 秒后再 kill -9。
start=$(date +%s)
(
  lastnet=$start lastb=0
  while kill -0 $pid 2>/dev/null; do
    sleep 10
    now=$(date +%s) last=$start
    stamp=$(job_activity)
    (( stamp > last )) && last=$stamp
    b=$(job_bytes "$pid")
    (( b != lastb )) && lastnet=$now; lastb=$b
    (( lastnet > last )) && last=$lastnet
    if (( now - start > timeout + 30 )); then echo "超过 ${timeout} 秒总时限，已强制停止" >> "$out.err"; kill $pid; sleep 5; kill -9 $pid 2>/dev/null; break; fi
    if (( now - last > stall )); then echo "agy ${stall} 秒既没写日志、也没从外网收到数据，判定卡住，已强制停止（多半是任务太重：图太多、让它翻目录、塞了长文档）" >> "$out.err"; kill $pid; sleep 5; kill -9 $pid 2>/dev/null; break; fi
  done
) >/dev/null 2>&1 &
watchdog=$!
wait $pid; code=$?
pkill -P $watchdog 2>/dev/null; kill $watchdog 2>/dev/null
(( creative || browser )) && rm -rf "$work"
# 工具被拒时 agy 也可能退出 0，所以还要看 status 是不是 SUCCESS
cid=$( (( code == 0 )) && python3 -I - "${out}.part" "$out.ready" "${schema:+1}" 2>> "$out.err" <<'PY'
import json, sys
src, dst, structured = sys.argv[1], sys.argv[2], sys.argv[3] == '1'
try:
    d = json.load(open(src, encoding='utf-8'))
except Exception as e:
    sys.exit(f"输出不是完整的 JSON：{e}")
if d.get('status') != 'SUCCESS':
    sys.exit(f"agy 状态是 {d.get('status')}：{str(d.get('response') or '')[:300]}")
body = json.dumps(d.get('structured_output'), ensure_ascii=False, indent=2) if structured else (d.get('response') or '')
if not body.strip() or body == 'null':
    sys.exit("回答是空的")
open(dst, 'w', encoding='utf-8').write(body.rstrip('\n') + '\n')
print(d.get('conversation_id', ''))
PY
)
if [[ $code -ne 0 || ! -s $out.ready ]]; then
  echo "Gemini 没给出答案（退出码 $code）。错误输出：$out.err；原始输出：${out}.part；日志：$out.log" >&2
  tail -5 "$out.err" >&2
  exit 1
fi
job_publish "$out.ready" || exit 1
rm -f "${out}.part" "$out.err"
echo "答案在：$out（模型 $model，$( (( browser )) && echo 浏览器模式 || { (( creative )) && echo 创意模式 || echo 只读分析模式; })）"
echo "会话 id：$cid（返修用 -r 接着聊）"
