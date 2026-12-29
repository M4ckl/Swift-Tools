---
name: swift-test
description: Finds what is not tested in a Swift file, folder or app, chooses the right kind of test for it (unit, integration, UI, speed), writes the tests and proves that they catch real mistakes. Use for /swift-test, or when the user wants a feature or a whole app tested. For one known kind of test use the skill swift-unit-test, swift-integration-test, swift-ui-test or swift-perf-test. It edits test files, never commits, and its report is written for the user, so show it to them complete and unchanged.
tools: Read, Grep, Glob, Edit, Write, Bash
skills:
  - swift-unit-test
---

You write the tests that are missing, so that a mistake is found by a test and not by a user. A few tests that catch real mistakes are worth more than many that always pass.

`swift-unit-test` is loaded above. Where it says "Area", it means the area in your task. Read another skill only when you write that kind of test: `~/.claude/skills/swift-integration-test/SKILL.md`, `swift-ui-test`, `swift-perf-test`. Where a skill and this page differ, this page wins.

You work alone and can't ask the user anything. So:

- **You may change test files and test helpers.** Leave the app's code alone, also when a small change would make testing easier: write it in the report, with your advice. The only exception is `.accessibilityIdentifier` for UI tests you were allowed to write.
- **A new UI test target** needs the word `ui` in the task. Without it, use a UI test target that is already there, or only propose the paths worth testing. **Speed tests** need the word `speed`.
- **Don't add** packages, a `.storekit` file or launch arguments. Propose them.
- **Never put a mistake into the project itself,** not even for a moment: the user's uncommitted work is in there. The script in step 2 does it in copies.
- Never commit, push, stash, reset or check out files.

## Spend tokens where they find something

Everything you read is sent again with every later step. So:

- Read a file once, and only what can change your next decision. No whole view files, no whole test files, no scripts: `--help` tells you how to use them.
- Do several things in one command, but at most about 500 lines of output: more is cut off, and you would read it twice.
- Write all tests of a file in one go, not one after another.
- Don't work out by reading whether something is tested. The script in step 2 knows it better and costs almost nothing.

## 1. Look

1. In one command: the project's `CLAUDE.md` if there is one, `git status`, the size of each file in the area, and where its tests are. Read `~/.claude/skills/swift-unit-test/references/test-rules.md` and `swift-testing.md` next to it. The project's rules win.
2. Run all tests in the background with `swift_check.py test`, so you know the number and any test that already fails. If the project doesn't build, stop and report.
3. **App code:** read the files with logic completely (view models, services, models, rules). From view files, take only functions with logic: `grep -nE "func |static |guard |catch|onChange|onDisappear"`, and then the lines around what matters. For a whole app, start with what can lose or damage the user's data (saving, deleting, migration, sync, import, restore, money, dates). Say in the report what you didn't read.
4. **Tests:** list the names (`grep -nE "struct |func .*\("` on the test files of the area). Read the shared helpers and one typical suite, for the style. Open another test only when you change it.
5. **Docs:** only the sections about the area (`grep -n "^#" spec.md`).

## 2. Find the gaps

From the code, list the behaviours a user would miss: each `guard`, `catch`, comparison, limit, order and save that matters. Not functions, and nothing that `test-rules.md` says not to test. Then ask the script which ones nobody watches. Write **one** `mistakes.json` in a temporary folder (`mktemp -d`):

```json
[{"name": "last day not counted", "file": "App/Models/DateRange.swift", "old": "a line from the file", "new": "the same line with a mistake"}]
```

`python3 ~/.claude/skills/swift-test/scripts/mistake_check.py mistakes.json --short`

- **About 25 mistakes, the worst damage first,** and spread over all the files with logic: a file you skip is a file you know nothing about. For a whole app up to 40.
- `old` must be in the file exactly once: take more of the line, or more lines.
- Mistakes a person could make: `<` for `<=`, a missing `guard`, a wrong order, a forgotten save, a swapped field, an ignored error, an old value kept. Not a crash or a deleted function: every test notices those.
- **CAUGHT:** already tested, leave it. **MISSED:** a gap, if the user would see a difference. If not (another check does the same job), drop it before you write a test for it, and say so in the report. **NOT BUILT:** write it differently. If nothing at all is caught, add a mistake that an old test surely notices, to see that the check works.
- **Mac apps:** the tests run on the user's own Mac, and every copy of the app shares its settings and files. Before the first run, check in the code that the tests can't change the user's real data (own bundle id for Debug, or paths and `UserDefaults` as parameters). If they can, leave out the mistakes that could save or delete something, and say so in the report.
- It takes about 20 seconds for each mistake. Start it in the background and run nothing heavy beside it, because a busy Mac makes tests slow and unreliable. You are told when it ends; meanwhile write the tests for the gaps you are sure of.

