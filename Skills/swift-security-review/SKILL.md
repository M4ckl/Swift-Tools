---
name: swift-security-review
description: Check a Swift file, folder or whole iOS app for security and privacy problems with the swift-security-reviewer agent - data from other people (files, links, iCloud sharing), stored data, logs, network, secrets, permissions, privacy manifest. Use for /swift-security-review, or when the user asks if an app or code is safe, wants a security or privacy check, a check before release, or added deep links, file import, sharing, login, Keychain or a web view. It changes nothing. The result is a report written for the user - show it to them complete and unchanged.
argument-hint: "[file, folder or feature]"
context: fork
agent: swift-security-reviewer
---

Review the security and privacy of this area of the Swift project in the current folder: **$ARGUMENTS**

- If no area is given, review the whole app.
- For a file or folder, still follow its data to where it comes from and where it ends up.
- Follow your steps to the end, then give the full report.
