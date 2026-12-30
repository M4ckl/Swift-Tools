# The files

Everything is in `docs/app-diagrams/`. You write only `source/`: `app.json` and one `<id>.json` for each diagram. The script makes `index.html`, `README.md`, one `.md` for each diagram, `source/state.json` and `source/before.json`. Never edit those.

## app.json

```json
{
  "name": "Trips",
  "about": "What the app does and for whom, in one or two sentences.",
  "platform": "iPhone, SwiftUI and SwiftData",
  "order": ["overview", "screens", "data", "logic", "save-a-trip"],
  "words": [["Step", "One city of a trip"]],
  "leftOut": [["DashedBorder", "a drawing, not a screen"], ["*Preview", "only for Xcode"]],
  "changes": "After an update: what is different, in two or three sentences for the user."
}
```

`leftOut`: names from the scan that you leave out on purpose. `*` stands for any letters. `words`: the app's own words that a new reader can't guess, 8 at most.

## A diagram

```json
{
  "id": "screens",
  "section": "Screens",
  "kind": "flow",
  "direction": "LR",
  "title": "Screens",
  "question": "Where can I go from each screen?",
  "groups": [{"id": "map", "name": "Map tab"}],
  "nodes": [
    {"id": "tripList", "name": "My Trips", "type": "screen", "group": "map",
     "note": "All trips that aren't over",
     "more": "TripsListView. Sorted by date; a finished trip moves to Albums.",
     "opens": "save-a-trip",
     "proof": ["App/Trips/TripsListView.swift :: struct TripsListView: View"]}
  ],
  "links": [
    {"from": "tripList", "to": "trip", "label": "taps a trip",
     "proof": ["App/Trips/TripsListView.swift :: .navigationDestination(for: Trip.self)"]}
  ],
  "story": ["For a flow with an order: the steps in words, one sentence each."],
  "rules": [{"text": "A trip in Albums can only be looked at or deleted.", "proof": ["App/Trip/TripView.swift :: if !trip.isArchived {"]}],
  "try": ["Hold a trip in My Trips: a menu with Change Dates and Delete opens."]
}
```

- `id`: letters, digits and `_` for a box; the file name (small letters and `-`) for a diagram. **Keep an id forever**: "What changed" compares by id.
- `section`: `Start` (only the overview), `Screens`, `Data`, `Logic` (who uses whom) or `How it works`. The menu of the page follows it.
- `rules`: 2 to 5 things that a picture can't show and that surprise people: limits, numbers, what is deleted with what, what doesn't happen. One sentence each, with a proof.
- `try`: 1 to 3 things the reader can do in the app to check the diagram, and what they should see. Nothing that deletes their data or costs money.
- `name`: what the user of the app calls it, 34 letters at most. The name in the code belongs in `more`.
- `note`: what it does, in a few words. `more`: one to three sentences, shown after a tap. `opens`: another diagram that shows the inside. `picture`: a path to a screenshot, from `docs/app-diagrams/`, only if the project has one.
- `proof`: `file :: text`. The text must be in the file word for word (spaces and line breaks don't matter) and long enough to be the only place. Take the line that *makes it true*: for an arrow the line that opens the screen or makes the call, not an import.
- `unsure`: in place of `proof`, why you couldn't prove it. It is drawn dashed.

| `kind` | For | Boxes, good / most | `type` of a box |
|---|---|---|---|
| `flow` | parts, screens, steps | 18 / 26 | `screen` `sheet` `logic` `store` `outside` `person` `start` `end` `decision` `step` |
| `states` | the states of one thing | 12 / 16 | `start` `end` `state` |
| `sequence` | who calls whom, in order | 7 / 9, up to 24 messages | `person` `screen` `logic` `store` `outside` |
| `data` | saved data and how it belongs together | 12 / 16 | `model` for what is saved on the device, `outside` for what a server keeps |

- `sequence`: `links` are the messages in their order. `"reply": true` for an answer. `"case": "No internet"` on neighbouring messages puts them in a frame with that name.
- `data`: a box has `"fields": [["startDate", "Date", "first day"]]`, the third part is optional. The type as in the code. `"code": "Trip"` if `name` is another word. An arrow has `"card"`: `one-one`, `one-maybe`, `one-many` or `many-many`, and `"fields": ["steps", "trip"]`, the fields that make this connection: those needn't be in the box. Leave it out if no field makes the connection. A database that isn't in the code (only on a server) isn't drawn; the answers of a server can be, with `"partly": "why"`.
- `direction`: `LR` or `TB`. Wide and flat is easier to read on a screen than tall; try the other one if the picture is long and thin. A `flow` with many questions is mostly better with `TB`, screens and logic with `LR`.
