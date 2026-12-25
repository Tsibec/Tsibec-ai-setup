#!/bin/zsh
# wt.sh diff|check|apply|drop <副本>；ask.sh 首轮完成后用 record 保存起点。
exec python3 -I "${0:A:h}/worktree.py" "$@"
