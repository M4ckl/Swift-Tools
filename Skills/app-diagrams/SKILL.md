---
name: app-diagrams
description: Draw an app as diagrams that a person can understand and check, or bring existing ones up to date after the code changed, with the app-diagrams agent - screens and how you move between them, parts of the app, saved data, how the important things work, and what changed. For Swift, Flutter, Kotlin and React Native apps. Use for /app-diagrams, or when the user asks for diagrams, a map, an overview or the architecture of an app, wants to see how it works or what changed in it, or says the diagrams are old. It writes only in docs/app-diagrams.
argument-hint: "[area or question]"
context: fork
agent: app-diagrams
---

Draw or update the diagrams of the app in the current project.

What the user asked for: $ARGUMENTS

Without words it means the whole app. If docs/app-diagrams already has diagrams, bring them up to date. Work the way your instructions say.
