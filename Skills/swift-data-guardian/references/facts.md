# How SwiftData treats saved data

**Tested** means: tried with small stores on disk, macOS 27.3 with Xcode 27.3, 2026-12-29. iOS or another version can differ, so prove a serious finding in the project itself.

## Versions

| Change | What happens to an existing store | |
|---|---|---|
| New version with a new property that has a default, and a lightweight step | Opens, rows and relations stay | Tested. Some articles say it crashes with "Duplicate version checksums"; it didn't |
| Two versions with the same content in the plan | Opened here, but others report the "Duplicate version checksums" crash | Tested, reports differ |
| A released version edited, and the container has a plan | **Doesn't open:** `unknownDataStoreSchema`, in the log "unknown model version" | Tested |
| The same edit, without a plan | Opens. So it "works" until the first plan is added | Tested |
| Renamed without `originalName` | Opens, **old values are gone**, no error (new property with a default) | Tested |
| Renamed with `@Attribute(originalName:)` | Values stay | Tested |
| `.unique` added while values repeat | **Doesn't open:** "UNIQUE constraint failed" | Tested |
| A model missing in the newest version, no relation to it | Opens, **its whole table is gone**, no error | Tested |
| First version doesn't match what was really released without versions | "unknown model version" | Reported by several developers |

- A default in `init` isn't a default for old rows; the property itself needs it.
- In a custom step, `willMigrate` sees only the old classes and `didMigrate` only the new ones. Both must save and let errors through. To carry a value over a type change, use a version in between with both fields.
- Removing repeated rows before `.unique` deletes user data: first move what belongs to them (relations, files) to the row that stays.

## Saving and deleting

- Cascade delete also worked with autosave off (tested), although an article from 2024 says otherwise.
- A hand-made `ModelContext` had `autosaveEnabled == true` in the test, but a row that wasn't saved was still gone after reopening. Important changes need `try save()` at once.
- Without a delete rule the children stay behind (`.nullify`). Give both the rule and the inverse.

## Files of a store

- A store is more than one file: `X.store`, `X.store-wal` (the latest changes), `X.store-shm`, and the hidden folder `.X_SUPPORT` with `.externalStorage` data. Move or copy all or none, while no container is open.
- A migration that is stopped halfway, or fails: keep a copy from before, or at least never delete the original.

## Backup and own formats

- A new field is optional or has a default when read, and the reader knows that "missing" means "made by an older version".
- An unknown enum value: keep the record and the raw value if possible. Not a failure of the whole file, and not a silent default that is then saved over the original.
- An older app must refuse a newer format before it writes, not only before it reads.
- A restore is complete only if every row *and* every file came through. Compare ids, relations and files.

## CloudKit (only if the store syncs)

`cloudKitDatabase` is `.automatic` by default: with the CloudKit entitlement the store syncs, even if no code says so. Only `.none` or no entitlement rules it out.

- Not allowed: `.unique`, relations that aren't optional, delete rule `.deny`. Attributes are optional or have a default. Every relation has an inverse.
- After the schema is in production: only add. Never delete, rename or change a type.
- The production schema must be deployed before the release, or new data stays on the device.
- Developers report custom steps that crash or never run with CloudKit. Not tested here: prove it.
