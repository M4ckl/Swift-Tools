# Clean code

Measure everything by one question: **how much must a reader keep in their head?** Not by the number of lines.

Kent Beck's order for simple design: it passes the tests, it shows its purpose, it doesn't repeat itself, it has the fewest parts. When two rules disagree, being easy to understand wins.

## What to look for, most useful first

| Problem | What to do |
|---|---|
| Name is vague or lies (`data`, `handle`, `flag`, `isReady` that also saves) | Rename to what it means. Same word for the same thing everywhere |
| Deep nesting | Leave early with `guard`/`return`; the main path stays on the left |
| One function does several jobs | Extract a part that has a **good name of its own** |
| Complicated condition | Give it a name: `let canPresent = ...` |
| Unused code, parameters, imports, old code in comments | Delete, after searching for other uses (tests, previews, `#if`, strings, selectors) |
| Number or text with no meaning | Named constant next to its use |
| `Bool` argument that changes what a function does | Two functions, or an enum |
| The same three values always travel together | A small type |
| The same **rule** in several places | One place |
| Something is more visible than needed | `private` |
| Members in a random order | Group by subject, see `structure.md` |

## Limits on good ideas

- **Function length:** SwiftLint warns at 50 lines and some books want 10. Don't split by number. Split when you can name the part so well that the reader doesn't need to open it. If they must jump through five tiny functions to follow one idea, that's worse.
- **Duplication:** similar isn't the same. Two pieces that will change for different reasons should stay separate. Wait for the third copy. A wrong shared abstraction costs more than a copy (Sandi Metz).
- **Clever or short** isn't clean. One plain `if` beats a chain of operators.
- **No new layers "for later".** A protocol with one implementation needs a reason, such as a fake in tests.
- **Consistency:** if the whole project does it one way, keep that way, even if you'd choose another.

## Names

- Clear where it's **used**, not where it's written: read the call out loud.
- Longer for things used far away, short for a closure of one line.
- Booleans read as a yes/no statement: `isEmpty`, `hasChanges`, `showsTitle`.
- Functions that do something are verbs; values are nouns.
- No type in the name (`tripsArray`), no abbreviations that aren't common.
- Units, if the type doesn't say them: `timeoutSeconds`.

## Keep behaviour the same

Easy to change by accident:

- order of side effects, and when `didSet`, observers or animations run
- an early `return` that now skips cleanup or a save
- `&&` / `||` where the right side did something
- a computed property turned into a stored one (it no longer updates), or the reverse (it's recalculated each time)
- `async` steps: anything can change during an `await`
- errors that were shown and are now ignored, or the reverse
- text the user sees, accessibility labels, log messages other code reads

If you aren't sure that a change is safe, don't make it. Write it down as an idea.
