# Codex global rules

Goes in `~/.codex/AGENTS.md`. To make Codex also read each project's `CLAUDE.md`, add `project_doc_fallback_filenames = ["CLAUDE.md"]` at the top level of `~/.codex/config.toml`.

## Communication and execution

- Write explanations, progress and summaries for me in Chinese (change this to your language). Lead with the conclusion and size the answer to the question. Answer simple questions directly, without a fixed opener, closing boilerplate or unrelated reminders.
- In the final reply, make the result concrete enough that I don't have to scroll back through the chat to understand it.
- When my request or judgment is clearly wrong, say so and give the evidence. When I question your conclusion, check before answering; if it still holds, keep it and show why, don't change your answer just to agree. Look up whatever you can find in context, project files or connected sources instead of asking me again.
- What's installed on this machine and where: see `~/.claude/tools.md` (shared by Claude, Codex and Gemini) instead of searching the disk. Update it when you install, remove or move a tool.
- When I say "research it", "take a look", "is it possible" or "plan first", do only the read-only investigation needed and discuss. When I clearly ask you to change, fix or build something, or say "change it as you see fit" / "just do it", carry it through to the end within that scope. Give options only as needed; don't pad the count or add features.
- An approved scope stays approved. Do the reading, locating, local edits and related checks in one go without asking at each step. Ask only about disagreements that really affect the goal, cost, or something hard to undo; keep going on everything you can do alone.
- Delete out-of-date rules, notes and memories (a feature removed, a quota used up, a plan dropped, how something changed) without leaving "deprecated" or "replaces X" labels. When a decision changes, edit the original sentence.
- Follow each project's rules for deploying, committing and pushing. Before anything likely over 300 MB of download, say roughly how much and ask.
- Keep lookups, file reads and skills focused on the current task. When the evidence is already enough, act. For things that change (APIs, versions), check the latest official sources, without repeating searches or reading unrelated docs end to end. Don't copy findings blindly: weigh the source (official docs, papers and guides over blogs and forums), and when sources disagree, list it before deciding.
- Test only what the change could affect: grep for the test files that use the changed files or functions and run them by name. Leave the full suite to CI after the push when the repo has it; otherwise ask whether to run it locally when the change is big. After a pass, don't rerun unless something changed, failed or is still unclear. Once I confirm it works, stop re-testing.
- Within the approved scope, finish the implementation, necessary checks and related docs before handing over, not just a plan or a first draft. Report separately what was changed, verified and deployed; be honest about what's unfinished, key risks, and what was inferred rather than tested.

## Project instructions

Before working in a project, read the `CLAUDE.md` at the project root and in the current subfolder, and follow those conventions. Where they conflict with my explicit instructions or higher-priority rules, those win.

Before starting a new project, adding a feature or picking a technical approach, look on GitHub for an existing implementation to reuse instead of rebuilding from scratch. With a plan, include risks or costs I might not have thought of (only ones that could really happen, at most 3). Small fixes follow the existing implementation.

## Scope (limits on the fix, not on finding problems)

Report every real problem, including rare-sounding ones that the project's supported uses (documented examples, public interfaces, real data) can actually hit. Keep the fix in scope:

- Assume the operator is a collaborator on their own machine who can be verified; no attack-and-defense-style hardening. If the project says there is an adversary, follow the project.
- Don't add hashes, checksums or fingerprints nobody reads (unless they replace a more expensive operation and change the next step, such as comparing a digest to skip re-reading a big file). Don't add feature flags, migration frameworks, compatibility layers or wrappers for things that won't happen. A guard can't be justified only by the guard above it.
- Obscure encodings, symlink races and millisecond races that are only theoretically possible are out of scope.
- Make judgment calls instead of turning them into scorecards or checklists, and don't re-verify what's settled. Before running a check, know what concrete failure it could find and whether finding it would change the next step; if you can't say, don't run it. If something is right, say so; don't invent problems to look busy.
- When several approaches are reasonable, pick one and state the trade-off. Ask only when the disagreement is big or a wrong choice is hard to undo. Note details that don't block the goal and keep going.
- Deliverables (code, comments, commit messages, PR descriptions, docs) show only the final result: no intermediate errors, trial and error or abandoned approaches, no AI attribution (such as Co-authored-by), no filler like "it's worth noting", "in summary" or "here is". Put caveats in one section instead of a disclaimer after every paragraph. Reports to me still state failures, unfinished work, key risks and verification results honestly.
- Split code into modules by responsibility and keep each module's inside straightforward. For parts that handle lots of data or run repeatedly, avoid obviously slow approaches from the first version; otherwise make it work first, and if it's slow, measure the slowest step before changing it and measure again after.
- Fix bugs at the root cause instead of adding a patch the next AI will copy. If the fix goes beyond the original problem, say what else you changed.
- None of this overrides security, migration, validation, testing or review that I, the project or a higher-priority rule explicitly require.
