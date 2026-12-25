#!/usr/bin/env python3
# 用户发消息时（UserPromptSubmit）跑：纯本地文字匹配，不调模型。
# 1. 消息里出现某条记忆 frontmatter 里 triggers 的关键词 → 把那条记忆的要点塞进上下文。
#    同一对话同一条只塞一次，每次最多 2 条，每条约 240 字以内。
# 2. 可能的纠正只记在本机，提示核对，不自动写成长期规则。
import fcntl, json, os, re, sys, time
from datetime import datetime
from pathlib import Path

HOME = Path.home()
STATE = HOME / ".claude/hooks/state"
LOG = HOME / ".claude/纠正记录.md"
MAX_HITS, MAX_CHARS, SCAN = 2, 240, 1500

CORRECTION = re.compile(
    r"你怎么又|又(?:忘|犯|错|搞|出bug)|不是说|不是让你|我不是(?:说|让|刚)|我说的是|我说了|"
    r"说过(?:了|多少)|跟你说过|降智|😡|搞错|你错了|(?:^|[，。！？,\s])不对(?=[，,。！!？?\s]|$)|"
    r"误解|别再|还是没|怎么还(?:是|在|没|让我)|提醒过|还得我提醒|说了几遍|"
    r"(?:别|不要|又|你)跑偏|怎么只改|不是[^，,。！？\n]{1,30}[，,]\s*(?:而是|是)|"
    r"你在哪.{0,12}没看到|你(?:到底)?看没看|你不能直接|你总是|别乱看|我没让你", re.I)

HEADER = "# 纠正候选\n\n仅存本机。定期翻一遍，值得留的并进记忆或规则，处理后删掉。\n\n"
ATTACHED = re.compile(
    r"<(system-reminder|session-mentions|environment_context|pasted_content|ide_opened_file|"
    r"ide_selection|task-notification)\b[^>]*>.*?(?:</\1>|\Z)|@\[[^\]\n]*\]", re.S | re.I)


def record_correction(cwd, msg, match):
    # 长消息只留命中附近，避免记录整段粘贴材料或明显含凭据的内容。
    if re.search(r"密码|密钥|口令|令牌|api[_ -]?key|password|token|bearer\s|[A-Za-z0-9_-]{36,}", msg, re.I):
        return
    start = max(0, match.start() - 90)
    fragment = re.sub(r"\s+", " ", msg[start:start + 300]).strip()
    where = cwd.removeprefix(str(HOME / "Documents") + "/") or "?"
    suffix = f"｜{where}｜{fragment}"
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a+", encoding="utf-8", opener=lambda p, flags: os.open(p, flags, 0o600)) as fp:
        fcntl.flock(fp, fcntl.LOCK_EX)
        fp.seek(0)
        pending = fp.read()
        if any(line.endswith(suffix) for line in pending.splitlines()):
            return
        if not pending:
            fp.write(HEADER)
        elif not pending.endswith("\n"):
            fp.write("\n")
        fp.write(f"- {datetime.now():%Y-%m-%d %H:%M}{suffix}\n")


def memory_dir(cwd):
    # 默认用 Claude Code 给当前项目建的记忆文件夹；设 CLAUDE_MEMORY_DIR 可固定用一个
    fixed = os.environ.get("CLAUDE_MEMORY_DIR")
    if fixed:
        return Path(os.path.expanduser(fixed))
    return HOME / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", cwd) / "memory"


def load_memories(folder):
    out = []
    for f in sorted(folder.glob("*.md")):
        if f.name == "MEMORY.md":
            continue
        text = f.read_text(errors="ignore")
        parts = text.split("---", 2)
        if len(parts) < 3:
            continue
        head, body = parts[1], parts[2]
        trig = re.search(r"^\s*triggers:\s*(.+)$", head, re.M)
        if not trig:
            continue
        desc = re.search(r"^\s*description:\s*(.+)$", head, re.M)
        how = re.search(r"\*\*How to apply:\*\*\s*(.+)", body)
        tip = (desc.group(1).strip().strip("\"'") if desc else "")
        if how:
            tip += "。做法：" + how.group(1).strip()
        if len(tip) > MAX_CHARS:
            tip = tip[:MAX_CHARS] + "…"
        raw_trig = trig.group(1).strip().strip("\"'")
        words = [w.strip(" \t\"'").lower() for w in raw_trig.split(",") if w.strip(" \t\"'")]
        out.append((f.stem, words, tip))
    return out


def hit(word, text):
    if re.fullmatch(r"[a-z0-9 ._-]+", word):  # 英文词要整词匹配，免得 ui 撞上 build
        return re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", text) is not None
    return word in text


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    prompt = (data.get("prompt") or "").strip()
    cwd = data.get("cwd") or ""
    sid = re.sub(r"[^\w-]", "", data.get("session_id") or "nosession")
    # 斜杠命令、纯系统消息不管
    if not prompt or prompt.startswith("/"):
        return
    user_msg = ATTACHED.sub(" ", prompt).strip()
    if not user_msg or user_msg.startswith(("<", "/")):
        return
    text = user_msg[:SCAN].lower()

    STATE.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for old in STATE.glob("*.json"):  # 一周前的对话状态顺手清掉
        if now - old.stat().st_mtime > 7 * 86400:
            old.unlink(missing_ok=True)
    state_file = STATE / f"{sid}.json"
    try:
        seen = set(json.loads(state_file.read_text()))
    except Exception:
        seen = set()

    lines = []
    for name, words, tip in load_memories(memory_dir(cwd)):
        if len(lines) >= MAX_HITS:
            break
        if name in seen or not any(hit(w, text) for w in words):
            continue
        seen.add(name)
        lines.append(f"- {name}：{tip}（全文 memory/{name}.md）")
    if lines:
        state_file.write_text(json.dumps(sorted(seen), ensure_ascii=False))

    ctx = []
    if lines:
        ctx.append("【钩子·可能相关的记忆，按关键词匹配，与当前任务无关就忽略】\n" + "\n".join(lines))
    correction = CORRECTION.search(user_msg[:800])
    if correction:
        record_correction(cwd, user_msg, correction)
        ctx.append("【钩子】可能有纠正。对照原需求、最新决定和实际结果核实，区分遗漏、改口和普通提问。")

    if ctx:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": "\n".join(ctx)}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
