#!/usr/bin/env python3
# Claude Code UserPromptSubmit hook. Pure local text matching, no model calls.
# 1. If the message contains a keyword from a memory file's `triggers:` line, the gist of that memory
#    (its description plus its "**How to apply:**" line) is added to the context.
#    Each memory at most once per conversation, at most 2 per message, about 240 characters each.
# 2. If the message looks like a correction ("again?", "I already said", "that's wrong" ...), the message is
#    appended to ~/.claude/corrections.md (not to the context), and Claude gets a one-line nudge to re-check
#    before answering. Review that file now and then: move what's worth keeping into memory or CLAUDE.md,
#    then delete the handled lines.
#
# Memory files are the ones Claude Code keeps per project (~/.claude/projects/<project>/memory/*.md).
# Set CLAUDE_MEMORY_DIR to use one fixed folder for every project instead.
# A memory file opts in with a frontmatter line like:
#   triggers: "deploy, wrangler, cloudflare"
import json, os, re, sys, time
from datetime import datetime
from pathlib import Path

HOME = Path.home()
STATE = HOME / ".claude/hooks/state"
LOG = HOME / ".claude/corrections.md"
MAX_HITS, MAX_CHARS, SCAN = 2, 240, 1500

CORRECTION = re.compile(
    r"怎么又|又(忘|犯|错|搞|来了|出bug|没)|不是说|不是让你|我不是(说|让|刚)|我说的是|我说了|"
    r"说过(了|多少)|跟你说过|降智|😡|搞错|你错了|不对[，,。！!？?\s]|误解|别再|还是没|"
    r"怎么还(是|在|没)|提醒过|几遍|"
    r"\b(again\?|i (already )?(said|told you)|that'?s (not|wrong)|you('re| are) wrong|"
    r"not what i (said|asked)|stop doing|still (not|doesn'?t|broken))", re.I)


def memory_dir(cwd):
    fixed = os.environ.get("CLAUDE_MEMORY_DIR")
    if fixed:
        return Path(os.path.expanduser(fixed))
    return HOME / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", cwd) / "memory"


def load_memories(mem):
    out = []
    for f in sorted(mem.glob("*.md")):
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
            tip += ". How to apply: " + how.group(1).strip()
        if len(tip) > MAX_CHARS:
            tip = tip[:MAX_CHARS] + "…"
        raw_trig = trig.group(1).strip().strip("\"'")
        words = [w.strip(" \t\"'").lower() for w in raw_trig.split(",") if w.strip(" \t\"'")]
        out.append((f.stem, words, tip))
    return out


def hit(word, text):
    if re.fullmatch(r"[a-z0-9 ._-]+", word):  # Latin keywords match whole words only, so "ui" doesn't hit "build"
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
    # Skip slash commands and system messages
    if not prompt or prompt.startswith(("<", "/")):
        return
    text = prompt[:SCAN].lower()

    STATE.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for old in STATE.glob("*.json"):  # clear conversation state older than a week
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
        lines.append(f"- {name}: {tip} (full text: memory/{name}.md)")
    if lines:
        state_file.write_text(json.dumps(sorted(seen), ensure_ascii=False))

    ctx = []
    if lines:
        ctx.append("[hook: related memories, follow them]\n" + "\n".join(lines))
    if CORRECTION.search(prompt[:800]):
        if not LOG.exists():
            LOG.write_text("# Corrections\n\nThe hook logs messages where the user corrected Claude. Review now and then: "
                           "move what's worth keeping into memory or CLAUDE.md, then delete the handled lines.\n\n")
        where = cwd.replace(str(HOME), "~") or "?"
        one = re.sub(r"\s+", " ", prompt)[:300]
        with LOG.open("a") as fp:
            fp.write(f"- {datetime.now():%Y-%m-%d %H:%M} | {where} | {one}\n")
        ctx.append("[hook] This looks like a correction: re-check the data or the user's exact words before answering. "
                   "If you were wrong, say so plainly; don't argue.")

    if ctx:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": "\n".join(ctx)}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
