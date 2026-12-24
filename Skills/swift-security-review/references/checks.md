# What to check

Only what is easy to miss. Skip the parts that the scan shows the app doesn't have.

## Files from someone else

- **Name:** a file name from outside may be `../../x`, empty, `.`, very long, or start with a dot. Only its last path component may be used, and the check must be where the path is built, for reading, writing **and deleting**. An empty or all-dots path often means the root folder: deleting it deletes everything.
- **Size before reading.** `Data(contentsOf:)` loads everything; the size has to be checked first (`fileSize ?? 0` lets an unknown size through), also after unpacking.
- **Pictures:** a small file can hold 30,000 × 30,000 pixels, about 3.6 GB in memory. Decode with an ImageIO thumbnail limit, never `UIImage(data:)`, and reduce it before saving.
- **Content after decoding.** `Codable` checks types, not values. Look for: count of elements, year 9999, end before start, `NaN` and infinite numbers, latitude over 90, negative numbers, `Int` overflow in arithmetic (it crashes), unknown enum values, text of a million characters, a `version` higher than ours.
- `NSKeyedUnarchiver`: `requiresSecureCoding` must stay true and the class must be named.
- Deleting "the imported copy" must be limited to `Documents/Inbox`, or it deletes the user's own file.
- Copies left behind: the Inbox after a **failed** import, exports, caches after sharing ends. Does the clean-up look in the same folder that the export writes to?
- Every `startAccessingSecurityScopedResource` needs its stop.
- `UTType`/extension says nothing about the content.

## Links and QR codes

- Any web page or app can open a custom scheme (`myapp://`), and another app can register the same one. So: never a secret in it, and nothing that changes, sends or deletes without asking the user. Universal links are safer for login.
- Check scheme, host and path with `==` on `URLComponents`, never `contains` or `hasPrefix`.
- Repeated query items (`?id=1&id=2`): `Dictionary(uniqueKeysWithValues:)` crashes on them.
- Text from a link that is shown as if the app said it can be used to trick the user.
- An address from outside that goes into `openURL` or a web view needs a list of allowed schemes (`https`).

## iCloud and CloudKit

- `CKShare.publicPermission` should be `.none` for private data: `.readOnly` and `.readWrite` mean that **everyone with the link** gets in, also when it is forwarded. Check also what is put on the share itself (title, picture), because it is seen before joining.
- What a friend may do: who can invite others, who can delete for everyone, and is the owner check in the code or only in a hidden button?
- **A friend's record is outside data** like a file: every field, `CKAsset` size, file name, dates, numbers and reference to a parent. The other phone may have an older app, a broken one, or one that isn't yours. A field that is checked in the file import but not here is the classic gap.
- Zone and record names decide which object is changed. Compare the zone's **owner and database** with the known ones before applying a record or a deletion. Otherwise a friend can make a zone with the same name and take over or delete an object that isn't theirs.
- `stop sharing`, `remove person`, `leave`: does it reach the server, or only change the local copy when something is missing? Does an error reach the user?
- Sign-out **and** switching accounts must remove friends' data, the saved sync state and files waiting for upload.
- A friend with a changed app can delete any record, also the main one: is that treated like "the owner stopped sharing"?
- Things that friends shared with the user don't belong in the user's own backup or export: restored later, they would come back as the user's own, although the access was taken away.
- The backup and its settings belong to one iCloud account: what happens after switching to another?
- A participant keeps what they already downloaded: "stop sharing" can't take it back. The text in the app shouldn't promise it.
- A backup in iCloud Drive is outside data too when it is restored: paths and values can be damaged.

## On the device

- Photos carry the place and time they were taken. Re-encoding must not copy the original's properties, and a failed conversion must not fall back to the original.
- Passwords and tokens: Keychain, with `...ThisDeviceOnly` if they must not move, never `UserDefaults`, a plist or a file. Keychain entries stay after the app is deleted.
- Files are encrypted by iOS until the first unlock after a restart. That's enough for most apps; `.noFileProtection` never is. `.completeFileProtection` breaks work in the background. SQLite makes `-wal` and `-shm` files next to the store.
- A protected file can't be read on a locked phone: the code must tell "locked" from "missing", or it saves an empty state over the real one.
- What gets into backups, app groups, the shared temporary folder, the picture of the app in the app switcher, Spotlight, widgets on the lock screen, and the pasteboard (which goes to the user's other devices unless `.localOnly`).
- `Logger` hides text values by default. `privacy: .public` on names, places, file names, links, tokens or a whole error can give them away: file errors contain paths with file names. `print` and `NSLog` hide nothing.

## Network and login

- `NSAllowsArbitraryLoads` turns off protection for the whole app. Is there even one `http` address that needs it?
- A `URLSession` delegate that accepts every certificate, `.useCredential` without a check, a check that is switched off for DEBUG but reaches Release.
- Face ID that only returns true or false can be bypassed on a hacked phone. Real protection is a Keychain entry with `SecAccessControl`. Matters only if something valuable is behind it.
- Random values for security from `SecRandomCopyBytes` or CryptoKit; `Insecure.MD5` and `SHA1` only for things like cache names. AES-GCM: never the same nonce twice.
- A key inside the app is public, no matter how it is hidden. It must be limited on the server.

## Settings

- Permission texts, entitlements and background modes: is each one used in the code? Anything unused goes.
- Privacy manifest: required reason APIs, the data that is collected (also by packages), tracking. Compare with what the code really sends away.
- Packages: how many, from whom, fixed to a version? A secret that was ever committed stays in the git history: `git log -p -S'<name of the key>' --oneline`.
- Debug menus and launch arguments: inside `#if DEBUG`?

## Swift itself

- `!`, `try!`, `[index]`, `first!`, `Dictionary(uniqueKeysWithValues:)`, `Int(double)`, `a...b` with `a > b`, `+` and `*` on numbers: each crashes with the wrong value. On outside data this is a finding.
- `unowned`, `nonisolated(unsafe)`, `@unchecked Sendable` and unsafe pointers with outside data.
- `NSPredicate(format:)` with text put into the string instead of `%@`.
