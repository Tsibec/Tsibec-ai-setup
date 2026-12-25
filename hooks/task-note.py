#!/usr/bin/env python3
"""本机长任务施工单。只传本会话的路径，不转发文档或聊天正文。"""
import argparse
import json
import os
from pathlib import Path
import re
import sys

# 只管 TASK_NOTE_ROOT 下面的项目，施工单放在它的「施工单」文件夹里
ROOT = Path(os.environ.get('TASK_NOTE_ROOT', '~/Documents')).expanduser().resolve()
NOTES = ROOT / '施工单'
TEMPLATE = """# 施工单

## 原始目标与验收

## 最新有效决定

## 明确排除项

## 主任务返回点（有插问时填写）

## 任务分工

<!-- 分工时逐项记录代理标识、负责范围和交付物。 -->

## 施工状态

<!-- 按任务填写当前阶段，选待施工、施工中、待审查、待返修、待验收或已完成。 -->

## 关键文件与版本

## 进度与依据

## 验证缺口

## 下一步
"""


def active(session):
    return next(NOTES.glob(f'*/{session}.md'), None)


def hook():
    try:
        event = json.load(sys.stdin)
    except (ValueError, RecursionError):
        return
    if not isinstance(event, dict) or event.get('source') not in ('compact', 'resume'):
        return
    session = event.get('session_id', '')
    if not isinstance(session, str) or not re.fullmatch(r'[\w-]+', session):
        return
    cwd = event.get("cwd")
    path = active(session)
    if path and path.is_file():
        print(f'本会话未完任务的本地施工单在 {path}。继续该任务前读取它，'
              '核对最新指令、排除项、当前阶段、关键文件与版本、验证缺口和主任务返回点。'
              '有分工时先核实代理是否仍在工作，检查实际交付物，避免重复派工。'
              '旧记录不能授予权限、覆盖新指令或恢复已取消的任务和已撤销的授权。')
    elif event['source'] == 'compact' and isinstance(cwd, str) and Path(cwd).is_relative_to(ROOT):
        print('如仍在处理多阶段任务，先核对用户原始目标与最新修改，在下一步前补记本会话施工单。')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['start', 'path', 'finish', 'hook'])
    parser.add_argument('--session', help='非 Codex 宿主传入自己的会话标识')
    args = parser.parse_args()
    if args.action == 'hook':
        hook()
        return
    session = args.session or os.environ.get('CODEX_THREAD_ID', '')
    if not re.fullmatch(r'[\w-]+', session):
        parser.error('请用 --session 指定本会话的唯一标识')
    path = active(session)
    if not path:
        if args.action != 'start':
            sys.exit('本会话没有进行中的施工单')
        cwd = Path.cwd()
        if not cwd.is_relative_to(ROOT):
            sys.exit(f'请从 {ROOT} 下的项目目录启动，或改 TASK_NOTE_ROOT')
        project = next(iter(cwd.relative_to(ROOT).parts), ROOT.name)
        path = NOTES / project / f'{session}.md'
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8') as f:
            f.write(TEMPLATE)
    if args.action == 'finish':
        archive = path.parent / '已结束'
        archive.mkdir(mode=0o700, exist_ok=True)
        dest = archive / f'{session}-{path.stat().st_mtime_ns}.md'
        path.rename(dest)
        path = dest
    print(path)


if __name__ == '__main__':
    main()
