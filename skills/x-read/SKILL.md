---
name: x-read
description: Read X (Twitter) links without logging in or opening a browser: a post, the whole author thread, quotes, replies, X Articles and attached images. Use when the user sends an x.com / twitter.com status link or asks "what does this post say".
---

# Read X links

Use `x_thread.py` in this folder first. No browser, no login.

## Usage

Pass the whole link as is (query strings like `?s=46` are fine) and run it with `python3 -I`:

```bash
python3 -I ~/.claude/skills/x-read/x_thread.py "<link>"              # whole thread (default)
python3 -I ~/.claude/skills/x-read/x_thread.py "<link>" --mode post  # single post, quick; long text may be cut
python3 -I ~/.claude/skills/x-read/x_thread.py "<link>" --media      # also download the images
python3 -I ~/.claude/skills/x-read/x_thread.py "<link>" --json       # structured output
```

- The text output starts with the number of posts and the author. For an Article's full text (rebuilt as Markdown headings and paragraphs), quotes and thread context, use the default thread mode. `--mode post --json` outputs only `posts`.
- `--media` saves the images to `$TMPDIR/x-thread-media/<post id>/` and lists the paths; open them with Read.
- Replies from others are listed too (the part visible without logging in, not all of them).
- Links inside the post (GitHub, web pages) are read separately if needed.

## When it can't read a post

The script uses X endpoints that aren't officially public and can stop working without notice; deleted, protected and age-restricted posts can't be read at all. As a fallback, swap `x.com` for `api.fxtwitter.com` (drop everything after `?`) and fetch the JSON: the text is in `tweet.text`, an Article in `tweet.article.content.blocks[].text`, a quote in `tweet.quote`. That endpoint reads one post at a time.

## Rules

- Read only the posts the user gives you. No bulk timeline scraping, no polling.
- Answer with a sentence or two on what the post says, then the user's actual question.

## Source and license

`x_thread.py` is from [nyanshiba/muse-tan](https://github.com/nyanshiba/muse-tan) (MIT, commit d933b69), `workspace/custom-connectors/custom.x_thread/bin/x_thread.py`, itself a port of nyanshiba's OpenCode plugin `x-thread`. Only the image save location was changed. The original license is in `LICENSE` in this folder.
