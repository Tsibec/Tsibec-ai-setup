#!/usr/bin/env python3
# Claude Code PreToolUse hook for Bash: deploys, writes to live cloud resources, pushes to public repos,
# and downloads/installs likely over 300 MB all get a confirmation prompt instead of running straight away.
# Pure local pattern matching, no model calls.
#
# Settings (environment variables, optional):
#   ASK_PUBLIC_REPOS  comma-separated name fragments of your public repos; a git push whose repo path or
#                     arguments contain one of them asks first. Example: "MyName-,my-portfolio"
#   ASK_PROTECT       comma-separated paths that must not be deleted or renamed without asking
#                     (each path itself, and wiping everything directly inside it). Example: "~/Projects"
import json, os, re, shlex, sys

HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][\w-]*)\1")
REDIR = re.compile(r"^\d*(?:&>>?|>>?&?|<&?)")
WRAPPERS = {"env", "time", "nice", "nohup", "command", "exec", "sudo", "builtin", "noglob", "caffeinate",
            "then", "do", "else", "elif", "if", "while", "until", "{", "!", "cross-env"}
SHELLS = {"sh", "bash", "zsh", "dash", "fish"}
PUBLIC_REPOS = tuple(k.strip() for k in os.environ.get("ASK_PUBLIC_REPOS", "").split(",") if k.strip())
ML_PKGS = re.compile(r"^(?:torch\w*|tensorflow\w*|jax\w*|transformers|opencv\S*|mlx\S*|vllm)(?:[=<>!~\[].*)?$", re.I)


def norm_ci(p):
    return os.path.normpath(p).lower()


PROTECT_CI = [norm_ci(os.path.expanduser(k.strip())) for k in os.environ.get("ASK_PROTECT", "").split(",") if k.strip()]


def ask(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))
    sys.exit(0)


def ask_heavy(what):
    ask(f"{what}: may download a lot. If it's likely over 300 MB, ask the user first and say roughly how big; if it's clearly small, it can go ahead.")


def strip_heredocs(cmd):
    lines, out, i = cmd.split("\n"), [], 0
    while i < len(lines):
        out.append(lines[i])
        tags = [m.group(2) for m in HEREDOC.finditer(lines[i])]
        i += 1
        for tag in tags:
            while i < len(lines) and lines[i].strip() != tag:
                i += 1
            i += 1
    return "\n".join(out)


def split_segments(cmd):
    segs, cur, quote, i = [], [], None, 0
    while i < len(cmd):
        c = cmd[i]
        if quote:
            cur.append(c)
            if c == "\\" and quote == '"' and i + 1 < len(cmd):
                cur += [cmd[i + 1]]
                i += 2
                continue
            if c == quote:
                quote = None
        elif c == "\\" and i + 1 < len(cmd):
            cur += [c, cmd[i + 1]]
            i += 2
            continue
        elif c in "'\"":
            quote = c
            cur.append(c)
        elif c == "#" and (not cur or cur[-1] in " \t"):
            while i < len(cmd) and cmd[i] != "\n":
                i += 1
            continue
        elif c in ";&|\n()`":
            segs.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    segs.append("".join(cur))
    return [s for s in segs if s.strip()]


def words_of(seg):
    try:
        ws = shlex.split(seg)
    except ValueError:
        ws = seg.split()
    out, skip = [], False
    for w in ws:
        if skip:
            skip = False
            continue
        m = REDIR.match(w)
        if m:
            skip = m.end() == len(w)
            continue
        out.append(w)
    return out


def prog_name(w):
    b = os.path.basename(w)
    if not b.startswith("@"):
        b = re.sub(r"@[\w.^~-]*$", "", b)
    return "python" if re.fullmatch(r"python[\d.]*", b) else b


def resolve(base, target):
    return os.path.normpath(os.path.join(base, os.path.expanduser(target)))


def unwrap(ws):
    while ws:
        w, p = ws[0], prog_name(ws[0])
        if re.match(r"^[A-Za-z_]\w*=", w):
            ws = ws[1:]
        elif p in WRAPPERS:
            ws = ws[1:]
            while ws and ws[0].startswith("-") and ws[0] != "--":
                ws = ws[1:]
            if ws and ws[0] == "--":
                ws = ws[1:]
        elif p in ("npx", "bunx", "pnpx"):
            ws = ws[1:]
            while ws and ws[0].startswith("-"):
                ws = ws[2:] if ws[0] in ("-p", "--package") else ws[1:]
        else:
            break
    return ws


