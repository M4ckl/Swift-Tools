# Comments

**The code says what happens. A comment says what the code can't.** Usually that is *why*, *why not another way*, or *what to be careful about*.

Experts disagree on how many comments are good. *Clean Code* sees most as a failure to write clear code. John Ousterhout answers that much of what the author knows can't be put into code. Use what both accept: first make the code clear, then write down what is still not obvious. Never delete useful knowledge just to have fewer comments.

## Delete

- Repeats the name or the line: `/// The user's name.` above `userName`
- Old code in a comment. Git remembers it.
- History and authors: "added in March", "fixed by Tom"
- `// end if`, lines of `=====`, empty `// MARK:`
- Out of date, and the true version would be obvious anyway

## Keep, or make shorter

- **Why:** a decision, or an option that was tried and didn't work
- **Danger:** order of calls, thread, "SwiftUI drops a sheet shown over another one", a workaround for a bug (with its link)
- **Meaning of values:** units, what `nil` means, allowed range, where a number comes from
- **Rules between things:** "true until `newTripDidDismiss`", "set by `RootTabView`"
- **A type's job**, when its name doesn't tell the whole story

## Write

1. **One sentence if possible, three at most.** A longer explanation belongs in the docs, or shows that the code is too complicated.
2. Simple words and whole sentences. Write for a teammate who is new to this file and may not be a native speaker.
3. The first sentence must make sense alone, because Xcode shows it as the summary.
4. Say what happens to the **user** or the **app** if someone breaks the rule. "Otherwise the tab bar disappears on every tab" beats "Important!".
5. Name real things (`RootTabView`), not "the other class".
6. Don't describe how a function works inside in its `///` comment. Say what it does for the caller.
7. Put the comment right above the thing it's about.
8. **One comment is one line.** If the next `//` or `///` line only continues the one before, join them, also when it's a new sentence about the same thing. Xcode wraps long lines by itself. See the example below.
9. Same style as the rest of the project. Don't add a comment to everything for symmetry.

`///` is for declarations (Quick Help shows it). `//` is for notes inside code.
Use `- Parameter`, `- Returns` and `- Throws` only when they add something the names and types don't say.

## Examples

Useless, so delete:
```swift
/// The passport with its stickers, and the achievements.
case passport
```

True but unclear, so rewrite:
```swift
/// Set by the app once ready.                                             // before
/// Gets friends' changes. `RootTabView` sets it; nil until a screen appears.  // after
var onRemoteChange: (() async -> Void)?
```

Too long, so keep only the reason:
```swift
// before
/// Hidden while a trip or visited country is open. Driven by the path so it returns as the pop starts.
/// Only the selected tab decides: a background tab with a trip open (left there in the side-by-side layout,
/// then the phone turned upright) otherwise hid the bar on every tab, leaving no way to switch.
// after
/// Hidden while a trip or a visited country is open. Only the selected tab decides. Otherwise a trip left open in another tab would hide the bar everywhere.
```

One comment cut into two lines, so join it:
```swift
// before
// A fallback in case the effect never reports its end (the tab bar rebuilt its views meanwhile): the
// original is never left hidden and the copy never left behind.
// after
// A fallback in case the effect never reports its end (the tab bar rebuilt its views meanwhile): the original is never left hidden and the copy never left behind.
```
Don't join two comments about different things, list items, code examples, `- Parameter` lines, or parts separated by an empty `///` line. If the project's linter limits the line length for comments, or the joined line would be longer than about 300 characters, make the text shorter first.

A comment that a name can replace (suggest it, `/refactor-code` does it):
```swift
let timeout = 30  // seconds   →   let timeoutSeconds = 30
```

## Comments that tools read

Don't change these without knowing the effect: `// swiftlint:disable`, `// swift-format-ignore`, `// swift-tools-version`, `// ignore:`, `# noqa`, `# type:`, `// @ts-ignore`, `//go:build`, license headers, `// TODO:` with a ticket number. `// MARK:` builds Xcode's file menu: rename it, but keep the form.

A `TODO` stays if it says what and why. List those that look finished.
