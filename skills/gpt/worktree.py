"""从派工起点合并工作树的最终内容，不改副本的真实暂存区。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def git(path, *args, **kw):
    return subprocess.run(['git', '-C', path, *args], check=True,
                          stdout=subprocess.PIPE, **kw).stdout


def revision(repo):
    return git(repo, 'rev-parse', 'HEAD').decode().strip()


def paths(repo, *args):
    return set(git(repo, *args, '-z').rstrip(b'\0').split(b'\0')) - {b''}


def main_changes(main, base):
    # 同时看提交、暂存、工作区和新文件。单看最终 diff 会漏掉被抵消的暂存修改。
    return (paths(main, 'diff', '--no-renames', '--name-only', base, 'HEAD')
            | paths(main, 'diff', '--no-renames', '--cached', '--name-only')
            | paths(main, 'diff', '--no-renames', '--name-only')
            | paths(main, 'ls-files', '--others', '--exclude-standard'))


def show(names):
    return '、'.join(os.fsdecode(p) for p in sorted(names)[:18]) + f'（共 {len(names)} 个）'


def transfer(main, wt, base, preview):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / 'index'))
        git(wt, 'read-tree', 'HEAD', env=env)
        git(wt, 'add', '-A', env=env)
        args = ['diff', '--cached', '--no-renames', '--no-ext-diff', '--no-textconv', base]
        if preview:
            for flag in ['--stat', '--patch']:
                subprocess.run(['git', '-C', wt, *args, flag], check=True, env=env)
            return
        names = set(git(wt, *args, '--name-only', '-z', env=env).split(b'\0')) - {b''}
        if not names:
            sys.exit('副本相对派工起点没有改动，副本保留。')
        conflicts = names & main_changes(main, base)
        if conflicts:
            sys.exit('主项目也改了这些文件，两边均保留，请先核对：' + show(conflicts))
        patch = Path(tmp) / 'changes.patch'
        with patch.open('wb') as f:
            subprocess.run(['git', '-C', wt, *args, '--binary', '--full-index'],
                           check=True, env=env, stdout=f)
        # git apply 默认整份成功或整份不变。--index 只暂存本次涉及的文件。
        git(main, 'apply', '--index', '--check', patch)
        git(main, 'apply', '--index', patch)
        print('已搬回主项目，尚未提交：' + show(names))


def run():
    cli = argparse.ArgumentParser()
    cli.add_argument('cmd', choices=('check','diff','apply','drop','record'))
    cli.add_argument('path', type=Path)
    cli.add_argument('--base')
    cli.add_argument('--session')
    args = cli.parse_args()
    wt = args.path.resolve()
    admin = Path(os.fsdecode(git(wt, 'rev-parse','--absolute-git-dir').strip()))
    common = Path(os.fsdecode(git(wt, 'rev-parse','--path-format=absolute','--git-common-dir').strip()))
    main = common.parent
    if admin.parent != common / 'worktrees' or wt != Path(os.fsdecode(git(wt,'rev-parse','--show-toplevel').strip())).resolve():
        sys.exit('请指定独立工作副本的根目录，不能使用主项目。')
    if args.cmd == 'drop':
        git(main, 'worktree', 'remove', '--force', wt)
        print('已丢弃指定副本。')
        return
    meta = admin / 'ai-task.json'
    if meta.exists():
        info = json.loads(meta.read_text())
        base = info['base']
        if args.session and info.get('session') and args.session != info['session']:
            sys.exit('会话号和副本不匹配，请用原副本续写。')
    else:
        starts = git(wt, 'reflog', 'show', '--format=%H', 'HEAD').decode().splitlines()
        base = args.base or (starts[-1] if starts else None)
        if not base:
            sys.exit('没有派工起点，请先核对原始提交。')
        if args.cmd == 'record':
            if starts and starts[-1] != base:
                sys.exit('实际副本起点与派工时不同，保留副本供核对。')
            meta.write_text(json.dumps({'base':base,'session':args.session})+'\n')
    for repo in [wt,main]:
        git(repo,'merge-base','--is-ancestor',base,'HEAD')
    if args.cmd in ('check','record'):
        print(f'派工起点 {base[:10]}，主项目 {revision(main)[:10]}，副本 {revision(wt)[:10]}')
        changed = main_changes(main,base)
        if changed:
            print(f'主项目 {main} 有变化：{show(changed)}。如影响本任务，先核对最新内容，不要按旧版覆盖。')
        return
    transfer(main,wt,base,args.cmd=='diff')
    if args.cmd == 'apply':
        git(main,'worktree','remove','--force',wt)
        print('已移除合入的副本。')


if __name__ == '__main__':
    try:
        run()
    except subprocess.CalledProcessError as exc:
        sys.exit('Git 操作未完成，请保留副本并核对状态：' + ' '.join(map(str,exc.cmd)))
