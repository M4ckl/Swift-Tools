# Swift Testing: what is easy to get wrong

Partly based on [Swift Testing Pro](https://github.com/twostraws/Swift-Testing-Agent-Skill) by Paul Hudson (MIT, see `swift-testing-LICENSE.txt`), shortened and changed.

## Suites

- `struct`, without `@Suite`. Write `@Suite` only to give it a name or a trait. No `test` prefix in names, no `XCTAssert`.
- Setup goes into `init()`, which may be `async throws`. It must work without parameters.
- `@available` goes on each test, not on the suite.
- Check whether the test target already uses "MainActor by default". If not, put `@MainActor` on suites that test main-actor code.
- Names in backticks (``func `Strips HTML tags`()``) only if the project already uses them.

## Checks

- `#expect(isOpen == false)`, not `#expect(!isOpen)`: with `!`, a failure doesn't show the value.
- `try #require` for what must be true before the test makes sense, and to unwrap. Never `!`.
- A test that reaches no `#expect` **passes**. Watch out for checks inside a loop over an empty list, an `if let` or a callback that never runs. Require the count first.
- Errors: name the exact one, `#expect(throws: ImportError.tooLarge) { … }`. `Error.self` passes for any error. For an error with values, keep what the macro returns: `let error = #expect(throws: ImportError.self) { … }`, then check `error`. The version with a second closure (`throws: { … }`) is deprecated.
- `precondition` and `fatalError`: `await #expect(processExitsWith: .failure) { … }`. It works on macOS, not in an iOS simulator.
- Checks shared by several tests: a function with `sourceLocation: SourceLocation = #_sourceLocation`, passed on to each `#expect`. A failure then shows the test's line.
- Add a message to `#expect` only when the values don't explain the failure.
- A test for a reported bug: `.bug("https://…")` or `.bug(id: 182)`.
- `withKnownIssue("why") { … }` fails when the bug is gone. That is wanted. `isIntermittent: true` hides that: don't use it to make an unreliable test green.

## Many inputs

- At most two lists in `arguments:`. Two lists make every combination. For pairs use `zip` or tuples. `zip` silently drops what is left over in the longer list, so tuples are safer.
- Write plain numbers in the tuples (`1410`, not `23 * 60 + 30`). Sums there can stop the build with "unable to type-check this expression in reasonable time".

## Async

- `await confirmation { confirm in … }` doesn't wait. Everything must have happened when its closure ends. If the code starts its own `Task`, wait for that task, or use the project's helper that waits for a condition.
- `confirmation(expectedCount: 0)` means "never happens". Ranges need a lower end: `1...` or `2...5`.
- Old callbacks: `withCheckedContinuation`, resumed exactly once.
- `.timeLimit(.minutes(1))` for tests that could hang. There is no `.seconds`.
- `.serialized` on a suite runs its tests one after another. On a single test it only matters if the test has `arguments:`. Other suites still run at the same time.

## Hidden dependencies

- `UserDefaults`: `UserDefaults(suiteName: UUID().uuidString)`, removed in `defer` with `removePersistentDomain(forName:)`.
- Time, language, time zone, random numbers, network: pass them in. If the code doesn't let you, propose a parameter with a default value.
- Test view models and rules, not SwiftUI views: `@State` doesn't work outside the screen.
