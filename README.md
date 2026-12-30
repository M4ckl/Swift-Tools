# Swift Tools

Skills and five sub-agents for [Claude Code](https://code.claude.com/docs) that work on Swift and SwiftUI apps:

- **Refactoring:** the code gets easier to read, and the app keeps doing exactly the same.
- **Testing:** finds what no test notices, writes the missing tests and proves that they catch real mistakes.
- **Security:** finds what someone else could do to the user of the app, with files, links, iCloud sharing or stored data.
- **Saved data:** finds how a user could lose data through an update, a delete, a backup or a second iPhone.
- **Diagrams:** shows how an app works, and what changed in it. Also for Flutter, Kotlin and React Native apps.

## What's inside

### Refactoring

| Command | What it does | How it checks itself |
|---|---|---|
| `/swift-refactor <area>` | Does all three jobs below on a file, folder or feature. A sub-agent works in the background and sends one report | all checks below, then all tests and the Release build |
| `/refactor-area <area>` | Structure: groups code by subject, splits big files into a folder | a script lists every code line that was lost or added |
| `/refactor-code <area>` | Code: better names, shorter functions, no dead or repeated code | build and tests, before and after |
| `/refactor-comments <area>` | Comments: deletes useless ones, rewrites unclear ones, keeps the "why" | a script proves that only comments changed |

### Testing

| Command | What it does | How it checks itself |
|---|---|---|
| `/swift-test <area>` | Finds the gaps, chooses the right kind of test, writes at most about 20 tests. A sub-agent works in the background and sends one report | puts mistakes into a copy of the app: the new tests must notice them. Then 20 repeats and all tests |
| `/swift-unit-test <area>` | Unit tests with Swift Testing: rules, view models, services | mistakes for the important tests, then all tests |
| `/swift-integration-test <area>` | Real parts together: SwiftData, migrations, files, network, StoreKit | the same |
| `/swift-ui-test <path>` | Taps through the app like a user (XCUITest). Can add the UI test target | each new test 3 times on a separate simulator |
| `/swift-perf-test <area>` | Measures speed and memory, before and after a change | shows how much the runs vary |

### Security

| Command | What it does | How it checks itself |
|---|---|---|
| `/swift-security-review [area]` | Follows data from other people through the app, up to where it is saved, shown or sent. A sub-agent works in the background and sends one report. It changes nothing | tries to disprove every problem before it reports it |

Without an area it checks the whole app.

### Saved data

| Command | What it does | How it checks itself |
|---|---|---|
| `/swift-data-guardian [area]` | Finds how a user could lose saved data: updates of the database, saving, deleting, files, backup and restore. A sub-agent works in the background and sends one report. It changes nothing | opens a database of the released version and compares every field after a restore, in a copy of the project |

Without an area it checks the whole app.

### Diagrams

| Command | What it does | How it checks itself |
|---|---|---|
| `/app-diagrams [area or question]` | Draws the app: the parts, the screens, the saved data, the logic, and how the important things work. Run it again after a change: it brings the diagrams up to date and marks what is new, changed and removed. A sub-agent works in the background and sends one report | a script finds the line of code behind every box and arrow, compares the fields of the database, and lists what no diagram shows |

It works for Swift, Flutter, Kotlin and React Native apps and writes only in `docs/app-diagrams`. Open `index.html` there. Each diagram is also a `.md` file that GitHub shows as a picture. It needs Google Chrome, but no internet.

Add `ui` to `/swift-test` to allow a new UI test target, and `speed` for measurements: `/swift-test Checkout ui`.

`<area>` is a file, a folder or just a name, for example `/refactor-code AppRouter`. Add `split` to `/refactor-area` (`/refactor-area AppRouter split`) to split a file without being asked first.

```
Skills/
  refactor-area/
  refactor-code/          also holds the shared rules (references/) and check scripts (scripts/)
  refactor-comments/
  swift-refactor/         the /swift-refactor command, starts the sub-agent
  swift-test/             the /swift-test command, and the script that puts mistakes into a copy
  swift-unit-test/        also holds the shared test rules (references/)
  swift-integration-test/
  swift-ui-test/          also holds the script that adds a UI test target
  swift-perf-test/
  swift-security-review/  the /swift-security-review command, the list of checks and the script that finds the places to look at
  swift-data-guardian/    the /swift-data-guardian command, and what we tested about SwiftData
  app-diagrams/           the /app-diagrams command, the script that checks and draws, and Mermaid 13.0.0 (MIT license)
Sub-Agents/
  swift-refactor.md       combines the three refactoring skills
  swift-test.md           combines the four testing skills
  swift-security-reviewer.md
  swift-data-guardian.md
  app-diagrams.md
```

## Install

You need a Mac with Xcode, an iPhone simulator, Python 3 and Claude Code. Run this in the folder of this repository:

```bash
mkdir -p ~/.claude/skills ~/.claude/agents
for skill in Skills/*/; do ln -s "$PWD/${skill%/}" ~/.claude/skills/; done
for agent in Sub-Agents/*.md; do ln -s "$PWD/$agent" ~/.claude/agents/; done
```

Then start a new Claude Code session.

- These are links, so a change in this folder works at once. If you move this folder, make the links again.
- Install all the skills. They share rules and scripts, and look for them in `~/.claude/skills`.
- Installed an older version? Run the commands again. "File exists" only means that the link is already there.

## How `/swift-refactor` works

1. **Look:** reads every file, saves a copy to go back to, runs all tests.
2. **Plan:** one line per file. Everything that is only taste is removed from the plan.
3. **Work:** structure, then code, then comments. One job at a time, because a mixed change can't be checked. Comments come last, because moving code makes them wrong.
4. **Final check:** all tests and the Release build.
5. **Report:** a short summary, then Comments, Code and Structure, then what you should decide or try by hand.

It splits files over about 400 lines if at most half of the stored properties lose `private`.

## How `/swift-test` works

1. **Look:** reads the code with logic and the names of the tests, and runs all tests.
2. **Find the gaps:** puts about 25 small mistakes into copies of the app, one at a time: `<` for `<=`, a forgotten save, an ignored error. If all tests still pass, that's a gap.
3. **Write:** the worst gaps first, with the smallest kind of test that notices the mistake.
4. **Prove:** the same mistakes again. A new test that notices nothing is made stronger or deleted.
5. **Report:** bugs found, new tests with the mistake each one caught, and what is still not tested.

It doesn't change the app's code and doesn't fix bugs. A test for a bug it found is marked as a known issue, so the run stays green until the bug is fixed.

It needs time: about 20 minutes for one feature, longer with UI tests. The Mac is busy meanwhile.

## How `/swift-security-review` works

1. **Facts:** a script lists every place where data comes in, where it can do damage or get out, and the settings. It never prints a secret.
2. **Follow the data:** from the file, link or shared iCloud record to the place where it is used. For every value: what if it's the worst possible one?
3. **Disprove:** who exactly could do this, through which lines, and is it already stopped on the way? What doesn't survive isn't reported.
4. **Report:** the problems by severity, each with how it happens and the smallest fix, then what was checked and is fine.

It only reads the code, so it can miss things, and it doesn't replace a test of the running app. For apps with money, health or login, also ask a specialist.

## How `/swift-data-guardian` works

1. **Compare:** what changed since the released version in everything that saves, copies or deletes. A guard that was removed is the most frequent mistake.
2. **Ask:** what is left if the app is killed, the disk is full, a read fails or a second iPhone writes too?
3. **Prove:** in a copy of the project, it opens a database written by the released version, and sends every field through backup, restore and merge.
4. **Report:** the problems by severity, each with how it happens, the smallest fix and how sure it is.

It never changes the project. It can't check real iCloud or two real iPhones, so try those by hand. In a test with 10 hidden mistakes in one app it found all 10, and Claude without instructions found 9: one run each, so a small difference.

## Rules for all of them

- **A clean file stays untouched.** Running a command twice should change nothing the second time.
- **Bugs are reported, not fixed quietly.** A fix needs its own test.
- **They ask before risky changes,** such as renaming saved data. The sub-agents can't ask, so they leave them and write a question in the report.
- **They never commit** unless you ask. The sub-agents never do.

## Good to know

- Passing tests don't prove everything. Try animations, gestures and navigation by hand after a split.
- The sub-agents work in the background. Don't edit the same files while they run.
- `/refactor-code` and `/refactor-comments` also work for other languages, with that project's own build and test commands.

## The scripts

They also work alone. Run them in the folder of an Xcode project or Swift package:

```bash
S=~/.claude/skills/refactor-code/scripts
python3 $S/refactor_check.py scan <files or folders>    # long files and functions, cut comments, TODOs
python3 $S/swift_check.py build                         # or: release, test, test --only Target/Suite
```

The script that lists the places that matter for security:

```bash
python3 ~/.claude/skills/swift-security-review/scripts/security_scan.py <project>
```

The script that checks tests with mistakes, for iPhone and Mac apps (run it without anything to see the format of the list):

```bash
python3 ~/.claude/skills/swift-test/scripts/mistake_check.py mistakes.json
python3 ~/.claude/skills/swift-test/scripts/mistake_check.py --clean    # deletes the copies and their simulators
```

The rules come from Apple, Google, SwiftLint, Martin Fowler and others: see [sources.md](Skills/refactor-code/references/sources.md).

Part of the Swift Testing rules is based on [Swift Testing Pro](https://github.com/twostraws/Swift-Testing-Agent-Skill) by Paul Hudson ([MIT license](Skills/swift-unit-test/references/swift-testing-LICENSE.txt)).