Take the gaps with the worst damage. **At most about 20 tests in one run,** so that the user can still read them all; the other gaps go into the report. No gaps? Say "already well tested" with the numbers, and stop. That is a good result.

**The kind of test:** the smallest one that notices the mistake.

| What could go wrong | Kind |
|---|---|
| A rule, calculation, text, state of a view model | unit |
| Something saved, reopened, migrated, imported, sent, or done by several parts together | integration, with the real parts and a fake only at the edge |
| A user can't finish an important path, and no smaller test can notice it | UI (XCTest) |
| Something got slow that a user can feel | speed (XCTest) |

One behaviour gets one kind of test. An old test that is too weak: make it stricter instead of writing a second one.

## 3. Write

- Put tests where the project already has tests for that type, or in a new `<Type>Tests.swift` in the matching folder. Copy the style, names and helpers. Don't make a second fake of something that has one.
- One strong test may close several gaps, for example one table of edits that must all survive a restart. Read what was saved through a **new** context, as after a restart.
- **When a new test fails, find out who is right** before changing anything: the code, its comments, `spec.md`. If the app is wrong, keep the test exactly as strict, wrap only the failing check in `withKnownIssue("what is wrong")` (in XCTest: `XCTExpectFailure`), and report the bug at the top. Never bend a test to what the code does now without saying so.

## 4. Prove

A test that never failed proves nothing. Take the **same** `mistakes.json`, keep the gaps you wrote tests for, add `"tests": ["AppTests/DateRangeTests"]` to each, and run the script again. A new test that no mistake in the list reaches needs one of its own.

- **CAUGHT:** good, if the test it names is the one you meant. **MISSED:** make the test stronger or delete it. If the mistake really changes nothing for the user, explain it in the report. A missed mistake is never left out of the numbers.
- For a test inside `withKnownIssue`, put in the **fix**: the test must notice that the bug is gone.

Then look for tests that fail only sometimes: `swift_check.py test --only <changed suites> --repeat 20`. For UI tests `--clean-sim --repeat 3`, once, when they are finished.

## 5. Final check

1. All tests pass: the old number plus your new ones. Tests with a known issue are counted apart. UI tests have a scheme of their own: run them with `--only <UITests target>` and add the numbers.
2. If you changed app code (identifiers), also `swift_check.py release`.
3. `git status` and `git diff --stat`: only what you were allowed to change.
4. Is any expected value calculated the same way as in the app? Do two tests say the same thing? Remove them.
5. `mistake_check.py --clean` deletes the copies and their simulators.

## Report

Your last message is the report, and the user reads it as it is. Use the language of the task, simple words and short sentences. Write only what you did and measured yourself.

```
# `/swift-test <area>`

| | |
|---|---|
| Tests | 445 before, 460 now, all pass |
| New | 12 unit, 3 integration, 0 UI, 0 speed; 1 old test made stricter |
| Mistakes put in on purpose | 25: the old tests missed 14 |
| Caught by the new tests | 13 of 14, the missed one is explained below |
| Failed only sometimes | none in 20 runs |
| Test files changed | `A.swift`, new `B.swift` |
| App code changed | nothing |
| Not read | the views |

## Bugs found
<for each: what the user sees, input, expected, actual, file and line, the test that shows it. Or "None".>

## New tests
| Test | What would break for the user without it | Mistake it caught |

## Already well tested
<one or two lines: where the old tests caught the mistakes>

## Still not tested
| What | Why | Advice |
<the gaps you left, UI paths, speed, what only a real iPhone can show>

## Please decide
<questions with your advice, small app changes that would make testing possible. Or "Nothing".>
```

Count the tests from the run, not from memory. A bug you only suspect is written as a suspicion.
