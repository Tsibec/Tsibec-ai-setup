# Tsibec-ai-setup

[中文](README.zh-CN.md)

The rules, hooks and skills I give Claude Code. The Codex and Gemini rule files are generated from the same source, so one edit reaches all three. This is the setup I use daily, with personal details removed. The rules, skills and code comments are in Chinese, the way I actually use them.

## What's inside

| File | What it is | Where it goes |
|---|---|---|
| `rules/CLAUDE.md` | The source rules: how to talk, when to start building, how to split work, how to verify, how to keep docs | `~/.claude/CLAUDE.md` |
| `rules/AGENTS.md`, `rules/GEMINI.md` | Codex and Gemini versions, generated from the source | `~/.codex/AGENTS.md`, `~/.gemini/config/GEMINI.md` |
| `rules/gen-global.sh`, `rules/global-heads/` | The generator and the parts only one agent gets | run next to the source |
| `hooks/ask-before-heavy.py` | Asks before a Bash command deploys, writes to live Cloudflare resources, pushes to a public repo, deletes a protected folder or downloads a lot | `~/.claude/hooks/` |
| `hooks/memory-recall.py` | Brings up memory notes whose keywords match your message, and logs your corrections | `~/.claude/hooks/` |
| `hooks/task-note.py` | A work note for long tasks; after a compaction or resume the agent is told to read it first | `~/.claude/hooks/` |
| `skills/gpt/` | Claude hands work to GPT: edits in a separate worktree, code review, browser click-through | `~/.claude/skills/` |
| `skills/gemini/` | Claude asks Gemini: second opinions, ideas, images, video and PDFs, and a "make it 100× better" prompt | same |
| `skills/broad-research/` | Research from several angles | same |
| `skills/colab-operator/` | Run jobs on Google Colab GPUs and release the machine afterwards | same |
| `skills/x-post-reader/` | Read X posts, threads, quotes and media without logging in | same |
| `notes/` | How I write rules for agents, and what I ask for in UI work | just read |

## Install

```bash
git clone https://github.com/Tsibec/Tsibec-ai-setup
cd Tsibec-ai-setup
mkdir -p ~/.claude/hooks ~/.claude/skills
cp hooks/*.py ~/.claude/hooks/ && chmod +x ~/.claude/hooks/*.py
cp -R skills/* ~/.claude/skills/
```

These commands overwrite files with the same name. Copy the rule files you want (back up yours first), change the line that asks for Chinese, then merge `settings.example.json` into `~/.claude/settings.json`.

After editing the source, regenerate the other two (this overwrites the targets):

```bash
zsh rules/gen-global.sh ~/.claude/CLAUDE.md ~/.codex/AGENTS.md ~/.gemini/config/GEMINI.md
```

A line ending in `<!-- 仅Claude -->` ("Claude only") is left out of the generated files.

## Requirements

- Claude Code. The hooks and the X reader only need Python 3.
- The GPT and Gemini skills need macOS, zsh and a signed-in [Codex](https://github.com/openai/codex) or Antigravity's `agy`. The scripts default to the command line inside the desktop apps; set `CODEX_BIN` or `AGY_BIN` otherwise. Video needs ffmpeg. The browser click-through (`-b`) needs Node.js, and for Gemini a Chrome DevTools MCP registered in `agy` under the name `browser`.
- The Colab skill needs [google-colab-cli](https://github.com/googlecolab/google-colab-cli) at `~/.local/bin/colab`.
- `~/.claude/本机工具.md`, mentioned in the rules, is your own list of installed tools; create it if you want it.

## Good to know

- `ask-before-heavy.py` only turns a command into a confirmation prompt. It is plain pattern matching, so a command written differently can slip through: a seat belt, not a lock. Environment variables in `settings.example.json` decide what it watches.
- `memory-recall.py` only brings up notes with a `triggers: "deploy, wrangler"` line in their frontmatter. Its correction patterns are Chinese. The log is `~/.claude/纠正记录.md`.
- I also have a hook that splits work by how much quota each agent has left. It depends on my own quota bar, so it isn't included.

## License

MIT. `skills/x-post-reader/scripts/x_thread.py` is adapted from [nyanshiba/muse-tan](https://github.com/nyanshiba/muse-tan) (MIT); see the `LICENSE` next to it.
