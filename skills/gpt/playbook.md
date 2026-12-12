# Working with GPT and Gemini

For Claude: read this before handing work to GPT (Codex) or Gemini (agy). The two SKILL.md files cover the commands; this covers how to split the work, write the brief, follow progress, and the pitfalls. The standing strategy: hand as much as is sensible to these two to save Claude's quota.

## 1. Who does what

| | Doing the work | Reviewing, advising |
|---|---|---|
| GPT | `gpt-6.3-astra` + low (`ask.sh`'s default; high only when the user specifically asks). Code changes in write mode (`ask.sh -W`, edits in its own worktree); bulk checks and plans read-only | Same model + medium: `review.sh` defaults to medium; for reviews through `ask.sh`, `-b` switches to medium automatically, otherwise pass `-e medium` |
| Gemini | `gemini-4-neon-high`: copy, ideas (`-c` creative mode), second opinions, clicking through pages with `-b` | `gemini-4-carbon-medium` (the default with images or video): looking at images and reviewing video; if it can't tell, retry with `-m gemini-4-carbon-high`; if still stuck even with `-k`, re-send the video to neon-high. Text-only reviews: `-m gemini-4-carbon-high`. Page checks: `-b` |

- Claude itself: splits the work, writes briefs, reads the changes and reports, merges into the project, reports to the user. Clicking through pages is also handed to them (`-b`); Claude doesn't click through everything itself.
- Neither of them **can see this conversation**. GPT is read-only by default, and write mode only touches its worktree, never the main project. Gemini is read-only. With `-b` both can open the local preview themselves (section 7).
- Don't hand off one or two small edits: doing them yourself is faster than writing a brief and waiting ten minutes.

**Pick by quota.** Try not to run out of Claude's 5-hour window before GPT's and Gemini's (a preference, not a hard limit). When both of them are nearly out, Claude does the work.
- If their work isn't good enough, Claude fills the gap.
- Saving Claude's quota: much of it goes to re-reading the whole conversation at every step, and anything read in stays there. Have GPT or Gemini read long logs, transcripts, big files and long reports and return a summary; Claude reads only the summary.

## 2. When starting

- Tell the user in one line: who is doing what, with which model, and roughly how long.
- Run independent GPT and Gemini jobs in parallel. **Don't run two Gemini jobs at once**: the stall detection watches "the newest agy log", and two jobs confuse it.
- Every background job gets a Monitor (section 6).

## 3. The brief (for GPT doing work)

GPT works like a scalpel: what isn't written isn't done, anything vague gets the narrowest reading, it stops when done, and it can't see the conversation. One brief, one job; several jobs means several briefs, run in parallel when independent. Write the prompt into a file in the scratchpad and pass it with `-f`, in five parts:

1. **Goal**: one line on what to achieve.
2. **Background**: what the project is and who uses it (for example "most visitors arrive on a phone"); name the relevant files and the functions and variables it can reuse (ask it to read a whole file only when rewriting all of it); hard constraints (security policy, no external resources, light and dark themes, code style). GPT's global rules (`~/.codex/AGENTS.md`) tell it to read the project's `CLAUDE.md`, so don't copy project conventions in.
3. **The changes**: numbered, each with the behavior and edge cases. Quote the user's words and copy verbatim, marked "copy exactly".
4. **Limits**: which details it decides itself; **everything the user has settled that must not change, item by item** (exact copy, links, size values; pick the ones most likely to get broken); what not to do. For browser-rendered output, write "don't run a browser or Playwright; Claude will run it" (`ask.sh -W` already adds a no-GUI note).
5. **How it counts as done**: checkable statements ("no horizontal scroll at 390px wide", "the script passes a syntax check"). Have it run every check it can in the worktree and put the results in `checks` in the JSON report.

Use `ask.sh`'s default effort, low.

**After a write-mode answer:**

1. Read the JSON: `changes` (what changed), `checks` (its own checks), `open_issues` (not done or unsure), `look_at` (what needs a human look). The format is `report-format.json`.
2. `wt.sh diff <worktree>` and check the changes against the brief item by item. Read only the diff, not whole files.
3. Revisions: `ask.sh -W -r <session_id> -C <worktree> "what to change this time"`. It remembers earlier rounds, so don't repeat the background. Keep one job to 1–2 follow-up rounds; start a new session for big changes. Once the worktree has been applied, don't continue with `-r`: `-C` could then only be the main project and GPT would edit it directly, skipping the worktree. Start a new session instead (no `-r`).
4. When it's good, `wt.sh apply <worktree>` (not committed), run it for real, then send a `-b` click-through. To throw it away, `wt.sh drop <worktree>`.
5. The worktree is copied from the main project's **latest commit**: commit your own edits before starting the next round, or GPT gets the old version. Files ignored by `.gitignore` (build output, dependencies) aren't in the worktree; if it needs them, give it their absolute paths in the main project.

**Read-only mode** (no `-W`): bulk checks, plans, questions. Put the report format in the prompt or pass a JSON format with `-j`; follow up with `-r`.

## 4. Sending reviews

- **GPT on code**: `review.sh -c <commit> "extra instructions"`. In the instructions: project background, what changed, the constraints; then "only list problems, most serious first, each with location / problem / how to reproduce / suggested fix, no praise".
- **To see how a page really looks, have them click through it themselves (`-b`, section 7)** instead of feeding screenshots.
- **Gemini reviewing screenshots: keep it light.**
  - At most 2 screenshots per run;
  - paste the relevant bit of code into the prompt instead of `-d` on a folder;
  - don't attach long guideline documents; quote a few key lines yourself;
  - cap the answer ("at most N items, under M words").
- **Gemini reviewing video:**
  - Point at timestamps ("the shatter at 0:03, why does the camera feel off") and ask for reasons per timestamp, not a general "what's wrong".
  - carbon-medium by default, high if it can't tell.
  - Stuck once: add `-k` (the video becomes one grid image of up to 16 frames, with each frame's time written into the prompt).
  - Still stuck: re-send the video to `-m gemini-4-neon-high` (without `-k`; the script still shrinks it).
- Check every finding: fix real problems, explain false alarms. Tell the user how many you took, how many you didn't, and why.
- **One review round only**: after fixing, send one `-b` click-through and stop. If one of them gets stuck and returns nothing, skip it.

## 5. Gemini for ideas

- Give only the background, goal, hard constraints and output format. For content that goes into code, give a JSON format with `-j` so it can be dropped in. Don't include your own plan, or it will follow your line of thinking.
- For a revision, continue with `-r <session_id>` and say only what to change. Creative mode uses a new temporary folder each time, so pass needed attachments again with `-a`.
- Pass the best few ideas to the user in its own words first, then give your view.

## 6. Following progress: don't just wait

Between turns Claude is "asleep" and is woken only when a background job finishes. So for every background job, also start a Monitor:

```
Monitor  command: ~/.claude/skills/gpt/watch.sh <answer_file> <answer_file.log | gemini>
         description: GPT changing the nav page (be specific)
         timeout_ms: 1800000
```

- It's silent except in three cases: the answer arrived; the process ended without an answer; 3 minutes in a row of "no activity" (no log writes and no data received). While they think, the log can sit still for minutes but data keeps arriving; that isn't "no activity".
- Don't pass "still running" on to the user; speak up when there's a result or it looks stuck.
- On "no activity": check CPU (`ps -o %cpu -p $(pgrep -x agy)`, `pgrep -fl codex`) and the log tail to decide stuck or thinking. Only stop and rerun, or switch to something lighter, once you're sure it's stuck.
- When the user asks "is it still running?", check as above and give one clear answer: running, stuck, or done. Not "should be done soon".

## 7. Letting them click through pages (`-b`)

Both `ask.sh` scripts have `-b`: it attaches Google's official browser MCP server, Chrome DevTools MCP (pinned to `chrome-devtools-mcp@1.15.0`), for that run only, so GPT and Gemini can open the local preview, switch to a phone viewport, click, type and read the console. This saves Claude the quota of taking screenshots and clicking through.

- **Safety**: the browser is headless, with a throwaway blank profile (no access to your real Chrome logins), allowed to open only `localhost` and `127.0.0.1`; nothing on the internet; no usage statistics.
- **How**: start the preview first, then in the prompt give the URL, the viewport size, what to click, what should appear, what to report, and a word limit. One click-through takes GPT about 45 seconds to 2 minutes and Gemini about 2 minutes; the two can run at the same time.
- For UI work, attach `ui-checklist.md` from this folder to the prompt and have them check each item and report in the format at its end.
- Hand the page-by-page check before delivery entirely to them. Claude reads the reports, checks the claims against the code, and fixes. Claude looks at a spot itself only when neither of them can get a result there.
