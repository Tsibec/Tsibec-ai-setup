# Tsibec-ai-setup

[中文](README.zh-CN.md)

The rules, hooks and skills I give Claude Code, plus the matching rules for Codex and Gemini, so all three work the same way. It's what keeps my AI agents doing what I actually want. Copy what's useful and change the rest.

## What's inside

| Folder | What it is | Where it goes |
|---|---|---|
| `rules/CLAUDE.md` | Global rules: how to discuss, when to plan first, how to build, how to report, when to suggest a fresh conversation | `~/.claude/CLAUDE.md` |
| `rules/AGENTS.md` | The same rules for Codex, plus a section on keeping fixes in scope | `~/.codex/AGENTS.md` |
| `rules/GEMINI.md` | The same rules for Gemini in Antigravity | `~/.gemini/config/GEMINI.md` |
| `hooks/ask-before-heavy.py` | Before a Bash command runs: asks first for deploys, writes to live Cloudflare resources, pushes to your public repos, and downloads likely over 300 MB | `~/.claude/hooks/` |
| `hooks/memory-recall.py` | When you send a message: pulls in the memory notes whose keywords match, and logs messages where you corrected Claude | `~/.claude/hooks/` |
| `settings.example.json` | How to switch the two hooks on | merge into `~/.claude/settings.json` |
| `skills/gpt/` | Claude hands work to GPT through the Codex CLI: code changes in an isolated git worktree, code review, bulk checks, browser click-throughs of a local preview | `~/.claude/skills/gpt/` |
| `skills/gemini/` | Claude asks Gemini through the agy CLI: second opinions, ideas, images, video and PDFs, browser click-throughs | `~/.claude/skills/gemini/` |
| `skills/x-read/` | Claude reads X posts, threads and Articles without logging in | `~/.claude/skills/x-read/` |
| `notes/` | How I write rules for agents, and what I ask for in UI work | read, don't install |

## Install

```bash
git clone https://github.com/czynk5tcn2-afk/Tsibec-ai-setup
cd Tsibec-ai-setup
mkdir -p ~/.claude/hooks ~/.claude/skills
cp hooks/*.py ~/.claude/hooks/ && chmod +x ~/.claude/hooks/*.py
cp -R skills/* ~/.claude/skills/
```

Then copy the rules you want (and edit the language line: mine says Chinese), and merge `settings.example.json` into `~/.claude/settings.json`. In its `env` block, set `ASK_PUBLIC_REPOS` to name fragments of your public repos, and `ASK_PROTECT` to folders that must never be deleted without asking.

## Requirements

- Claude Code.
- The GPT and Gemini skills need macOS and zsh, plus the [Codex CLI](https://github.com/openai/codex) (`codex login`) or `agy` from Google Antigravity, signed in. ffmpeg for video. Set `CODEX_BIN` or `AGY_BIN` if the commands aren't on your PATH.
- The hooks and `x-read` need only Python 3.

## How the hooks behave

- `ask-before-heavy.py` never blocks; it turns the command into a confirmation prompt with the reason, so you decide. It's plain pattern matching, so it can miss a disguised command; treat it as a seatbelt, not a lock.
- `memory-recall.py` reads Claude Code's own memory folder for the project. A memory file opts in with a frontmatter line such as `triggers: "deploy, wrangler"`. At most 2 memories per message and each one once per conversation, so the context stays small. Corrections go to `~/.claude/corrections.md` for you to review.

## License

MIT. `skills/x-read/x_thread.py` is by nyanshiba, MIT; see `skills/x-read/LICENSE`.
