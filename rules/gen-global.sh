#!/bin/zsh
# 用 Claude 的全局规则（共用正本）生成 Codex、Gemini 的全局规则：去掉第一行标题和说明注释、去掉「仅Claude」行、把「其他家：」注释换成正文，再套上各家头尾。
# 用法：zsh gen-global.sh [正本] [Codex 输出] [Gemini 输出]（默认本机三处原位置）
set -e
H="${0:A:h}/global-heads"
SRC="${1:-${0:A:h}/CLAUDE.md}"
CODEX="${2:-$HOME/.codex/AGENTS.md}"
GEMINI="${3:-$HOME/.gemini/config/GEMINI.md}"
body() {
  /usr/bin/python3 - "$SRC" <<'PY'
import re, sys
out = []
for i, l in enumerate(open(sys.argv[1], encoding='utf-8').read().split('\n')):
    if i == 0 and l.startswith('# '):
        continue
    if l.startswith('<!-- 这份是 Claude、Codex、Gemini 共用规则的正本'):
        continue
    if l.rstrip().endswith('<!-- 仅Claude -->'):
        continue
    m = re.fullmatch(r'<!-- 其他家：(.*) -->', l.strip())
    # 注释不能嵌套，正本里写【仅本机】，生成时换回标记
    out.append(m.group(1).replace('【仅本机】', '<!-- 仅本机 -->') if m else l)
print('\n'.join(out).strip())
PY
}
B="$(body)"
mkdir -p "${CODEX:h}" "${GEMINI:h}"
{ cat "$H/codex-头.md"; echo; print -r -- "$B"; echo; cat "$H/codex-尾.md"; } > "$CODEX"
{ cat "$H/gemini-头.md"; echo; print -r -- "$B"; } > "$GEMINI"
