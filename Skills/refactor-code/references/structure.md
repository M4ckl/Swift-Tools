# Structure of files and folders

## Which split?

There is no official Swift rule, and experienced teams disagree:

- Swift by Sundell, Kodeco and Google: extensions are a good way to organize a type.
- Mozilla's Firefox team: don't move code into an extension in a new file just to make a file shorter. It hides the real problem, that the class does too much.
- Swift Forums: a file is also a wall. The fewer files can touch private data, the less you must read to trust the code.

So choose by the reason:

| Situation | Choose |
|---|---|
| File is fine but hard to scan | Same file: `// MARK:` or an extension per subject |
| Class has clear subjects that share its private data | **Extensions in the same file** |
| Type is really big (about 400+ lines), subjects need few private members | `Type+Topic.swift` files |
| A subject has its **own data** and doesn't need the rest | A new type |
| Unrelated types in one file | A file for each. A small private helper stays with its only user |

SwiftLint warns at 400 lines in a file and 250 in a type. These are reasons to look, not reasons to split.

## One type in a folder

```
RootTabView/
  RootTabView.swift              stored properties, init, body: the whole story
  RootTabs.swift                 a part with its own data: its own type
  RootTabView+Links.swift        a subject that shares the type's data
  RootTabView+Debug.swift        launch arguments, debug builds only
```

- **When:** the type is big *and* has subjects a reader looks for separately. Long but about one thing: leave it in one file.
- **A new type before an extension.** An extension in a new file makes the file shorter, but the type is as big as before. If a part has its own data, take it out as a type.
- **The price is `private`.** Swift has no access level for "this type, in all its files" (`typeprivate` is only a proposal). What another file uses becomes internal, so the whole app can touch it. Open only what's needed, keep the rest `private`, and prefer `private(set)` when the others only read.
- **Names:** `Type+Topic.swift`, where the topic is a subject (`Backup`, `Links`) or a protocol (`ViewModelFactory`). Not `+Helpers`, `+Private` or `+Extensions`.
- **Folder** from three files on, with the type's name, in the place where the file was.
- In a file with one extension, no `// MARK:` is needed. A `///` line above the extension says what it's for.
- **SwiftUI:** computed properties and extensions only make a view easier to read. A `View` type can also let SwiftUI skip its `body` when its inputs didn't change, but not when that view has `@AppStorage`: then it always looks changed (measured on iOS 27.2). Pass the value in instead. Don't promise speed without counting the redraws with `Self._printChanges()`. Moving code into a new `View` moves its `@State` and `@Namespace` too, so check animations and transitions in the app.
- A bigger number of files doesn't make the app slower.

## Order inside a file

From what everyone needs to the details:

1. Small types that belong to it (enums, `Route`)
2. The main type: stored properties grouped by subject, `init`, then its core functions
3. One extension per subject, the most important first
4. Protocol conformances, each in its own extension
5. Private helper types, previews

Stored properties can't move to extensions, so group them in the main type **with the same names and order as the extensions below**. Then a reader who sees a property knows where its functions are.

## Section comments

```swift
// MARK: - Onboarding

/// The first-launch tour, and New Trip right after it.
extension AppRouter {
```

- `// MARK: - Name` draws a line and adds an entry in Xcode's file menu. Use it between top-level parts. Inside a type, use `// MARK: Name` without the dash.
- The name is the subject (`Onboarding`), not `Methods`, `Private` or `Helpers`.
- Add the `///` line only if it says more than the name.
- One or two members don't need their own section. More than about eight sections means the type has too many jobs.

## Folders

- **By feature first** (`Trips/`, `Map/`), then by kind inside if needed. Things that change together live together.
- Shared code goes in a shared folder only when two features really use it.
- File name = main type. `Type+Topic.swift` for an extension of your type, `String+Unit.swift` for another type.
- A folder for one file isn't needed. When three files clearly belong together, make one.
- Put code next to its only user.
