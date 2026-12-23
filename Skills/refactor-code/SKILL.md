---
name: refactor-code
description: Make the code in a file, several files or a folder cleaner and easier to understand without changing what it does - better names, shorter functions, less nesting, no dead code or harmful duplication, members in a logical order. Use for /refactor-code, or when the user asks to clean up, tidy, simplify or refactor code, or says a file is messy or hard to read. For comments only use refactor-comments; for splitting big files use refactor-area.
argument-hint: "[file, files or folder]"
---

# Refactor code

Goal: the next developer understands the file faster, and the app does exactly what it did before. Refactoring means changing the structure **without changing the behaviour**. If behaviour changes, it's a different job.

**Area:** $ARGUMENTS
If it's empty, use the file being discussed. If there isn't one, use the source files changed in git, and say which ones. A name without a path is fine: find it. If several files match, ask.

## Steps

1. **Rules.** Read `references/code.md`. For Swift also read `references/swift.md`. Read the project's `CLAUDE.md` and linter config if they exist; they win over these rules.
2. **Look.** Run `git status`, so you know which changes are the user's own. Save the files: `python3 ~/.claude/skills/refactor-code/scripts/refactor_check.py snapshot <area>`. For hints, run the same script with `scan <area>`. Long is only a hint: a long, simple list of cases can be fine.
3. **Understand.** Read the files completely, and find who uses the types and functions you may touch. Know why the code is like this before calling it wrong.
4. **Safety net.** Run the tests that cover this code and note the result *before* editing, so an old failure isn't blamed on you. If risky code has no tests, add a small test for what it does today, or leave that part alone and say so.
5. **Choose.** List the problems and pick those worth fixing: the ones that make a reader stop, misunderstand or break something. Taste is not a problem. If nothing is left, stop here (see "Already clean?").
6. **Change in small steps,** one kind at a time (rename, then extract, then reorder), so a broken step is easy to find.
7. **Check that the app builds and works.** Swift: `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py build`, then `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py test` (`--only Target/Suite` while you work, the whole suite at the end). Other projects: their own build and test commands. Never report "done" with a broken build: fix it, or put the files back from the snapshot and say so. Read your own diff as a reviewer: would you accept every line?

## Already clean? Stop

A file that is already good stays untouched. Before editing, list what you would change and why. Drop everything that is only taste or "a bit nicer". If nothing is left, **change nothing**: say "This file is already clean" with one sentence why, and finish. In a folder, decide this for each file and list the skipped ones. Running this skill twice should change nothing the second time.

## Ask first

Do small, safe changes without asking. Ask before you:

- rename something used in many files, or public API
- change something **saved or shared**: database models, JSON or `Codable` keys, `UserDefaults` keys, CloudKit fields, enum raw values, file names, localization keys. A rename here can lose users' data.
- add a new type, protocol or dependency, or move code to another file (`/refactor-area`)

## Don't

- Don't fix bugs quietly. List them, because the user should decide and a fix needs its own test.
- Don't update APIs, change the UI or improve speed "while you're here".
- Don't change tests to make them pass. If a test fails, the behaviour changed.
- Don't touch files outside the area, except to follow a rename.

## Report

In the user's language and level of English, always these three parts in this order. Keep it short: details only where they help.

**1. One table first.** Nothing before it, except one sentence if something failed.

| | |
|---|---|
| Changed | 4: one name, two functions extracted, one constant named |
| Files changed | `RootTabView+Links.swift`, `RootTabView.swift` |
| Already clean | the other 4 files |
| Tests | 445 pass before and after |
| Build | Debug and Release work |

**2. Most important changes.** What was hard to read and what it's like now, with a short before and after for the biggest one.

**3. Not sure about / problems I found.** Bugs and risks you didn't change, what you couldn't check, and what you left alone on purpose and why. If there's nothing, write "Nothing".

Don't commit unless the user asks. If they do, keep refactoring in its own commit, apart from features and fixes.
