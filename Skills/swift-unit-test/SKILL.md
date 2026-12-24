---
name: swift-unit-test
description: Write or improve fast Swift unit tests with Swift Testing (@Test, #expect, parameterized tests, fakes) for functions, view models, services and rules. Use for /swift-unit-test, or when the user asks for tests, unit tests, mocks or better coverage for Swift code, or wants a regression test for a bug. For SwiftData, network or StoreKit together use swift-integration-test; for tapping through the app use swift-ui-test; for speed use swift-perf-test.
argument-hint: "[file, type, folder or bug]"
---

# Swift unit tests

Goal: a few clear tests that catch real bugs and don't break when the code is only tidied.

**Area:** $ARGUMENTS
If it's empty, use the Swift files changed in git, and say which ones. A name without a path is fine: find it. If it describes a bug, first write a test that fails because of the bug.

## Steps

1. Read `references/test-rules.md` and `references/swift-testing.md`.
2. Read the code completely and find who uses it. Read the project's existing tests and helpers for this area.
3. List the behaviours: normal, edges, failures. Cross out what is already tested. If nothing is left, say so and stop.
4. Write the tests in the matching file, or a new `<Type>Tests.swift` in the same folder as the code has.
5. Run them, then put mistakes in the code for the important ones (see the rules), then run the whole suite.

## Swift Testing

```swift
struct TripDatesTests {
    @Test(arguments: [(1, 1), (3, 3), (31, 31)])
    func dayCount_countsTheFirstAndLastDay(lastDay: Int, expected: Int) {
        // Given
        let sut = DateRange(start: date(2090, 7, 1), end: date(2090, 7, lastDay))

        // Then
        #expect(sut.dayCount == expected)
    }
}
```

- `struct` suites: each test gets a new one, so nothing leaks between tests. Use `init` for shared setup, and a `final class` with `deinit` only if something must be cleaned.
- `#expect` to check. `try #require` when the test makes no sense without the value.
- Errors: `#expect(throws: ImportError.tooLarge) { try … }`. Check the exact error, not only that there was one.
- Tables of inputs: `arguments:`. Two lists make **every combination**; use `zip` or tuples for pairs.
- Async: `await` it. For callbacks use `confirmation`. It doesn't wait, so the event must happen before its closure ends.
- Tests run **at the same time**. Shared things (`UserDefaults.standard`, a singleton, one file) make them fail at random. Give each test its own (`UserDefaults(suiteName:)`, a folder with a `UUID`). `.serialized` only orders tests inside its suite, so it doesn't protect against other suites.
- Decimals: compare with a tolerance, `abs(a - b) < 0.001`.
- `@Observable` models: change them through their functions and check the properties. SwiftUI isn't needed.

## Fakes

Write small ones by hand, next to the tests:

```swift
final class FakeTripRepository: TripRepository {
    var trips: [Trip] = []
    var error: Error?
    func allTrips() throws -> [Trip] {
        if let error { throw error }
        return trips
    }
}
```

Look for an existing fake first. Finish with the report from `test-rules.md`.
