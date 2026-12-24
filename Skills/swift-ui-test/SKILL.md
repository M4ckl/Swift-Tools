---
name: swift-ui-test
description: Write reliable UI tests for iOS apps with XCUITest - launch the app, tap through a user's path, check what is on screen, with accessibility identifiers, screen objects and an accessibility audit. Can add the UI test target if the project has none. Use for /swift-ui-test, or when the user asks for UI tests, end-to-end tests, a smoke test, or to fix a UI test that sometimes fails. For logic without the screen use swift-unit-test; for launch or scroll speed use swift-perf-test.
argument-hint: "[screen or user path]"
---

# Swift UI tests

Goal: a few tests that prove a user can finish the most important paths. They are slow, so everything that can be a unit test should be one.

**Area:** $ARGUMENTS
If it's empty, propose the 3 most important paths of the app (for example: add a trip, open it, delete it) and ask which to write.

## Steps

1. Read `~/.claude/skills/swift-unit-test/references/test-rules.md`.
2. **Target.** Look for a UI test target. If there is none, ask the user, because it changes the Xcode project. Then run `python3 ~/.claude/skills/swift-ui-test/scripts/add_ui_test_target.py App.xcodeproj`. It makes `AppUITests` with its own scheme, so the normal test run stays fast. Wait until it says "Added the target" before you run anything else. Xcode may show that the project changed on disk: the user should choose to reload it.
3. **A known start.** Search the app for launch arguments that already exist (`UserDefaults.standard.bool(forKey:`, `ProcessInfo.processInfo.arguments`): skip onboarding, open a screen, add sample data. If one is missing, propose the smallest one inside `#if DEBUG` and ask before changing the app. Without a way to start empty, the app's data stays between tests, and an old entry can make a test pass by accident: give each test data that nothing else uses, and delete leftovers **first**, not only at the end.
4. **Find the elements.** Read the SwiftUI code of each screen on the path. Prefer, in this order: an identifier that exists, a label that is fixed by the launch language, a new `.accessibilityIdentifier("newTrip.save")`. Adding identifiers doesn't change what the user sees or hears; list them in the report. Never add an `accessibilityLabel` only for a test, because VoiceOver reads it.
5. Write a screen object for each screen, and the tests.
6. Run on the separate simulator, so that the user's app data isn't touched:
   `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py test --clean-sim --only AppUITests`
   Then run each new test 3 times (`--repeat 3`). One failure in three means it isn't finished.

## Code

XCTest is the default. Swift Testing can drive the app too (`@Suite(.serialized) @MainActor`), but speed measurements need XCTest. Follow what the project uses.

```swift
nonisolated final class NewTripUITests: XCTestCase {
    @MainActor func testAddingATrip_showsItInMyTrips() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-hasCompletedOnboarding", "YES", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()

        let trips = TripsScreen(app: app)
        trips.addTrip(country: "Italy")

        XCTAssertTrue(trips.card("Italy").waitForExistence(timeout: 5))
    }
}

@MainActor struct TripsScreen {
    let app: XCUIApplication

    func card(_ name: String) -> XCUIElement { app.buttons["trip.\(name)"] }
    func addTrip(country: String) { … }
}
```

- If the target uses "MainActor by default", the class must be `nonisolated` and its test functions `@MainActor`, as above. Otherwise it doesn't compile.
- Screen objects know how to find and tap things. The **test** decides what is right, so checks stay in the test.
- Wait for the thing itself: `waitForExistence(timeout:)`, `waitForNonExistence(timeout:)`, `wait(for: \.isEnabled, toEqual: true, timeout:)`. Never `sleep`.
- Fix language and region in the launch arguments, or labels and dates change with the simulator.
- Each test starts the app itself and doesn't need another test to run first.
- Check the result the user cares about ("the trip is in the list"), not every label on the way.
- System alerts (photos, notifications) belong to another app: `XCUIApplication(bundleIdentifier: "com.apple.springboard")`.
- `try app.performAccessibilityAudit()` finds small text, low contrast and missing labels. Run it once on the main screens and report what it finds as hints, because it is often wrong about text on photos and glass. Keep it as a test only if it passes without exceptions.

## When a tap does nothing

The element may still be moving, so the tap lands beside it. It looks like a bug in the app. Wait until its `frame` is the same twice. The recording in `result.xcresult` (next to `test.log`) shows what happened.

## When an element isn't found

Print `app.debugDescription` and read the real tree before guessing. Usual reasons: it's outside the screen in a lazy list (scroll to it), SwiftUI joined several texts into one element, or it's another type (`buttons`, `staticTexts`, `otherElements`). If the type isn't clear, use `app.descendants(matching: .any)["id"]`.

Finish with the report from `test-rules.md`, and add: the identifiers and launch arguments you added, and how long the tests take.
