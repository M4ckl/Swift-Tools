---
name: swift-data-guardian
description: Check that a Swift app never loses, damages or locks away its user's saved data, with the swift-data-guardian agent - SwiftData and Core Data versions and migrations, saving and deleting, files, backup and restore, iCloud rules. Use for /swift-data-guardian, or when the user changed a model or a saved format, plans an update of a released app, or asks if users' data is safe. It changes nothing in the project. The result is a report written for the user - show it to them complete and unchanged.
argument-hint: "[file, folder or feature]"
context: fork
agent: swift-data-guardian
---

Check that the user's saved data is safe in this area of the Swift project in the current folder: **$ARGUMENTS**

- If no area is given, check the whole app.
- For a file or folder, still follow its data to the store, the files and the backup.
- Follow your steps to the end, then give the full report.
