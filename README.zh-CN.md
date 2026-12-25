# Tsibec-ai-setup

[English](README.md)

我给 Claude Code 定的规矩、钩子和技能。Codex 和 Gemini 的规矩由同一份正本生成，改一处，三家同步。这就是我日常在用的那套，删掉了个人信息。有用的拿走，其余按自己习惯改。

## 里面有什么

| 文件 | 是什么 | 放到哪里 |
|---|---|---|
| `rules/CLAUDE.md` | 规矩正本：怎么沟通、什么时候动手、怎么分工、怎么验收、长任务和文档怎么维护 | `~/.claude/CLAUDE.md` |
| `rules/AGENTS.md`、`rules/GEMINI.md` | 由正本生成的 Codex、Gemini 版 | `~/.codex/AGENTS.md`、`~/.gemini/config/GEMINI.md` |
| `rules/gen-global.sh`、`rules/global-heads/` | 生成脚本，和各家独有的头尾 | 和正本放在一起跑 |
| `hooks/ask-before-heavy.py` | Bash 命令执行前拦一下：部署、线上 Cloudflare 写操作、推公开库、删受保护文件夹、大下载，先问你 | `~/.claude/hooks/` |
| `hooks/memory-recall.py` | 你发消息时调出关键词对得上的记忆，并记下你纠正它的话 | `~/.claude/hooks/` |
| `hooks/task-note.py` | 长任务写施工单，对话压缩或恢复后提醒先读 | `~/.claude/hooks/` |
| `skills/gpt/` | Claude 把活交给 GPT：独立副本里改代码、代码审查、浏览器点验 | `~/.claude/skills/` |
| `skills/gemini/` | Claude 问 Gemini：第二意见、出点子、看图片视频和 PDF、「优化一百倍」提示词 | 同上 |
| `skills/broad-research/` | 多角度调研 | 同上 |
| `skills/colab-operator/` | 用 Google Colab 显卡跑任务，跑完自动关机 | 同上 |
| `skills/x-post-reader/` | 不登录读 X 的帖子、长串、引用和媒体 | 同上 |
| `notes/` | 我怎么给 AI 写规矩、做界面会提哪些要求（英文） | 看看就好 |

## 安装

```bash
git clone https://github.com/Tsibec/Tsibec-ai-setup
cd Tsibec-ai-setup
mkdir -p ~/.claude/hooks ~/.claude/skills
cp hooks/*.py ~/.claude/hooks/ && chmod +x ~/.claude/hooks/*.py
cp -R skills/* ~/.claude/skills/
```

这些命令会覆盖同名文件。规矩文件挑着复制（已有的先备份），再把 `settings.example.json` 合并进 `~/.claude/settings.json`。

改了正本后生成另外两份（会覆盖目标文件）：

```bash
zsh rules/gen-global.sh ~/.claude/CLAUDE.md ~/.codex/AGENTS.md ~/.gemini/config/GEMINI.md
```

只给某一家看的行，行尾标 `<!-- 仅Claude -->`，生成时去掉。

## 需要什么

- Claude Code。钩子和读 X 的技能只要 Python 3。
- GPT、Gemini 两个技能要 macOS 和 zsh，装好并登录 [Codex](https://github.com/openai/codex) 或 Antigravity 自带的 `agy`。脚本默认用桌面 App 里的命令行，装在别处就设 `CODEX_BIN`、`AGY_BIN`。处理视频要 ffmpeg。浏览器点验（`-b`）要 Node.js；Gemini 的还要先在 `agy` 里登记一个名为 `browser` 的 Chrome DevTools MCP。
- Colab 技能要 [google-colab-cli](https://github.com/googlecolab/google-colab-cli)，装在 `~/.local/bin/colab`。
- 规矩里提到的 `~/.claude/本机工具.md` 是你自己的工具清单，按需建。

## 要知道的

- `ask-before-heavy.py` 只把命令变成确认提示。它是简单的模式匹配，换个写法可能漏过去，当安全带用，别当锁。拦哪些由几个环境变量决定，见 `settings.example.json`。
- `memory-recall.py` 只调出开头 frontmatter 里写了 `triggers: "部署, wrangler"` 的记忆。纠正记录在 `~/.claude/纠正记录.md`。
- 我还有个按三家剩余额度派活的钩子，依赖我自己的额度条，没放进来。思路是每条消息附一行「各家还剩多少」，让 Claude 照着分工。

## 许可证

MIT。`skills/x-post-reader/scripts/x_thread.py` 改自 [nyanshiba/muse-tan](https://github.com/nyanshiba/muse-tan)（MIT），见同目录 `LICENSE`。
