# Swift Tools

Skills and a sub-agent for [Claude Code](https://code.claude.com/docs) that refactor Swift and SwiftUI code. The code gets easier to read, and the app keeps doing exactly the same.

## What's inside

| Command | What it does | How it checks itself |
|---|---|---|
| `/swift-refactor <area>` | Does all three jobs below on a file, folder or feature. A sub-agent works in the background and sends one report | all checks below, then all tests and the Release build |
| `/refactor-area <area>` | Structure: groups code by subject, splits big files into a folder | a script lists every code line that was lost or added |
| `/refactor-code <area>` | Code: better names, shorter functions, no dead or repeated code | build and tests, before and after |
| `/refactor-comments <area>` | Comments: deletes useless ones, rewrites unclear ones, keeps the "why" | a script proves that only comments changed |

`<area>` is a file, a folder or just a name, for example `/refactor-code AppRouter`. Add `split` to `/refactor-area` (`/refactor-area AppRouter split`) to split a file without being asked first.

```
Skills/
  refactor-area/
  refactor-code/          also holds the shared rules (references/) and check scripts (scripts/)
  refactor-comments/
  swift-refactor/         the /swift-refactor command, starts the sub-agent
Sub-Agents/
  swift-refactor.md       the sub-agent: combines the three skills
```

## Install

You need a Mac with Xcode, an iPhone simulator, Python 3 and Claude Code. Run this in the folder of this repository:

```bash
mkdir -p ~/.claude/skills ~/.claude/agents
for skill in Skills/*/; do ln -s "$PWD/${skill%/}" ~/.claude/skills/; done
ln -s "$PWD/Sub-Agents/swift-refactor.md" ~/.claude/agents/
```

Then start a new Claude Code session.

- These are links, so a change in this folder works at once. If you move this folder, make the links again.
- Install all four skills. They share the rules and scripts in `refactor-code`, and look for them in `~/.claude/skills/refactor-code`.

## How the sub-agent works

1. **Look:** reads every file, saves a copy to go back to, runs all tests.
2. **Plan:** one line per file. Everything that is only taste is removed from the plan.
3. **Work:** structure, then code, then comments. One job at a time, because a mixed change can't be checked. Comments come last, because moving code makes them wrong.
4. **Final check:** all tests and the Release build.
5. **Report:** a short summary, then Comments, Code and Structure, then what you should decide or try by hand.

It splits files over about 400 lines if at most half of the stored properties lose `private`.

## Rules for all of them

- **A clean file stays untouched.** Running a command twice should change nothing the second time.
- **Bugs are reported, not fixed quietly.** A fix needs its own test.
- **They ask before risky changes,** such as renaming saved data. The sub-agent can't ask, so it leaves them and writes a question in the report.
- **They never commit** unless you ask. The sub-agent never does.

## Good to know

- Passing tests don't prove everything. Try animations, gestures and navigation by hand after a split.
- The sub-agent works in the background. Don't edit the same files while it runs.
- `/refactor-code` and `/refactor-comments` also work for other languages, with that project's own build and test commands.

## The scripts

They also work alone. Run them in the folder of an Xcode project or Swift package:

```bash
S=~/.claude/skills/refactor-code/scripts
python3 $S/refactor_check.py scan <files or folders>    # long files and functions, cut comments, TODOs
python3 $S/swift_check.py build                         # or: release, test, test --only Target/Suite
```

The rules come from Apple, Google, SwiftLint, Martin Fowler and others: see [sources.md](Skills/refactor-code/references/sources.md).
