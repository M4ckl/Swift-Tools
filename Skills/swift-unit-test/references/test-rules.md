# Rules for every kind of test

## Which test?

| Question | Skill |
|---|---|
| Does this function, view model or rule give the right answer? | `/swift-unit-test` |
| Do real parts work together (SwiftData, files, network layer, StoreKit)? | `/swift-integration-test` |
| Can the user finish this path in the app? | `/swift-ui-test` |
| Did it get slower? | `/swift-perf-test` |

Use the smallest kind that can catch the bug. Many unit tests, fewer integration tests, a few UI tests for the most important paths.

## What to test

1. Ask: **what would hurt the user if it broke?** Lost data, wrong dates or money, a dead end on screen. Start there.
2. For each behaviour: the normal case, the edges (empty, one, many, zero, midnight, another time zone, very long text), and the failure (error thrown, no network, damaged file).
3. Test what the code **does**, not how. If a test breaks after a refactor that changed no behaviour, it's a bad test.
4. Don't test: Apple's frameworks, plain getters, a view's exact layout, or private functions (test them through the public one).

## Is the test worth having?

- **It can fail.** A test that never failed proves nothing. After it passes, put a mistake in the code (`<` for `<=`, a missing line) and see the test fail, at least for the most important new tests. Do it in a copy, so that the user's code isn't touched: `python3 ~/.claude/skills/swift-test/scripts/mistake_check.py mistakes.json` (run it without a file to see the format).
- One behaviour per test. The name says the situation and the result. The same rule in several places (an archived trip refuses every edit) is one behaviour.
- The expected value is written by hand, not calculated with the same formula as the code.
- It passes alone, in any order, and at any time of day. Pass in dates, time zones, languages and random values. Don't use "now".
- No `sleep`. Wait for the thing itself.
- No real network, iCloud, App Store or user data.
- Clean up files in `defer`.

## Real, fake or mock?

Prefer the real thing if it's fast and predictable, then a **fake** (a small working version, such as a repository in memory), then a stub with fixed answers. Check "was this called?" only when the call itself is the result, such as "the photo was uploaded once".

If code can't be tested because it makes its own dependency (`URLSession.shared`, `Date.now`), don't rewrite the app quietly. Propose the smallest change (a parameter with a default value) and ask.

## When a test fails

- **The test is wrong:** fix the test.
- **The app is wrong:** keep the test, don't weaken it, and don't fix the app without asking. Report the bug with input, expected and actual result. If the user wants a green run until then, use `withKnownIssue`.
- **It fails sometimes:** find the cause (`swift_check.py test --only … --repeat 20`). Don't add retries.

## Already covered? Stop

Read the existing tests first. If the behaviour is already tested, say which test covers it and add nothing. More tests aren't better: each one costs time to read and run.

## Match the project

Same target, folders, naming, helpers (look in `Support`, `Mocks`, `TestSupport`) and comment style (for example `// Given`, `// When`, `// Then`). The project's `CLAUDE.md` wins over these rules.

## Running

`python3 ~/.claude/skills/refactor-code/scripts/swift_check.py`
- `test --only Target/Suite` while you work. For one Swift Testing function add `()`: `Target/Suite/name()`
- `test` for everything, once at the end
- It fails if **zero** tests ran. Plain `xcodebuild` reports success in that case.

## Report

For a skill used alone. The `swift-test` agent has its own format. Short, in the user's language and level of English:

- Tests added: a table of test → what would break for the user if it fails
- Results, and which tests you saw fail on purpose
- Bugs found, not fixed
- What is still not tested, and why

Don't commit unless the user asks.
