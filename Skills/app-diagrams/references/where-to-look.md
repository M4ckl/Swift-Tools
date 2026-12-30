# Where to look

The scan reads names with patterns: it misses what is built while the app runs, and it can list too much. Check in the code before you draw.

| | Swift | Flutter | Kotlin | React Native |
|---|---|---|---|---|
| Start | `@main`, `App`, `AppDelegate` | `main.dart`, `runApp` | `Application`, the `MAIN` activity | `App.tsx`, `index.js` |
| Moving between screens | `navigationDestination`, `NavigationLink`, `.sheet`, `.fullScreenCover`, `TabView`, a router object, `pushViewController` | the router file (`GoRoute`, `AutoRoute`, guards), `push`, `pushNamed`, `showModalBottomSheet`, `showDialog` | `NavHost`, `composable(`, `navigate(`, the nav graph XML, `startActivity` | `createStackNavigator`, `<Stack.Screen>`, `navigate(`, the `app/` folder of Expo Router |
| From outside | `onOpenURL`, `NSUserActivity`, widgets, App Intents, notifications | `app_links`, the router's deep links, notifications | intent filters, `deepLinks`, notifications | `linking`, notifications |
| Logic | `@Observable`, `ObservableObject`, view models, reducers | cubits, blocs, notifiers, controllers | `ViewModel`, use cases | stores, slices, hooks, contexts |
| Put together | a container, `.environment(`, `init` | `get_it`, `BlocProvider`, `ProviderScope` | Hilt or Koin modules | providers |
| Saved data | `@Model`, Core Data, files, `UserDefaults`, Keychain, iCloud | Drift, Hive, Isar, sqflite, shared preferences, secure storage | Room, DataStore, files | AsyncStorage, MMKV, WatermelonDB, SQLite |
| Server | `URLSession`, an API client | `dio`, `http`, retrofit | Retrofit, Ktor | `fetch`, axios, React Query |

Easy to miss:
- A sheet that opens on the root of the app, set by a router or a flag somewhere else.
- A screen with two ways in, and what is different then: read-only, another button.
- A guard in the router: signed out leads to another screen.
- What runs without a tap: at the start, when the app comes back, after a save, at midnight.
- The type in the code and the saved type can differ (`kindRaw: String`). Draw the saved one.
- Old versions of a database in the code (`SchemaV1`): only the newest is drawn.
