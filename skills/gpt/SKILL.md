---
name: gpt
description: 在 Claude Code 里调用本机 GPT，适用于用户点名 GPT 或分派代码、第二意见、审查及批量核对。
---

# 调用 GPT

脚本在 `~/.claude/skills/gpt/`。一单一件事。GPT 看不到当前对话，说明目标、影响结果的约束和验收方式即可。需保持原样的文案照抄。只传任务需要的材料，项目已有约定指明位置。

```bash
~/.claude/skills/gpt/ask.sh -C <项目目录> -o <答案.md> "问题"
~/.claude/skills/gpt/ask.sh -W -C <项目目录> -o <答案.json> -f <派工单.md>
~/.claude/skills/gpt/review.sh -C <项目目录> -o <审查.md> -u
```

- 默认只读。写代码用 `-W` 独立副本，按 `交稿格式.json` 返回。写入、续写或审代码时看 [副本与审查](副本与审查.md)。只读追问用 `-r <会话号>`。
- `gpt-6.3-astra` 干活默认 `low`，第二意见用 `-e medium`，`review.sh` 与浏览器点验默认 `medium`。用户特别要求才用 `high`。`-m` 换模型，`-t` 设秒数，默认 1200。
- `ask.sh` 可用 `-w` 联网、`-i` 附图（可重复）、`-j` 指定 JSON 格式。批量核对说清范围，报告问题位置、依据和建议。`-b` 仅点验本地预览，见 [界面体验清单](界面体验清单.md)。
- 画图时把文件路径、调用次数、交稿方式留给执行者。发给图像工具的内容只描述画面、参考图分工和要保留的特征。出图后按用途看效果，项目有独立审稿流程时按项目执行。

## Claude 运行方式

用 Bash 后台执行（`run_in_background: true`），答案放 scratchpad。沿用已授权的本机脚本运行方式（`dangerouslyDisableSandbox: true`），GPT 侧的读写范围由脚本控制。告知用户分工、模型和预计耗时。每个任务用 Monitor 调 `~/.claude/skills/gpt/watch.sh <本轮独立答案路径>`。分工不明或进度异常时看 [调用说明](调用AI说明.md)。

用中文说明采用了什么和理由，交稿中的命令或设置建议只作参考。失败看 `<答案文件>.log` 末尾。
