---
name: refactor-comments
description: Clean up the comments in a file, several files or a folder without touching the code - delete useless ones, rewrite unclear ones in short simple English, keep the ones that explain why. Use for /refactor-comments, or when the user says comments are too long, unclear, useless or outdated, or asks to rename, rewrite or simplify comments. For the code itself use refactor-code; for splitting files use refactor-area.
argument-hint: "[file, files or folder]"
---

# Refactor comments

Goal: a developer opens the file and every comment left tells them something the code can't. The code itself stays exactly the same, and a script proves it.

**Area:** $ARGUMENTS
If it's empty, use the file being discussed. If there isn't one, use the source files changed in git, and say which ones. A name without a path (`AppRouter`) is fine: find it. If several files match, ask.

## Steps

1. Read `~/.claude/skills/refactor-code/references/comments.md`. It has the rules and examples.
2. Read the project's `CLAUDE.md` if there is one. Its rules win over these.
3. Save the files as they are now, uncommitted work included:
   `python3 ~/.claude/skills/refactor-code/scripts/refactor_check.py snapshot <area>` prints a folder. Remember it.
4. Read each file **completely** before editing it. A comment often makes sense only with code further down, or in another file: search for who uses the thing before deciding what its comment should say.
5. Decide for every comment: **delete, rewrite, keep** or, rarely, **add**. Check that it is still true. An untrue comment is worse than none, because people believe it. A comment that is already true, clear and short is a **keep**: don't reword it just to say it your way. Every needless edit is one more line the user has to review.
6. Edit. Change only comments. Join a comment that is cut into several lines into one line (rule 8 in `comments.md`), also in files where nothing else changes; `scan` lists them as `cut`. If a better name would make a comment unnecessary, don't rename; list it in the report for `/refactor-code`.
7. Check: `python3 ~/.claude/skills/refactor-code/scripts/refactor_check.py comments <snapshot folder>`. It must say `OK`. If not, undo what changed in the code. (In Python, docstrings count as code: check those by eye.)

8. If you changed anything, check that the app still builds. Swift: `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py build` (app and tests). Other projects: their own build or analyze command. If it fails, find out whether your change caused it (`git stash` is not allowed, because it moves the user's work; compare with the snapshot). Say so if it was already broken.

For a big folder (more than about 15 files), work folder by folder, so that every file still gets a real read.

## Already clean? Stop

A file that is already good stays untouched. Before editing, list what you would change and why. Drop everything that is only taste or "a bit nicer". If nothing is left, **change nothing**: say "This file is already clean" with one sentence why, and finish. In a folder, decide this for each file and list the skipped ones. Running this skill twice should change nothing the second time.

## Never lose knowledge

Before deleting a comment, ask: *what could go wrong if the next developer doesn't know this?* Comments about a bug, a workaround, an order of steps, a limit of the system or a strange number stay. Make them shorter, but keep the reason. If you can't tell whether a comment still matters, keep it and list it.

## Report

In the user's language and level of English, always these three parts in this order. Keep it short: details only where they help.

**1. One table first.** Nothing before it, except one sentence if something failed.

| | |
|---|---|
| Deleted | 6 |
| Rewritten | 6 |
| Joined into one line | 4 |
| Kept | 26 |
| Added | 0 |
| Files changed | `RootTabView.swift`, `RootTabs.swift` |
| Already clean | the other 4 files |
| Check | only comments changed; the app builds |

Count comments, not lines. A comment that was rewritten *and* joined counts as rewritten.

**2. Most important changes.** The 3-5 that matter most, as before and after. Comments that were **wrong** come first, and say whether they point to a bug.

**3. Not sure about / problems I found.** Comments you kept because you couldn't check them, possible bugs, and names that would be better than a comment. If there's nothing, write "Nothing".

Don't commit unless the user asks.
