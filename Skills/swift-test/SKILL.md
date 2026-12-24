---
name: swift-test
description: Find what is not tested in a Swift file, folder or whole app and write the right tests with the swift-test agent - it chooses between unit, integration, UI and speed tests, and proves that the new tests catch real mistakes. Use for /swift-test, or when the user wants a feature or app tested as a whole, asks what is not covered, or wants all the test skills at once. For one known kind of test use swift-unit-test, swift-integration-test, swift-ui-test or swift-perf-test. The result is a report written for the user - show it to them complete and unchanged.
argument-hint: "[file, folder, feature or bug] [ui] [speed]"
context: fork
agent: swift-test
---

Write the missing tests for this area of the Swift project in the current folder: **$ARGUMENTS**

- A name without a path is fine: find it. If several things match, take the one in the app's own code and say so.
- If no area is given, take the Swift source files changed in git (`git status`, then the commits that the main branch doesn't have). If there are none either, change nothing and say that an area is needed.
- `ui` allows UI tests even if the project needs a new UI test target for them. `speed` asks for measurements. Without these words, only propose them.
- Follow your steps to the end: look, map, write, prove, final check. Then give the full report.
