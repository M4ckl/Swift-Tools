---
name: swift-perf-test
description: Measure the speed and memory of Swift code and iOS apps with XCTest measure blocks and XCTMetric - app launch, scrolling, heavy functions, database work - and compare before and after a change. Use for /swift-perf-test, or when the user asks for performance tests, a benchmark, launch time, memory use, hitches, or whether a change made something faster or slower.
argument-hint: "[function, screen or 'launch']"
---

# Swift performance tests

Goal: honest numbers for the few places where speed matters, so a slowdown is noticed.

**Area:** $ARGUMENTS
If it's empty, propose 2-3 places a user would feel: launch, the longest list, the heaviest calculation. Don't measure code that takes no noticeable time.

## Steps

1. Read `~/.claude/skills/swift-unit-test/references/test-rules.md`. Check if this is already measured.
2. Choose where the test lives:
   - **a function, parsing, database:** the unit test target
   - **launch, scrolling, a whole screen:** the UI test target. If there is none, follow step 2 of `/swift-ui-test` (ask first).
3. Write it with **XCTest**. Swift Testing can't measure.
4. Run it with `--optimized`, because Debug code can be many times slower than what users get:
   `python3 ~/.claude/skills/refactor-code/scripts/swift_check.py test --optimized --only Target/Suite`
   It prints the average and how much the runs vary. Add `--clean-sim` for launch and screens.
   In Release, `#if DEBUG` launch arguments don't exist. If the test needs them, run it without `--optimized` and say so.
5. Comparing before and after: same Mac, same simulator, same settings, nothing heavy running beside it. Measure the old code, change it, measure again, then the old code once more if the difference is small.

## Code

```swift
nonisolated final class TripSpeedTests: XCTestCase {
    /// 500 trips is more than any real user has.
    @MainActor func testSortingTrips_speed() {
        let trips = makeTrips(count: 500)          // setup is outside, so it isn't measured
        let options = XCTMeasureOptions()
        options.iterationCount = 10
        measure(metrics: [XCTClockMetric(), XCTMemoryMetric()], options: options) {
            _ = TripSorter.sorted(trips)
        }
    }

    @MainActor func testLaunch_speed() {
        measure(metrics: [XCTApplicationLaunchMetric()]) { XCUIApplication().launch() }
    }
}
```

- If the target uses "MainActor by default", the class must be `nonisolated` and its functions `@MainActor`, as above.
- `XCTClockMetric` time, `XCTCPUMetric` work done, `XCTMemoryMetric` memory, `XCTStorageMetric` writing to disk, `XCTHitchMetric` stutter while scrolling, `XCTOSSignpostMetric` a part you marked in the app.
- Setup for each run: `options.invocationOptions = [.manuallyStart]` and `startMeasuring()` inside the block.
- Use the result (return it or check it), or the optimizer may remove the work.
- Async code: start a `Task` in the block and wait for an `XCTestExpectation`.
- Use a realistic amount of data and a large one. If 10 times more data takes 100 times longer, that's the finding.
- The first launch after installing is slower. Read all runs, not only the average.

## Reading the numbers

- **Varies more than about 10%:** too noisy to compare. Close other apps, use more runs or more data.
- A difference smaller than the variation is **no difference**. Say so.
- A simulator runs on the Mac's processor. It's good for comparing two versions, not for "it takes 0.3 s on an iPhone". Launch, scrolling and memory should be checked on a real, older iPhone before you promise anything. Hitches are only meaningful there.
- A test without a **baseline** never fails: it only records. The user can set one in Xcode (click the measured value, then "Accept"), and it's valid only for that device type. Say this in the report.
- Slow, but why? A test can't tell. Use Instruments (Time Profiler, SwiftUI) before changing code.

Don't make the code faster in the same step, unless the user asked for it.

Finish with the report from `test-rules.md`, and add a table: what, average, variation, Debug or Release, which simulator or device.
