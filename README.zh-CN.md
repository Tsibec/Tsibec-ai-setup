# Tsibec-ai-setup

[English](README.md)

我给 Claude Code 配的规矩、钩子和技能，外加给 Codex 和 Gemini 的同款规矩，让三家做事的方式保持一致。靠它们，我的 AI 助手才会照我真正想要的去做。有用的拿走，其余的按自己习惯改。

## 里面有什么

| 文件夹 | 是什么 | 放到哪里 |
|---|---|---|
| `rules/CLAUDE.md` | 全局规矩：怎么讨论、什么时候先出计划、怎么动手、怎么汇报、什么时候建议换个新对话 | `~/.claude/CLAUDE.md` |
| `rules/AGENTS.md` | 给 Codex 的同一套规矩，另加一节“修复别越界” | `~/.codex/AGENTS.md` |
| `rules/GEMINI.md` | 给 Antigravity 里 Gemini 的同一套规矩 | `~/.gemini/config/GEMINI.md` |
| `hooks/ask-before-heavy.py` | 在 Bash 命令执行前拦一下：部署、写线上 Cloudflare 资源、推送到你的公开库、下载大概超过 300 MB 的东西，都会先问你 | `~/.claude/hooks/` |
| `hooks/memory-recall.py` | 你每发一条消息：自动调出关键词对得上的记忆笔记，并记下你纠正 Claude 的那些话 | `~/.claude/hooks/` |
| `settings.example.json` | 怎么打开这两个钩子 | 合并进 `~/.claude/settings.json` |
| `skills/gpt/` | Claude 通过 Codex CLI 把活交给 GPT：在独立的 git worktree 里改代码、代码审查、批量检查、在本地预览里用浏览器点一遍 | `~/.claude/skills/gpt/` |
| `skills/gemini/` | Claude 通过 agy CLI 问 Gemini：第二意见、出点子、看图片视频和 PDF、用浏览器点一遍 | `~/.claude/skills/gemini/` |
| `skills/x-read/` | Claude 不登录也能读 X 的帖子、长串和文章（Articles） | `~/.claude/skills/x-read/` |
| `notes/` | 我怎么给 AI 写规矩，以及做界面时我会提哪些要求 | 看看就好，不用安装 |

## 安装

```bash
git clone https://github.com/czynk5tcn2-afk/Tsibec-ai-setup
cd Tsibec-ai-setup
mkdir -p ~/.claude/hooks ~/.claude/skills
cp hooks/*.py ~/.claude/hooks/ && chmod +x ~/.claude/hooks/*.py
cp -R skills/* ~/.claude/skills/
```

然后挑你想要的规矩文件复制过去（记得改一下里面指定语言的那一行，我写的是中文），再把 `settings.example.json` 合并进 `~/.claude/settings.json`。在它的 `env` 里，把 `ASK_PUBLIC_REPOS` 设成你公开库名字里的片段，把 `ASK_PROTECT` 设成不经询问绝不能删的文件夹。

## 需要什么

- Claude Code。
- GPT 和 Gemini 两个技能需要 macOS 和 zsh，另外要装好并登录 [Codex CLI](https://github.com/openai/codex)（`codex login`），或 Google Antigravity 自带的 `agy`。处理视频要 ffmpeg。如果这些命令不在 PATH 里，设置 `CODEX_BIN` 或 `AGY_BIN`。
- 钩子和 `x-read` 只需要 Python 3。

## 钩子怎么工作

- `ask-before-heavy.py` 从不直接拦死命令；它把命令变成一个带理由的确认提示，由你来决定。它只是简单的模式匹配，换个写法的命令可能漏过去，所以把它当安全带，别当锁。
- `memory-recall.py` 读的是 Claude Code 自己为这个项目建的记忆文件夹。记忆文件要在开头的 frontmatter 里加一行，比如 `triggers: "deploy, wrangler"`，才会被它调出。每条消息最多调 2 条记忆，每条记忆一个对话里只调一次，免得上下文膨胀。你纠正 Claude 的话会记到 `~/.claude/corrections.md`，方便你回头看。

## 许可证

MIT。`skills/x-read/x_thread.py` 的作者是 nyanshiba，同样是 MIT；见 `skills/x-read/LICENSE`。
