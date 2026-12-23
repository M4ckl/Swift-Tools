# Swift and SwiftUI

## Extensions and access

- `private` members are visible in every extension of the type **in the same file**, but not in other files. Prefer `private` to `fileprivate`.
- `private(set)` can be read from other files but not changed there.
- Extensions can't hold stored properties, `deinit` or a class's designated `init`.
- Put a protocol conformance in its own extension when it has several members. `Hashable` and similar stay on the main line.
- Don't write `private extension` to hide a mix of things. Mark the members.
- `@Observable` and `@Model` need the stored properties in the main type. Never add or remove `@ObservationIgnored` while refactoring: it changes when views update.

## Style

- `guard` for early exits, `if let name {` in the short form, `switch` without `default` for your own enums, so the compiler finds missing cases.
- `struct` by default, `final class` when identity matters.
- Leave out `self.` where the compiler allows it, unless the project writes it.
- Trailing closure for the last closure only, if the meaning stays clear.
- No force unwrap in new code. An existing one is a finding to report, since removing it changes behaviour.

## SwiftUI: small changes that change behaviour

- Moving part of `body` into a **new `View` struct** changes identity and state. It's often right for performance, but check animations, `@State`, focus and transitions.
- Moving it into a computed property is safer, but only makes the file easier to read.
- The order of modifiers matters. Don't sort them.
- `if/else` around a view creates two different views; `.opacity` keeps one.
- `.task(id:)`, `.onChange` and `.id()` decide when things reload. Keep the values the same.
- Text for the user must stay localizable: `Text("…")` finds a translation, `Text(someString)` doesn't.

## Concurrency

- Moving code out of an actor, or adding `nonisolated`, `@concurrent` or `Task {}`, is a behaviour change. Don't do it while cleaning up.
- Keep `[weak self]` as it was.

## Tests

`scripts/swift_check.py` finds the project, scheme and simulator, and keeps build files in a temporary folder. Missing tests for the code you want to change? `/swift-unit-test` writes them. After moving files, also do a Release build: `#if DEBUG` code can hide a missing symbol.
