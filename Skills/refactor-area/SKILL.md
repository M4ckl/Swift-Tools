---
name: refactor-area
description: Reorganize a big file or a messy folder - group code into sections or extensions, split a file into several files in a folder of its own, move types to where they belong, name files and folders clearly - without changing what the code does. Use for /refactor-area, or when the user says a file is too big, asks to split a class or file, make extensions per feature, or tidy a folder's structure. For cleaner code inside functions use refactor-code; for comments use refactor-comments.
argument-hint: "[file or folder] [split]"
---

# Refactor an area

Goal: a developer finds things quickly, and each file has one clear subject. Code is **moved, not rewritten**, so it can be checked line by line.

**Area:** $ARGUMENTS
If it's empty, use the file being discussed. If there isn't one, ask which file or folder.

## Steps

1. **Rules.** Read `~/.claude/skills/refactor-code/references/structure.md`, and for Swift also `swift.md` there. Read the project's `CLAUDE.md` if there is one, and look at how the project already names and groups files. Follow that style.
2. **Look.** `git status`, then `python3 ~/.claude/skills/refactor-code/scripts/refactor_check.py scan <area>`. Read the files completely.
3. **Find the subjects.** For each member, ask: *which feature is this about, and which stored data does it use?* Members that use the same data belong together. Write the groups down.
4. **Choose the smallest step that helps** (details in `structure.md`):
   1. Leave it, if it's already easy to find things.
   2. Sections or extensions in the **same file**. Private things stay private.
   3. A **folder with several files** (`Type/Type.swift`, `Type/Type+Topic.swift`), for a big type with clear topics. See "Split into a folder" below.
   4. A **new type**, when a group has its own data and its own job. This is the only step that makes a class simpler and not just shorter. It's also the riskiest.
5. **Show a short plan:** what goes where, which members lose `private`, what stays. For step 2 on one file, go straight on. For new files, a new type or a whole folder, wait for the user's OK, unless they already asked for exactly that ("split it into files", or `split` after the file name).
6. **Snapshot, tests, move.** Run `refactor_check.py snapshot <area>` and the tests before you start. Move one group at a time with `git mv` for whole files. Don't rename or improve lines while moving them.
7. **Check.** `refactor_check.py moves <snapshot folder> <area>` lists every code line that was lost or added. Only imports, extension headers, braces and planned access changes may appear. `LESS PRIVATE` must match your plan. Then check that the app builds and works. Swift: `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py build`, `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py release` (finds symbols that exist only in `#if DEBUG`) and `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py test`. Other projects: their own build and test commands. Never report "done" with a broken build. If the project lists its files by hand (an older Xcode project), add the new ones to the right target.

## Split into a folder

The full rules and an example are in `structure.md`, under "One type in a folder". In short:

1. Write a table first: subject → its members → the stored data it uses. The data decides the split, not the line count.
2. A subject with data nobody else uses becomes **its own type** (in SwiftUI a `View` with few inputs). Its data stays `private`.
3. A subject that shares data with the rest becomes `Type+Topic.swift`. Only what another file really uses loses `private`.
4. Small subjects (under about 25 lines) stay in the main file, unless they are special, like debug code.
5. `mkdir Type`, then `git mv Type.swift Type/Type.swift`, so its history stays. Move each private helper to its only user. Give every file only the imports it needs.
6. Look at the result: the main file should tell the whole story, and each file name should say what's inside. If more than about half of the stored properties had to be opened, go back to sections in one file and say why.

## Already clean? Stop

A file that is already good stays untouched. Before editing, list what you would change and why. Drop everything that is only taste or "a bit nicer". If nothing is left, **change nothing**: say "This file is already clean" with one sentence why, and finish. In a folder, decide this for each file and list the skipped ones. Running this skill twice should change nothing the second time.

## Watch out

- **`private` in Swift works across extensions in the same file, but not in another file.** If a split would open up many private members, it's the wrong split: use the same file or a new type.
- Stored properties can't move into an extension.
- Moving a saved type into another type or module can change its stored name. Leave database models alone unless asked.
- Don't create `Helpers`, `Utils` or `Misc`. If a group has no better name, it isn't a group.
- Too many tiny files are also hard to read.

## Report

In the user's language and level of English, always these three parts in this order. Keep it short: details only where they help.

**1. One table first.** Nothing before it, except one sentence if something failed.

| | |
|---|---|
| Files | 1 → 6, in the folder `RootTabView/` |
| Code lines lost | 0 |
| Less private | 4 properties, 6 functions |
| Already clean | nothing skipped |
| Tests | 445 pass before and after |
| Build | Debug and Release work |

**2. Most important changes.** A list or second table: file or section → what is in it. Then what became less private and why.

**3. Not sure about / problems I found.** Bugs and risks you didn't change, what you couldn't check, and what you would do next (for example a new type) but didn't. If there's nothing, write "Nothing".

Don't commit unless the user asks.
