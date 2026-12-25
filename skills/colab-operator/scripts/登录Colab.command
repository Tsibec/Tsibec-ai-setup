#!/bin/zsh
# 只把官方 CLI 输出的 Google 登录网址交给 Chrome。授权码直接输入 CLI。
set -eu
cd "$HOME"
if [[ ! -t 0 || ! -t 1 ]]; then
  print -u2 '请在 Mac 终端中打开，授权码只粘贴到本窗口。'
  exit 1
fi
print '【Colab 登录】只查余额，不开机器，不充值。已登录会直接显示余额。'
print '① Chrome 打开后选有 Colab 算力的账号，允许 Google Colab 访问。在最后的 Google 页面复制授权码。'
print '② 回到这个终端，按 ⌘V 粘贴，再按回车。输入被隐藏，屏幕上不出现字符是正常的。'
print '请勿粘贴网址。不要把授权码发给 AI。'
show_login() {
  local line
  while IFS= read -r line; do
    case "$line" in
      '  https://accounts.google.com/o/oauth2/'*)
        /usr/bin/open -a 'Google Chrome' "${line#  }" || print -r -- "$line" ;;
      *) print -r -- "$line" ;;
    esac
  done
}
saved=$(stty -g)
trap 'stty "$saved"' EXIT
stty -echo
if "$HOME/.local/bin/colab" usage 2> >(show_login >&2); then
  print '\n查询成功。如上方显示余额，可关闭本窗口。'
else
  print -u2 '\n查询未成功。请重新打开本文件，使用新页面的授权码。'
  exit 1
fi