def check_tokens(ws, cur_cwd, depth=0):
    if not ws or depth > 5:
        return
    p, rest = prog_name(ws[0]), ws[1:]

    if p in SHELLS:
        for i, w in enumerate(rest):
            if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", w) and i + 1 < len(rest):
                check_cmd(rest[i + 1], cur_cwd, depth + 1)
                return
            if not w.startswith("-"):
                return
        return

    if p == "git":
        git_cwd, i = cur_cwd, 0
        while i < len(rest):
            w = rest[i]
            if w == "-C" and i + 1 < len(rest):
                git_cwd = resolve(git_cwd, rest[i + 1])
                i += 2
            elif w in ("--git-dir", "--work-tree") and i + 1 < len(rest):
                p_val = resolve(git_cwd, rest[i + 1])
                if w == "--git-dir" and os.path.basename(p_val) == ".git":
                    p_val = os.path.dirname(p_val)
                git_cwd = p_val
                i += 2
            elif w.startswith(("--git-dir=", "--work-tree=")):
                k, v = w.split("=", 1)
                p_val = resolve(git_cwd, v)
                if k == "--git-dir" and os.path.basename(p_val) == ".git":
                    p_val = os.path.dirname(p_val)
                git_cwd = p_val
                i += 1
            elif w in ("-c", "--namespace") and i + 1 < len(rest):
                i += 2
            elif w.startswith("-"):
                i += 1
            else:
                break
        if i >= len(rest):
            return
        sub, args = rest[i], rest[i + 1:]
        if sub == "push":
            remote = None
            j = 0
            while j < len(args):
                a = args[j]
                if a == "--":
                    if j + 1 < len(args):
                        remote = args[j + 1]
                    break
                if a in ("-o", "--push-option", "--repo", "--receive-pack", "--exec") and j + 1 < len(args):
                    j += 2
                    continue
                if a.startswith("-"):
                    j += 1
                    continue
                remote = a
                break
            if remote == "upstream":
                ask("Pushing to upstream (the original author's repo): confirm this is intended.")
            if any(k.lower() in norm_ci(git_cwd) or any(k.lower() in a.lower() for a in args) for k in PUBLIC_REPOS):
                ask("Pushing to a public repo: ask the user before every push to a public repo.")
        if sub == "clone" and not any(a == "--depth" or a.startswith("--depth=") for a in args):
            ask_heavy("Full git clone (no --depth)")
        return

    if p in ("mv", "rm", "trash", "rmdir", "unlink"):
        paths, has_target_dir, j = [], False, 0
        while j < len(rest):
            a = rest[j]
            if a == "--":
                paths.extend(rest[j + 1:])
                break
            if a in ("-t", "--target-directory") and j + 1 < len(rest):
                has_target_dir = True
                j += 2
                continue
            if a.startswith("--target-directory="):
                has_target_dir = True
                j += 1
                continue
            if a.startswith("-"):
                j += 1
                continue
            paths.append(a)
            j += 1
        check_paths = paths[:-1] if (p == "mv" and not has_target_dir and len(paths) >= 2) else paths
        for a in check_paths:
            target_ci = norm_ci(resolve(cur_cwd, a))
            for root in PROTECT_CI:
                inside = os.path.relpath(target_ci, root).split(os.sep)
                wipe = len(inside) == 1 and inside[0] in ("*", ".*", "**")
                if target_ci == root or wipe:
                    ask("Deleting or renaming a protected folder (ASK_PROTECT): other things depend on this path. Confirm first.")
        return

    if p == "gh":
        pos = [w for w in rest if not w.startswith("-")]
        if len(pos) >= 2 and pos[0] == "workflow" and pos[1] == "run":
            if any(re.search(r"deploy", a, re.I) for a in rest):
                ask("GitHub Actions deploy workflow: this deploys to production. Only with the user's explicit OK.")
        return

    if p == "wrangler":
        pos = []
        i = 0
        while i < len(rest):
            w = rest[i]
            if w in ("-c", "--config", "--cwd", "-e", "--env", "--name", "--project-name", "--branch",
                     "--command", "--file", "--persist-to", "--var", "--outdir") and i + 1 < len(rest):
                i += 2
            elif w.startswith("-"):
                i += 1
            else:
                pos.append(w)
                i += 1
        head2, head3 = tuple(pos[:2]), tuple(pos[:3])
        if (pos[:1] in (["deploy"], ["publish"])
                or head2 in (("pages", "deploy"), ("pages", "publish"), ("pages", "upload"),
                             ("versions", "deploy"), ("versions", "upload"))):
            ask("Deploy command: the user approves every deploy (say what changed and which version). Allow only if they approved this one in the conversation.")
        if ((head2 == ("d1", "execute") or head3 == ("d1", "migrations", "apply")) and "--remote" in rest) \
                or pos[:1] == ["delete"] \
                or head2 in (("secret", "put"), ("secret", "delete"), ("secret", "bulk")) \
                or head3 in (("r2", "bucket", "delete"), ("kv", "namespace", "delete")):
            ask("Write to a live Cloudflare database, secret or resource: this changes production. Only with the user's explicit OK.")
        return

    if p in ("netlify", "cf") and "deploy" in rest:
        ask("Deploy command: the user approves every deploy (say what changed and which version). Allow only if they approved this one in the conversation.")
    if p == "vercel" and any(w in ("deploy", "--prod") for w in rest):
        ask("Deploy command: the user approves every deploy (say what changed and which version). Allow only if they approved this one in the conversation.")

    if p in ("npm", "pnpm", "yarn", "bun"):
        pkg_cwd, i = cur_cwd, 0
        while i < len(rest) and rest[i].startswith("-"):
            w = rest[i]
            if w in ("--prefix", "-C", "--dir", "--cwd") and i + 1 < len(rest):
                pkg_cwd = resolve(pkg_cwd, rest[i + 1])
                i += 2
                continue
            m = re.match(r"--(?:prefix|dir|cwd)=(.+)", w)
            if m:
                pkg_cwd = resolve(pkg_cwd, m.group(1))
            i += 2 if w in ("--filter", "-F", "--workspace", "-w") else 1
        pos = rest[i:]
        if pos[:1] == ["deploy"] or pos[:2] == ["run", "deploy"]:
            ask("Deploy command: the user approves every deploy (say what changed and which version). Allow only if they approved this one in the conversation.")
        if pos[:1] in (["exec"], ["dlx"], ["x"]):
            args = pos[1:]
            while args and args[0].startswith("-"):
                args = args[1:]
            check_tokens(unwrap(args), pkg_cwd, depth + 1)
            return
        is_full_install = (
            (p == "yarn" and (not pos or (pos[0] == "install" and all(a.startswith("-") for a in pos[1:]))))
            or (pos and pos[0] in ("install", "i", "ci") and all(a.startswith("-") for a in pos[1:]))
        )
        if is_full_install and not os.path.isdir(os.path.join(pkg_cwd, "node_modules")):
            ask("Fresh dependency install (no node_modules here yet): often several hundred MB. Ask the user first and say roughly how big.")
        return

    if p == "brew":
        if (rest[:1] in (["install"], ["reinstall"]) and "--cask" in rest) \
                or (rest[:1] == ["upgrade"] and all(a.startswith("-") for a in rest[1:])):
            ask_heavy("brew cask install / upgrade everything")
    elif p in ("pip", "pip3") and "install" in rest and any(ML_PKGS.match(a) for a in rest):
        ask_heavy("pip install of a large machine-learning package")
    elif p == "uv" and rest[:2] == ["pip", "install"] and any(ML_PKGS.match(a) for a in rest[2:]):
        ask_heavy("pip install of a large machine-learning package")
    elif p == "python" and rest[:3] == ["-m", "pip", "install"] and any(ML_PKGS.match(a) for a in rest[3:]):
        ask_heavy("pip install of a large machine-learning package")
    elif p in ("ollama", "docker", "podman") and "pull" in rest:
        ask_heavy("Pulling a model or image")
    elif p in ("huggingface-cli", "hf") and "download" in rest:
        ask_heavy("Downloading a model")
    elif (p == "xcodebuild" and "-downloadPlatform" in rest) or (p == "softwareupdate" and ("-i" in rest or "--install" in rest)):
        ask_heavy("Downloading system components")


def check_cmd(cmd, start_cwd, depth=0):
    cur_cwd = start_cwd
    cmd = strip_heredocs(cmd.replace("\\\n", " "))
    for seg in split_segments(cmd):
        ws = unwrap(words_of(seg))
        if not ws:
            continue
        if prog_name(ws[0]) == "cd":
            if len(ws) > 1 and ws[1] != "-":
                cur_cwd = resolve(cur_cwd, ws[1])
            continue
        check_tokens(ws, cur_cwd, depth)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    cmd = (data.get("tool_input") or {}).get("command") or ""
    cwd = data.get("cwd") or os.getcwd()
    check_cmd(cmd, cwd)


if __name__ == "__main__":
    main()
