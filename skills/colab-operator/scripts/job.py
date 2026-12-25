#!/usr/bin/env python3
"""在独立命名的 Colab 会话上传指定文件、执行脚本、取回一个文件并释放。"""
import argparse
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time
import uuid

CLI = Path.home() / ".local/bin/colab"


def usage():
    info = subprocess.run([CLI, "usage"], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=45)
    balance = re.search(r"^Current balance: ([+-]?[\d.]+) compute units", info.stdout, re.M)
    rate = re.search(r"^Usage rate: ([\d.]+)/hr", info.stdout, re.M)
    active = re.search(r"^Active assignments: (\d+)", info.stdout, re.M)
    if info.returncode or not (balance and rate and active):
        raise SystemExit("无法查询额度，请在本人终端检查 colab usage 和登录状态。")
    print(f"余额 {balance[1]} CU，全账号 {rate[1]} CU/小时，使用中 {active[1]} 台", flush=True)
    return float(balance[1]), float(rate[1])


def check_transfer(size, limit):
    # 文件接口传输 Base64。网络协议和脚本打印的内容另计。
    estimate = 4 * ((size + 2) // 3) / 1_000_000
    if estimate > limit:
        raise SystemExit(f"预计文件上下行约 {estimate:.1f} MB，超过本次 {limit} MB 预算，停止传输。")


def interrupt(signum, frame):
    raise SystemExit(128 + signum)


def main():
    if sys.argv[1:] == ["--usage"]:
        usage()
        return
    parser = argparse.ArgumentParser(description=__doc__, epilog="仅查用量可单独运行 job.py --usage")
    parser.add_argument("--transfer-mb", type=int, default=300, help="文件传输估算上限，超过 300 MB 须先获用户同意")
    parser.add_argument("script", type=Path, help="在云端运行的本地 .py 文件")
    parser.add_argument("--agent", required=True, choices=["codex", "claude", "agy"])
    parser.add_argument("--gpu", choices=["T4", "L4", "A100", "H100", "G4"], help="省略则用 CPU")
    parser.add_argument("--minutes", required=True, type=int, help="开机至取回的时间上限（分钟）")
    parser.add_argument("--input", action="append", default=[], type=Path, help="按原名上传，可重复")
    parser.add_argument("--output", type=Path, help="从 /content 取回同名文件至本地新路径")
    args = parser.parse_args()
    if args.minutes < 1 or args.script.suffix != ".py":
        parser.error("请提供正整数分钟和 .py 脚本")
    for path in [args.script, *args.input]:
        if not path.is_file() or not os.access(path, os.R_OK):
            parser.error(f"文件不可读 {path}")
    if len({p.name for p in args.input}) != len(args.input):
        parser.error("上传文件不能重名")
    out = args.output
    if out and (os.path.lexists(out) or not out.parent.is_dir() or
                not os.access(out.parent, os.W_OK) or out.name in {p.name for p in args.input}):
        parser.error("输出需使用可写目录中的新文件名，且不能与输入同名")
    upload_size = sum(path.stat().st_size for path in [args.script, *args.input])
    check_transfer(upload_size, args.transfer_mb)
    if usage()[0] <= 0:
        raise SystemExit("没有可用计算单位，未开机。")

    name = f"{args.agent}-{uuid.uuid4().hex[:12]}"
    print(f"本次会话 {name}", flush=True)
    deadline = time.monotonic() + args.minutes * 60

    def call(action, *params, code=None):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SystemExit("已到任务时限")
        # CLI 的错误可能包含授权网址或代理令牌，只展示成功任务的标准输出。
        result = subprocess.run([CLI, action, "-s", name, *params], check=True,
                                timeout=remaining, text=True, capture_output=True,
                                input=code, stdin=subprocess.DEVNULL if code is None else None)
        return result.stdout

    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupt)
    try:
        call("new", *(["--gpu", args.gpu] if args.gpu else []))
        balance, rate = usage()
        estimate = rate * max(0, deadline - time.monotonic()) / 3600
        if balance <= 0 or estimate > balance:
            raise SystemExit(f"余额不足以覆盖剩余时限，按当前账号费率预计需 {estimate:.2f} CU。")
        for path in args.input:
            call("upload", path.absolute(), "/content/" + path.name)
        output = call("exec", "--timeout", "0", "-f", args.script.absolute())
        if output:
            print(output, end="", flush=True)
        if out:
            remote = "/content/" + out.name
            probe = f"import os; print('COLAB_BYTES', os.path.getsize({remote!r}))"
            size = re.search(r"^COLAB_BYTES (\d+)$", call("exec", code=probe), re.M)
            if not size:
                raise SystemExit("无法核对产物大小，未下载。")
            check_transfer(upload_size + int(size[1]), args.transfer_mb)
            with tempfile.TemporaryDirectory(dir=out.parent) as staging:
                data = Path(staging) / "download"
                call("download", remote, data.absolute())
                if data.stat().st_size != int(size[1]):
                    raise SystemExit("下载大小和远端不同，未写入目标文件。")
                os.link(data, out)  # 同目录原子落盘，不覆盖运行中出现的同名文件
    finally:
        for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            signal.signal(sig, signal.SIG_IGN)
        try:
            subprocess.run([CLI, "stop", "-s", name], check=True, timeout=60,
                           stdin=subprocess.DEVNULL, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            raise SystemExit(f"无法确认释放 {name}，请立即用 colab sessions 核对，勿停其他实例。")
        print(f"已释放 {name}", flush=True)
        usage()


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
