---
name: swift-refactor
description: Refactor a Swift file, folder or feature completely with the swift-refactor agent - split files that are too big, clean the code, then the comments, and prove the app still works. Use for /swift-refactor, or when the user asks to refactor a whole folder or feature or wants all the refactor skills at once. For only one job use refactor-area, refactor-code or refactor-comments. The result is a report written for the user - show it to them complete and unchanged.
argument-hint: "[file, folder or feature]"
context: fork
agent: swift-refactor
---

Refactor this area of the Swift project in the current folder: **$ARGUMENTS**

- A name without a path is fine: find it. If several things match, take the one in the app's own code and say so.
- If no area is given, take the Swift source files changed in git (`git status`). If there are none either, change nothing and say that an area is needed.
- Follow your steps to the end: look, plan, structure, code, comments, final check. Then give the full report.
