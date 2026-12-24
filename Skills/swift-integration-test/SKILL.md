---
name: swift-integration-test
description: Write Swift tests where real parts work together - SwiftData saving, reopening and migrations, the network layer with a fake server, files and backups, StoreKit purchases with a local test store. Use for /swift-integration-test, or when the user asks to test the database, a migration, API calls, import and export, sync, in-app purchases or subscriptions. For one type alone use swift-unit-test; for tapping through the app use swift-ui-test.
argument-hint: "[flow, file or folder]"
---

# Swift integration tests

Goal: prove that the parts work **together**, using the real ones inside the app and fakes only at its outer edge (server, iCloud, App Store).

**Area:** $ARGUMENTS
If it's empty, look at the files changed in git and pick the flows that save, load or send data. Say which ones.

## Steps

1. Read `test-rules.md` and `swift-testing.md` in `~/.claude/skills/swift-unit-test/references/`.
2. Follow the flow through the code from start to end: what comes in, what is saved or sent, what comes out. Read the tests that exist for it. If it's already covered, say so and stop.
3. Choose the flows where a mistake **loses data or money**: migration, delete, restore, sync conflicts, purchase.
4. Write the tests with Swift Testing in the unit test target.
5. Run them, put mistakes in the code for the important ones (see the rules), then run the whole suite.

## SwiftData

- In memory for normal flows: `ModelConfiguration(schema: schema, isStoredInMemoryOnly: true, cloudKitDatabase: .none)`. **Always `cloudKitDatabase: .none`**, or an app with iCloud may try to sync the test store.
- **On disk** for "is it still there after a restart?" and for migrations: a folder with a `UUID` in `URL.temporaryDirectory`, removed in `defer`. Close the first container (end its scope) before opening the second.
- A new container for each test. Keep a reference to the container while you use its context; a context alone can crash.
- Read through a **new** `ModelContext` after `save()`. The first context would show objects that were never saved.
- **Migration:** write a store with the old `VersionedSchema`, open it with the current schema and migration plan, and check the data field by field, relationships too. Never change an old schema to make a test pass, because it describes data on real phones.
- Check the delete rules: delete the parent, then count the children.

## Network

- Fake the server, not your code: a `URLProtocol` in `URLSessionConfiguration.ephemeral`, so that building the request, decoding and error handling all run for real. A handler in a `static` variable is shared by all tests: put it in one `.serialized` suite, or choose the answer by URL.
- Check the request too: address, method, headers, body.
- Answers: good, empty list, 401, 500, broken JSON, no connection, timeout. Use a real answer saved as a file, without keys or personal data.

## StoreKit

Needs a `.storekit` configuration file. If the project has none, say so and ask before adding one.

```swift
@Suite(.serialized) struct PurchaseTests {
    @Test func buyingPro_unlocksExport() async throws {
        let session = try SKTestSession(configurationFileNamed: "Store")
        session.resetToDefaultState()
        session.clearTransactions()
        session.disableDialogs = true
        _ = try await session.buyProduct(identifier: "pro")
        …
    }
}
```

- There is only **one** test store for all sessions, so all StoreKit tests belong in one `.serialized` suite.
- Also test: refund (`refundTransaction`), expired (`expireSubscription`), waiting for a parent (`askToBuyEnabled`), an error (`setSimulatedError(_:forAPI:)`), and that a purchase is still there after a restart.

## iCloud and sync

No test talks to real iCloud. Test your own part: turn records into models and back, apply the same change twice, apply changes in the wrong order, and settle a conflict. List what only a test with two real devices can prove.

Finish with the report from `test-rules.md`.
