#!/usr/bin/env python3
"""Diagrams of an app that are checked against its code. Run it in the project's folder.

  diagrams.py scan            what the app has: screens, saved data, logic, outside services, with file and line
  diagrams.py begin           start: what changed in the code since the last build, and which diagrams that touches
  diagrams.py check           proofs, names, sizes, and what no diagram shows
  diagrams.py build           writes index.html and one .md for each diagram, and remembers the code as it is now
  diagrams.py view [id ...]   pictures of the diagrams in a temporary folder, to look at them

  --dir docs/app-diagrams     the folder of the diagrams, in the project
"""
import datetime, fnmatch, hashlib, html, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
CODE = (".swift", ".dart", ".kt", ".kts", ".java", ".ts", ".tsx", ".js", ".jsx", ".m", ".mm", ".sq", ".prisma")
SKIP = re.compile(r"(^|/)(\.?build|DerivedData|Pods|Carthage|node_modules|vendor|\.dart_tool|\.git|\.gradle|dist|coverage|Preview Content)/|"
                  r"(^|/)(\w*Tests|tests?|androidTest|__tests__|integration_test|UITests)/|"
                  r"\.(g|freezed|gr|mocks|config|gen)\.dart$|\.(test|spec|min|d)\.\w+$|(^|/)generated/", re.I)
SECTIONS = ("Start", "Screens", "Data", "Logic", "How it works")
KINDS = ("flow", "sequence", "states", "data")
TYPES = {  # type: (words in the legend, fill, border)
    "screen": ("Screen", "#DCEBFF", "#3B78C4"), "sheet": ("Sheet or dialog", "#EEF5FF", "#3B78C4"),
    "logic": ("Logic", "#FFF0C9", "#B98A1D"), "store": ("Saved on the device", "#D9F2DE", "#3E9152"),
    "outside": ("Outside the app", "#E9E9EC", "#77777F"), "person": ("Person", "#F0E4FF", "#8157B5"),
    "start": ("Start", "#33333A", "#33333A"), "end": ("End", "#33333A", "#33333A"),
    "decision": ("Question", "#FFF7E3", "#B98A1D"), "step": ("Step", "#FFFFFF", "#77777F"),
    "state": ("State", "#FFF0C9", "#B98A1D"), "model": ("Saved data", "#D9F2DE", "#3E9152"),
}
LIMITS = {"flow": (18, 26), "sequence": (7, 9), "states": (12, 16), "data": (12, 16)}  # good, most
CARDS = {"one-one": "||--||", "one-maybe": "||--o|", "one-many": "||--o{", "many-many": "}o--o{"}


# ---------- The project ----------

def files():
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")
    except Exception:
        out = [os.path.relpath(os.path.join(d, f), ".") for d, _, fs in os.walk(".") for f in fs]
    shell = re.compile(r"^(android|ios|macos|windows|linux|web)/") if os.path.exists("pubspec.yaml") else re.compile(r"^(android|ios)/") if os.path.exists("package.json") else None
    out = [p for p in out if not (shell and shell.match(p))]  # The native shell of a Flutter or React Native app.
    keep = [p for p in out if p and (p.endswith(CODE) or ".xcdatamodel" in p) and not SKIP.search(p) and os.path.isfile(p)]
    return sorted(set(keep))


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""


def without_comments(text):
    text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group()), text, flags=re.S)
    return re.sub(r"(?m)(^|\s)//.*$", lambda m: m.group(1), text)


def block(text, start):
    """The text between the braces that open after `start`."""
    i = text.find("{", start)
    if i < 0: return ""
    depth = 0
    for j in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        if depth == 0: return text[i + 1:j]
    return text[i + 1:]


def top_level(body):
    """Only the lines of a type itself, without the insides of its functions."""
    out, depth = [], 0
    for line in body.split("\n"):
        if depth == 0: out.append(line)
        depth = max(depth + line.count("{") - line.count("}"), 0)
    return out


def swift_fields(body):
    fields, note = [], ""
    for line in top_level(body):
        s = line.strip()
        if re.fullmatch(r"@\w+(\(.*\))?", s): note += s; continue
        m = re.match(r"(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:public|internal|private|fileprivate|private\(set\)|final)\s+)*(?:var|let)\s+(\w+)\s*(?::\s*([^={]+))?(.*)", s)
        if m and "static" not in s and "@Transient" not in s + note and not (m.group(3).startswith("{") and "didSet" not in m.group(3) and "willSet" not in m.group(3)):
            fields.append([m.group(1), (m.group(2) or "").strip() or "?"])
        note = ""
    return fields


SCREEN = r"(?:Screen|Page|View|Sheet|Dialog|Form|Wizard|Tab)"
LOGIC = r"(?:ViewModel|Cubit|Bloc|Notifier|Controller|Repository|Service|Store|Manager|Client|Provider|Interactor|UseCase|Presenter|Router|Container|Coordinator|Editor|Api)"
RULES = [  # (what, files, pattern: group 1 is the name)
    ("screen", ".swift", r"\bstruct\s+(\w+)\s*(?:<[^>]*>)?\s*:\s*(?:[\w, ]*,\s*)?View\b"),
    ("screen", ".swift", r"\bclass\s+(\w+ViewController)\s*:"),
    ("model", ".swift", r"@Model\s+(?:(?:public|final|nonisolated)\s+)*class\s+(\w+)"),
    ("logic", ".swift", r"\b(?:class|actor)\s+(\w*" + LOGIC + r")\b"),
    ("screen", ".dart", r"\bclass\s+(\w+" + SCREEN + r")\s+extends\s+(?:Stateless|Stateful|Hook|Consumer|HookConsumer|ConsumerStateful)Widget\b"),
    ("model", ".dart", r"\bclass\s+(\w+)\s+extends\s+Table\b"),
    ("model", ".dart", r"@(?:HiveType|collection|Collection|entity|Entity)\b[^\n]*\s+(?:abstract\s+)?class\s+(\w+)"),
    ("logic", ".dart", r"\bclass\s+(\w*" + LOGIC + r")\b(?!\s+extends\s+\w*Widget)"),
    ("server data", ".dart", r"\bfactory\s+(\w+)\.fromJson\b"),
    ("screen", ".kt", r"@Composable\s+(?:(?:internal|public|private)\s+)?fun\s+(\w+(?:Screen|Page|Sheet|Dialog))\s*\("),
    ("screen", ".kt .java", r"\bclass\s+(\w+(?:Activity|Fragment))\b"),
    ("model", ".kt .java", r"@Entity(?:\([^)]*\))?\s*(?:public\s+)?(?:data\s+)?class\s+(\w+)"),
    ("logic", ".kt .java", r"\b(?:class|interface|object)\s+(\w*" + LOGIC + r")\b"),
    ("screen", ".tsx .jsx .js .ts", r"\.Screen\b[^>]*?\bname=\{?[\"'](\w[^\"']*)[\"']"),
    ("screen", ".tsx .jsx .js", r"\b(?:function|const)\s+(\w+Screen)\b"),
    ("model", ".ts .js .tsx", r"\btableSchema\(\{\s*name:\s*[\"'](\w+)"),
    ("model", ".prisma", r"(?m)^model\s+(\w+)"),
    ("logic", ".ts .js .tsx", r"\b(?:class|const|function)\s+(\w*(?:Service|Store|Repository|Client|Slice|Api))\b"),
    ("model", " ".join(CODE), r"CREATE TABLE\s+(?:IF NOT EXISTS\s+)?[\"'`]?(\w+)"),
    ("request", ".dart .kt .java .ts .tsx .js", r"(?:@(?:GET|POST|PUT|PATCH|DELETE)\(|\.(?:get|post|put|patch|delete|request)(?:<[^()]*>)?\(\s*)[\"'`](/?[\w$\{][^\"'`\s]*)[\"'`]"),
    ("address", " ".join(CODE), r"[\"'`]https?://([\w.-]+\.[a-z]{2,})"),
]
SYSTEM = {  # an import that means: the app works with something outside it
    "swift": {"MapKit": "Apple Maps", "CloudKit": "iCloud", "StoreKit": "App Store purchases", "PhotosUI": "Photos", "Photos": "Photos", "UserNotifications": "Notifications",
              "EventKit": "Calendar", "WeatherKit": "Weather", "HealthKit": "Health", "AuthenticationServices": "Sign in", "WidgetKit": "Widgets", "AVFoundation": "Camera, sound or video", "Contacts": "Contacts", "MessageUI": "Messages and Mail"},
    "dart": {"dio": "a server", "http": "a server", "firebase_analytics": "Firebase Analytics", "firebase_messaging": "Push notifications", "firebase_auth": "Firebase sign in", "cloud_firestore": "Firestore", "google_sign_in": "Google sign in",
             "mapbox_maps_flutter": "Mapbox", "google_maps_flutter": "Google Maps", "geolocator": "Location", "camera": "Camera", "image_picker": "Photos", "flutter_secure_storage": "Secure storage", "shared_preferences": "Settings on the device",
             "app_links": "Links that open the app", "in_app_purchase": "Purchases", "sentry_flutter": "Sentry", "supabase_flutter": "Supabase", "sqflite": "SQLite", "hive": "Hive", "drift": "Drift", "isar": "Isar"},
    "kt": {"retrofit2": "a server", "com.google.firebase": "Firebase", "com.google.android.gms.maps": "Google Maps", "androidx.room": "Room", "androidx.datastore": "Settings on the device", "io.ktor": "a server"},
    "ts": {"axios": "a server", "@react-native-async-storage/async-storage": "Settings on the device", "react-native-maps": "Maps", "@react-native-firebase": "Firebase", "expo-camera": "Camera", "expo-location": "Location", "expo-notifications": "Notifications"},
}


def version(path): return [int(n) for n in re.findall(r"V(\d+)", path)] or [10 ** 6]


OPENS = re.compile(r"\.(?:sheet|fullScreenCover|popover|navigationDestination|inspector)\s*[({]|\bNavigationLink\s*[({]|\bTab\s*[({]|\.tabItem\b|\.pushViewController\(|\.present\(")


def swift_screens(found, texts):
    """In SwiftUI every small part is a View. A screen is one that is opened, or that is named and built like a screen."""
    opened = set()
    for text in texts.values():
        for m in OPENS.finditer(text): opened.update(re.findall(r"\b([A-Z]\w+)\s*[({]", text[m.start():m.start() + 500].split("\n\n")[0]))
    def is_screen(name, path):
        own = os.path.splitext(os.path.basename(path))[0] == name
        return name in opened and (own or re.search(r"(View|Page|Screen|Sheet|Editor)$", name)) or re.search(r"(Page|Screen|Sheet|ViewController)$", name) and own or name.endswith("View") and own and re.search(r"navigationTitle|\.toolbar\b|NavigationStack", texts[path])
    return [r for r in found if r[0] != "screen" or not r[2].endswith(".swift") or is_screen(r[1], r[2])]


def scan():
    """[what, name, file, line, fields]"""
    found, seen, swift = [], {}, {}

    def add(what, name, path, line, fields=None):
        row, old = [what, name, path, line, fields or []], seen.get((what, name))
        if old is None: seen[(what, name)] = row; found.append(row)
        elif what == "model" and version(path) > version(old[2]): old[:] = row  # The newest version of the database counts.

    for path in files():
        text = read(path)
        ext = os.path.splitext(path)[1]
        if ".xcdatamodel" in path:
            for m in re.finditer(r'<entity name="(\w+)".*?</entity>', text, re.S):
                add("model", m.group(1), path, text.count("\n", 0, m.start()) + 1, [list(a) for a in re.findall(r'<attribute name="(\w+)"[^>]*attributeType="([^"]+)"', m.group())] + [list(r) for r in re.findall(r'<relationship name="(\w+)"[^>]*destinationEntity="(\w+)"', m.group())])
            continue
        plain = without_comments(text)
        if ext == ".swift": swift[path] = plain
        for what, exts, pattern in RULES:
            if ext not in exts.split(): continue
            for m in re.finditer(pattern, plain):
                name, line = m.group(1), plain.count("\n", 0, m.start()) + 1
                if what == "screen" and re.search(r"Preview|^_|Placeholder", name): continue
                if what == "address" and re.search(r"(^|\.)(example|w3|schema|apple)\.(com|org)$|localhost", name): continue
                add(what, name, path, line, swift_fields(block(plain, m.end())) if what == "model" and ext == ".swift" else None)
        family = {".swift": "swift", ".dart": "dart", ".kt": "kt", ".java": "kt"}.get(ext, "ts")
        for key, name in SYSTEM[family].items():
            m = re.search({"swift": rf"(?m)^import {key}\b", "dart": rf"import 'package:{key}/", "kt": rf"(?m)^import {re.escape(key)}\b", "ts": rf"from ['\"]{re.escape(key)}"}[family], text)
            if m: add("outside", name, path, text.count("\n", 0, m.start()) + 1)
        for pattern, name in ((r"\bUserDefaults\b|@AppStorage", "Settings on the device"), (r"\bSecItemAdd\b", "Keychain"), (r"\bCLLocationManager\b|CLLocationUpdate", "Location"), (r"ubiquityIdentityToken|url\(forUbiquityContainerIdentifier", "iCloud")):
            m = ext == ".swift" and re.search(pattern, plain)
            if m: add("outside", name, path, plain.count("\n", 0, m.start()) + 1)
    return swift_screens(found, swift)


def show_scan(found, most=70):
    for what in ("screen", "model", "logic", "outside", "address", "request", "server data"):
        rows = [r for r in found if r[0] == what]
        if not rows: continue
        print(f"\n{what.upper()} ({len(rows)})")
        for _, name, path, line, fields in rows[:most]:
            print(f"  {name}  {path}:{line}" + (("\n      " + ", ".join(f"{n}: {t}" for n, t in fields)) if fields else ""))
        if len(rows) > most: print(f"  … {len(rows) - most} more: scan {what}")


# ---------- The diagrams ----------

class Folder:
    def __init__(self, path):
        self.path, self.source = path, os.path.join(path, "source")
        self.app, self.diagrams, self.broken = {}, [], []
        if not os.path.isdir(self.source): return
        for name in sorted(os.listdir(self.source)):
            if not name.endswith(".json") or name in ("state.json", "before.json"): continue
            try: data = json.loads(read(os.path.join(self.source, name)))
            except ValueError as e: self.broken.append(f"{name}: not valid JSON: {e}"); continue
            if name == "app.json": self.app = data
            else:
                if data.get("id") != name[:-5]: self.broken.append(f'{name}: its "id" must be "{name[:-5]}"')
                self.diagrams.append(data)
        order = self.app.get("order", [])
        self.diagrams.sort(key=lambda d: (SECTIONS.index(d["section"]) if d.get("section") in SECTIONS else 9, order.index(d.get("id")) if d.get("id") in order else 99, d.get("id", "")))

    def load(self, name):
        p = os.path.join(self.source, name)
        return json.loads(read(p)) if os.path.exists(p) else {}

    def save(self, name, data):
        os.makedirs(self.source, exist_ok=True)
        with open(os.path.join(self.source, name), "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=1)


def proofs(item):
    p = item.get("proof", [])
    return [p] if isinstance(p, str) else p


_flat = {}

def find(proof):
    """(file, line) of "file :: text", or the reason why it isn't there. Spaces and line breaks don't matter."""
    path, sep, text = proof.partition("::")
    path, text = path.strip(), re.sub(r"\s+", "", text)
    if not sep or len(text) < 5: return 'write it as "file :: text from this file"'
    if not os.path.isfile(path): return f"no file {path}"
    if path not in _flat:
        chars, lines, n = [], [], 1
        for c in read(path):
            if c == "\n": n += 1
            if not c.isspace(): chars.append(c); lines.append(n)
        _flat[path] = ("".join(chars), lines)
    flat, lines = _flat[path]
    i = flat.find(text)
    return (path, lines[i]) if i >= 0 else f"this text isn't in {path}: {proof.partition('::')[2].strip()[:70]}"


def piece(proof):
    """A short number for the code that a proof points to: the whole type or function that begins there, else its line."""
    at = find(proof)
    if isinstance(at, str): return ""
    lines = without_comments(read(at[0])).split("\n")[at[1] - 1:]
    first = "\n".join(lines[:4])
    text = lines[0] + block("\n".join(lines), 0) if "{" in lines[0] or "{" in first and re.search(r"\b(class|struct|enum|actor|extension|func|fun|interface|object|init|function|Future|Widget|void)\b", lines[0]) else lines[0]
    return hashlib.sha1(re.sub(r"\s+", " ", text).encode()).hexdigest()[:10]


def pieces(diagrams): return {p: piece(p) for d in diagrams for _, x in items(d) for p in proofs(x)}


def items(d):
    for n in d.get("nodes", []): yield f'"{n.get("name", n.get("id"))}"', n
    for l in d.get("links", []): yield f'arrow {l.get("from")} → {l.get("to")} "{l.get("label", "")}"', l
    for x in d.get("rules", []): yield f'rule "{x.get("text", "")}"', x


def names_of(kind_list, d): return [n for n in d.get("nodes", []) if n.get("type") in kind_list]


def check(folder, found, quiet=False):
    wrong, better = list(folder.broken), []
    if not folder.diagrams: wrong.append(f"no diagrams in {folder.source}")
    if not folder.app.get("about"): wrong.append('app.json: "about" is missing')
    ids = {d.get("id") for d in folder.diagrams}
    for i in folder.app.get("order", []):
        if i not in ids: wrong.append(f'app.json: "order" has "{i}", but there is no such diagram')
    sure, total, twice, notes = 0, 0, [], []
    for d in folder.diagrams:
        at, kind = d.get("id", "?"), d.get("kind")
        if kind not in KINDS: wrong.append(f'{at}: "kind" must be one of {", ".join(KINDS)}'); continue
        if d.get("section") not in SECTIONS: wrong.append(f'{at}: "section" must be one of {", ".join(SECTIONS)}')
        if not d.get("try") and d.get("section") != "Start": better.append(f'{at}: nothing in "try": what can the reader tap to check this diagram?')
        for key in ("title", "question"):
            if not d.get(key): wrong.append(f'{at}: "{key}" is missing')
        nodes = {}
        for n in d.get("nodes", []):
            i = n.get("id", "")
            if not re.fullmatch(r"[A-Za-z]\w*", i): wrong.append(f'{at}: "{i}" isn\'t a good id: only letters, digits and _')
            if i in nodes: wrong.append(f'{at}: two boxes have the id "{i}"')
            nodes[i] = n
            if n.get("type") not in TYPES: wrong.append(f'{at}: "{i}": "type" must be one of {", ".join(TYPES)}')
            if not n.get("name") and n.get("type") not in ("start", "end"): wrong.append(f'{at}: "{i}" has no name')
            if len(n.get("name", "")) > 34: better.append(f'{at}: the name "{n["name"]}" is long (34 letters at most)')
            if len(n.get("note", "")) > 80: better.append(f'{at}: the note of "{n.get("name")}" is long (80 letters at most): the rest belongs in "more"')
            if n.get("opens") and n["opens"] not in ids: wrong.append(f'{at}: "{i}" opens "{n["opens"]}", but there is no such diagram')
            if n.get("group") and n["group"] not in {g.get("id") for g in d.get("groups", [])}: wrong.append(f'{at}: "{i}" is in the group "{n["group"]}", which isn\'t in "groups"')
        used = set()
        for l in d.get("links", []):
            for end in ("from", "to"):
                if l.get(end) not in nodes: wrong.append(f'{at}: an arrow goes {end} "{l.get(end)}", but there is no such box')
                used.add(l.get(end))
            if not l.get("label"): (better if kind != "data" else wrong).append(f'{at}: the arrow {l.get("from")} → {l.get("to")} has no words')
            if len(l.get("label", "")) > 44: better.append(f'{at}: the words "{l["label"]}" are long (44 letters at most)')
            if kind == "data" and l.get("card") not in CARDS: wrong.append(f'{at}: arrow {l.get("from")} → {l.get("to")}: "card" must be one of {", ".join(CARDS)}')
        for i, n in nodes.items():
            if i not in used and len(nodes) > 1 and kind != "data": better.append(f'{at}: nothing leads to or from "{n.get("name")}"')
        good, most = LIMITS[kind]
        if len(nodes) > most: wrong.append(f"{at}: {len(nodes)} boxes. More than {most} can't be read: split it into two diagrams")
        elif len(nodes) > good: better.append(f"{at}: {len(nodes)} boxes are many. {good} are easier to read")
        if kind == "sequence" and len(d.get("links", [])) > 24: wrong.append(f"{at}: more than 24 messages: split it")
        for what, x in items(d):
            if x.get("type") in ("start", "end", "person", "decision"): continue
            total += 1
            if x.get("unsure"): continue
            if not proofs(x): wrong.append(f'{at}: {what} has no "proof" (or say why in "unsure")'); continue
            bad = [r for r in map(find, proofs(x)) if isinstance(r, str)]
            if bad: wrong.extend(f"{at}: {what}: {b}" for b in bad)
            else:
                sure += 1
                for p in proofs(x):
                    path, _, words = p.partition("::")
                    if path.strip().endswith(CODE) and re.sub(r"\s+", "", words) not in re.sub(r"\s+", "", without_comments(read(path.strip()))): notes.append(f"{at}: {what}")
                    if _flat[p.partition("::")[0].strip()][0].count(re.sub(r"\s+", "", p.partition("::")[2])) > 1: twice.append(f"{at}: {what}: {p.partition('::')[2].strip()[:60]}")
        if kind == "data":
            real = {r[1]: r[4] for r in found if r[0] == "model" and r[4]}
            for n in d.get("nodes", []):
                key = next((k for k in (n.get("name"), n.get("code")) if k in real), None)
                if not key or n.get("partly"): continue
                drawn, there = {f[0] for f in n.get("fields", [])}, {f[0] for f in real[key]}
                linked = {w for l in d.get("links", []) for w in l.get("fields", [])}
                for f in sorted(there - drawn - linked): wrong.append(f'{at}: "{key}" has a field "{f}" that isn\'t shown')
                for f in sorted(drawn - there): wrong.append(f'{at}: "{key}" has no field "{f}" in the code')
    if notes: better.append(f"{len(notes)} proofs are only a comment. Take the line of code: " + "; ".join(notes[:12]))
    if twice: better.append(f"{len(twice)} proofs are in their file more than once; the first place counts. Is it the right one? " + "; ".join(twice[:12]))
    text = " ".join([json.dumps(d, ensure_ascii=False) for d in folder.diagrams])
    left = [str(x[0]) for x in folder.app.get("leftOut", [])]
    missing = {}
    for what, name, path, line, _ in found:
        if what not in ("screen", "model", "outside", "address", "logic") or name == "a server": continue
        if re.search(rf"\b{re.escape(name)}\b", text) or any(fnmatch.fnmatch(name, p) for p in left): continue
        missing.setdefault(what, []).append(f"{name} ({path}:{line})")
    if not quiet:
        for title, rows in (("WRONG, must be fixed", wrong), ("BETTER, if it helps the reader", better)):
            if rows: print(f"\n{title} ({len(rows)})"); [print("  " + r) for r in rows[:60]]
        for what, rows in missing.items():
            print(f"\nIN NO DIAGRAM: {what} ({len(rows)})"); [print("  " + r) for r in rows[:40]]
            if len(rows) > 40: print(f"  … {len(rows) - 40} more")
        print(f"\n{sure} of {total} boxes, arrows and rules are proved by the code. {'NOT READY' if wrong else 'OK'}")
    return wrong, missing, sure, total


# ---------- What changed ----------

def key_of(l, seen):
    k = (l.get("from"), l.get("to"), l.get("label"))
    seen[k] = seen.get(k, 0) + 1
    return k + (seen[k],)


def compare(old, new, touched):
    """Marks for the boxes and arrows of `new`, with the removed ones of `old`. "code": looks the same, but its code changed."""
    marks, words = {}, []
    o, n = {x["id"]: x for x in old.get("nodes", [])}, {x["id"]: x for x in new.get("nodes", [])}
    for i, x in n.items():
        if i not in o: marks[i] = ("added", []); continue
        what = []
        for k, label in (("name", "name"), ("note", "words"), ("type", "kind"), ("group", "place")):
            if o[i].get(k) != x.get(k): what.append(f"{label}: “{o[i].get(k) or '–'}” → “{x.get(k) or '–'}”")
        a, b = {f[0]: f for f in o[i].get("fields", [])}, {f[0]: f for f in x.get("fields", [])}
        what += [f"new field {f}" for f in b if f not in a] + [f"field {f} is gone" for f in a if f not in b]
        what += [f"field {f}: {a[f][1]} → {b[f][1]}" for f in b if f in a and a[f][1:2] != b[f][1:2]]
        if what: marks[i] = ("changed", what)
        elif any(p in touched for p in proofs(x)): marks[i] = ("code", [])
    gone = [x for i, x in o.items() if i not in n]
    s1, s2 = {}, {}
    ol, nl = [(key_of(l, s1), l) for l in old.get("links", [])], [(key_of(l, s2), l) for l in new.get("links", [])]
    ok, nk = {k for k, _ in ol}, {k for k, _ in nl}
    new_links, old_links = [k for k, _ in nl if k not in ok], [l for k, l in ol if k not in nk]
    return {"nodes": marks, "gone": gone, "newLinks": new_links, "goneLinks": old_links}


def is_changed(c): return any(m[0] != "code" for m in c["nodes"].values()) or c["gone"] or c["newLinks"] or c["goneLinks"]


# ---------- Mermaid ----------

def esc(text): return re.sub(r'[#"<>;&`{}|\\]', lambda m: f"#{ord(m.group())};", str(text)).replace("\n", " ")


def wrap(text, width=30):
    rows, row = [], ""
    for word in str(text).split():
        if row and len(row) + len(word) + 1 > width: rows.append(row); row = word
        else: row = f"{row} {word}".strip()
    return "<br>".join(esc(r) for r in rows + [row] if r)


STYLE = {"added": "stroke:#1E9E4A,stroke-width:4px", "changed": "stroke:#E08A00,stroke-width:4px", "removed": "stroke:#D33A2C,stroke-width:3px,stroke-dasharray:6 4,color:#8C8C8C"}
WORD = {"added": "NEW", "changed": "CHANGED", "removed": "REMOVED"}


def mermaid(d, c=None):
    """The diagram as Mermaid. With `c` (from `compare`), what is new, changed and removed is marked."""
    kind, out = d["kind"], []
    nodes = [(n, (c["nodes"].get(n["id"], ("",))[0] if c else "")) for n in d.get("nodes", [])] + ([(n, "removed") for n in c["gone"]] if c else [])
    seen = {}
    links = [(l, "added" if c and key_of(l, seen) in c["newLinks"] else "") for l in d.get("links", [])]
    there = {n["id"] for n, _ in nodes}
    links += [(l, "removed") for l in c["goneLinks"] if l["from"] in there and l["to"] in there] if c else []
    tag = lambda m: f"{WORD[m]}: " if m in WORD else ""
    types = {n["id"]: n.get("type") for n, _ in nodes}
    used = sorted({n.get("type", "step") for n, _ in nodes})
    classes = [f"classDef t_{t} fill:{TYPES[t][1]},stroke:{TYPES[t][2]},color:{'#fff' if t in ('start', 'end') else '#1E1E24'}" for t in used if t in TYPES]
    marks = [f"classDef m_{k} {v}" for k, v in STYLE.items() if any(m == k for _, m in nodes)]
    if kind == "flow":
        out.append(f"flowchart {d.get('direction', 'LR')}")

        def box(n, m):
            label = (f"<i>{WORD[m]}</i><br>" if m in WORD else "") + f"<b>{wrap(n.get('name', ''), 24)}</b>" + (f"<br>{wrap(n['note'])}" if n.get("note") else "") + ("<br><i>not sure</i>" if n.get("unsure") else "")
            a, b = {"store": ("[(", ")]"), "start": ("([", "])"), "end": ("([", "])"), "person": ("([", "])"), "decision": ("{{", "}}"), "logic": ("[", "]"), "sheet": ("(", ")"), "screen": ("(", ")")}.get(n.get("type"), ("[", "]"))
            return f'{n["id"]}_n{a}"{label}"{b}:::t_{n.get("type", "step")}'
        groups = {g["id"]: g for g in d.get("groups", [])}
        for g in groups.values():
            inside = [box(n, m) for n, m in nodes if n.get("group") == g["id"]]
            if inside: out += [f'subgraph g_{g["id"]}["{esc(g["name"])}"]'] + inside + ["end"]
        out += [box(n, m) for n, m in nodes if n.get("group") not in groups]
        for i, (l, m) in enumerate(links):
            label = tag(m) + l.get("label", "") + (" (not sure)" if l.get("unsure") else "")
            arrow = "-.->" if l.get("style") == "dashed" or l.get("unsure") or m == "removed" else "-->"
            out.append(f'{l["from"]}_n {arrow}' + (f'|"{wrap(label, 24)}"|' if label else "") + f' {l["to"]}_n')
        out += [f"linkStyle {i} {STYLE[m].replace(',color:#8C8C8C', '')}" for i, (_, m) in enumerate(links) if m in STYLE]
        out += [f"classDef groupBox fill:#F7F7F9,stroke:#D5D5DC,color:#55555E"] + [f"class g_{g} groupBox" for g in groups if any(n.get("group") == g for n, _ in nodes)]
    elif kind == "states":
        out.append("stateDiagram-v2")
        if d.get("direction"): out.append(f"direction {d['direction']}")
        out += [f'state "{esc(n.get("name", ""))}{" - " + esc(n["note"]) if n.get("note") else ""}" as {n["id"]}_n' for n, _ in nodes if n.get("type") not in ("start", "end")]
        end = lambda i: "[*]" if types.get(i) in ("start", "end") else f"{i}_n"
        out += [f'{end(l["from"])} --> {end(l["to"])} : {esc(tag(m) + l.get("label", ""))}' for l, m in links]
        nodes = [(n, m) for n, m in nodes if n.get("type") not in ("start", "end")]
        classes = [x for x in classes if not x.startswith(("classDef t_start", "classDef t_end"))]
        out += [f'class {n["id"]}_n t_{n.get("type", "state")}' for n, _ in nodes]
    elif kind == "sequence":
        out += ["sequenceDiagram", "autonumber"] + [f'{"actor" if n.get("type") == "person" else "participant"} {n["id"]}_n as {esc(tag(m) + n.get("name", ""))}' for n, m in nodes]
        case = None
        for l, m in links:
            if l.get("case") != case:
                if case: out.append("end")
                case = l.get("case")
                if case: out.append(f"opt {esc(case)}")
            if m in STYLE: out.append(f"rect {'rgba(30,158,74,0.16)' if m == 'added' else 'rgba(211,58,44,0.14)'}")
            out.append(f'{l["from"]}_n{"-->>" if l.get("reply") or l.get("style") == "dashed" else "->>"}{l["to"]}_n: {esc(tag(m) + l.get("label", ""))}')
            if m in STYLE: out.append("end")
        if case: out.append("end")
        return "\n".join(out)
    else:
        out.append("erDiagram")
        if d.get("direction"): out.append(f"direction {d['direction']}")
        for n, m in nodes:
            new = set(re.findall(r"new field (\w+)", " ".join(c["nodes"].get(n["id"], ("", []))[1]))) if c and m == "changed" else set()
            rows = []
            for f in n.get("fields", []):
                kind_of = re.sub(r"^(?:\[(\w+)\]|(?:List|Set|Array)<(\w+)>)$", lambda k: (k.group(1) or k.group(2)) + "[]", f[1].rstrip("?"))
                words = ", ".join(w for w in ("NEW" if f[0] in new else "", f[2] if len(f) > 2 else "", "can be empty" if f[1].endswith("?") and "empty" not in "".join(f[2:3]) else "") if w)
                rows.append("  " + (re.sub(r"[^A-Za-z0-9_\[\]]+", "_", kind_of).strip("_") or "value") + f" {f[0]}" + (f' "{esc(words)}"' if words else ""))
            out += [f'{n["id"]}_n["{esc(tag(m) + n.get("name", ""))}"] {{'] + rows + ["}"] if rows else [f'{n["id"]}_n["{esc(tag(m) + n.get("name", ""))}"]']
        out += [f'{l["from"]}_n {CARDS[l["card"]]} {l["to"]}_n : "{esc(tag(m) + l.get("label", ""))}"' for l, m in links]
        out += [f'class {n["id"]}_n t_{n.get("type", "model")}' for n, _ in nodes]
    out += classes + marks + [f'class {n["id"]}_n m_{m}' for n, m in nodes if m in STYLE]
    return "\n".join(out)


# ---------- The page ----------

def chrome():
    for p in (os.environ.get("CHROME", ""), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
        if p and os.path.exists(p): return p
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        r = subprocess.run(["which", name], capture_output=True, text=True).stdout.strip()
        if r: return r
    sys.exit("Google Chrome is needed to draw the diagrams (or set CHROME to a browser of the same family).")


def run_chrome(url, *args):
    with tempfile.TemporaryDirectory() as profile:
        return subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={profile}", "--virtual-time-budget=60000", *args, url], capture_output=True, text=True, timeout=180).stdout


def draw(texts):
    """{name: Mermaid} to {name: SVG}, with Chrome and without internet."""
    with tempfile.TemporaryDirectory() as folder:
        page = os.path.join(folder, "draw.html")
        data = json.dumps(texts).replace("</", "<\\/")
        with open(page, "w", encoding="utf-8") as f:
            f.write(f'''<!doctype html><meta charset="utf-8"><body><script src="file://{HERE}/mermaid.min.js"></script><script>
mermaid.initialize({{startOnLoad:false,securityLevel:"strict",theme:"base",themeVariables:{{fontFamily:"-apple-system, Helvetica, Arial, sans-serif",fontSize:"15px",primaryColor:"#FFFFFF",lineColor:"#6B6B75",sequenceNumberColor:"#FFFFFF",actorBkg:"#F2F6FC",actorBorder:"#3B78C4",actorLineColor:"#C6C6CF",background:"#FFFFFF"}},flowchart:{{curve:"rounded",wrappingWidth:320,nodeSpacing:36,rankSpacing:64,padding:12}},sequence:{{mirrorActors:false,wrap:true,width:170}}}});
(async()=>{{const all={data};let i=0;for(const k in all){{const box=document.createElement("div");box.dataset.name=k;
try{{box.innerHTML=(await mermaid.render("svg"+(i++),all[k])).svg}}catch(e){{box.dataset.error=String(e.message||e)}}document.body.append(box)}}
document.body.dataset.svgs=JSON.stringify([...document.querySelectorAll("div[data-name]")].map(b=>[b.dataset.name,b.dataset.error||"",b.innerHTML]))}})()</script>''')
        out = run_chrome("file://" + page, "--dump-dom")
    m = re.search(r'data-svgs="([^"]*)"', out)
    if not m: sys.exit("Chrome didn't draw the diagrams.")
    result = {}
    for name, error, svg in json.loads(html.unescape(m.group(1))):
        if error or not svg: sys.exit(f"{name} can't be drawn: {error}\n{texts[name]}")
        result[name] = svg
    return result


def legend(d):
    if d["kind"] == "sequence": return []
    return [[TYPES[t][0], TYPES[t][1], TYPES[t][2]] for t in TYPES if t not in ("start", "end") and any(n.get("type") == t for n in d.get("nodes", []))]


def build(folder, found):
    wrong, missing, sure, total = check(folder, found, quiet=True)
    if wrong: sys.exit(f"{len(wrong)} things are wrong. Run check first.")
    before = folder.load("before.json")
    code = pieces(folder.diagrams)
    old, touched = before.get("diagrams", {}), {p for p, h in before.get("pieces", {}).items() if code.get(p, h) != h}
    texts, pages = {}, []
    for d in folder.diagrams:
        texts[d["id"]] = mermaid(d)
        c = compare(old[d["id"]], d, touched) if d["id"] in old else None
        if c and is_changed(c): texts[d["id"] + "~changes"] = mermaid(d, c)
        nodes = {}
        for n in d["nodes"]:
            nodes[n["id"]] = {**{k: n[k] for k in ("name", "note", "more", "type", "unsure", "opens", "picture", "fields") if n.get(k)}, "at": [f"{p}:{l}" for p, l in map(find, proofs(n))], "mark": c["nodes"].get(n["id"]) if c else None}
        pages.append({"id": d["id"], "title": d["title"], "question": d["question"], "kind": d["kind"], "story": d.get("story", []), "rules": [x["text"] for x in d.get("rules", [])], "try": d.get("try", []), "section": d["section"], "legend": legend(d), "nodes": nodes, "isNew": bool(old) and d["id"] not in old,
                      "links": [{**{k: l[k] for k in ("from", "to", "label", "unsure", "case") if l.get(k)}, "at": [f"{p}:{n}" for p, n in map(find, proofs(l))]} for l in d.get("links", [])],
                      "changes": changes_text(old[d["id"]], d, c) if c else []})
    svgs = draw(texts)
    for p in pages: p["svg"], p["svgChanges"] = svgs[p["id"]], svgs.get(p["id"] + "~changes", "")
    ids = {d["id"] for d in folder.diagrams}
    info = {**{k: folder.app.get(k) for k in ("name", "about", "platform", "words", "leftOut", "changes")}, "date": datetime.date.today().isoformat(), "commit": commit(), "sure": sure, "total": total, "before": before.get("date", ""), "beforeCommit": before.get("commit", ""),
            "gone": [x.get("title", i) for i, x in old.items() if i not in ids]}
    data = json.dumps({"app": info, "diagrams": pages}, ensure_ascii=False).replace("</", "<\\/")
    with open(os.path.join(folder.path, "index.html"), "w", encoding="utf-8") as f: f.write(read(os.path.join(HERE, "page.html")).replace("/*DATA*/null", data))
    for name in os.listdir(folder.path):
        p = os.path.join(folder.path, name)
        if name.endswith(".md") and name != "README.md" and name[:-3] not in ids and "Made by diagrams.py" in read(p): os.remove(p)
    for d, p in zip(folder.diagrams, pages):
        rows = [f"# {d['title']}", "", f"<!-- Made by diagrams.py from source/{d['id']}.json. Don't edit it here. -->", "", f"**{d['question']}**", "", "```mermaid", texts[d["id"]], "```", ""]
        if d.get("story"): rows += ["## In words", ""] + [f"{i}. {s}" for i, s in enumerate(d["story"], 1)] + [""]
        if d.get("rules"): rows += ["## Good to know", ""] + [f"- {x['text']}" for x in d["rules"]] + [""]
        if d.get("try"): rows += ["## Check it yourself", ""] + [f"- {x}" for x in d["try"]] + [""]
        rows += ["## Where it is in the code", "", "| Part | What it does | File |", "|---|---|---|"] + [f"| {n.get('name', '')} | {n.get('more') or n.get('note') or ''} | {', '.join(f'`{a}`' for a in p['nodes'][n['id']]['at']) or '–'} |" for n in d["nodes"] if n.get("name")]
        with open(os.path.join(folder.path, d["id"] + ".md"), "w", encoding="utf-8") as f: f.write("\n".join(rows) + "\n")
    head = [f"# {folder.app.get('name', 'The app')}: diagrams", "", "<!-- Made by diagrams.py. Don't edit it here. -->", "", folder.app["about"], "", "Open `index.html` in a browser: there you can zoom, tap a box and see what changed.", "", "| Diagram | The question it answers |", "|---|---|"]
    with open(os.path.join(folder.path, "README.md"), "w", encoding="utf-8") as f: f.write("\n".join(head + [f"| [{d['title']}]({d['id']}.md) | {d['question']} |" for d in folder.diagrams] + ["", f"Checked against the code on {info['date']}" + (f", commit `{info['commit']}`" if info["commit"] else "") + f". {sure} of {total} boxes, arrows and rules are proved by a line of code."]) + "\n")
    folder.save("state.json", {"date": info["date"], "commit": info["commit"], "files": hashes(), "pieces": code, "found": sorted({f"{r[0]}: {r[1]}" for r in found if r[0] != "server data"})})
    if before.get("open"): folder.save("before.json", {**before, "open": False})
    print(f"Built {os.path.join(folder.path, 'index.html')}: {len(pages)} diagrams, {sure} of {total} boxes, arrows and rules proved.")
    for p in pages:
        for line in p["changes"]: print(f"  {p['id']}: {line}")


def changes_text(old, d, c):
    name = {n["id"]: n.get("name") or n["id"] for n in d["nodes"] + c["gone"]}
    out = [f"New: {name[i]}" for i, m in c["nodes"].items() if m[0] == "added"] + [f"Removed: {n.get('name', n['id'])}" for n in c["gone"]]
    out += [f"Changed: {name[i]} ({'; '.join(m[1])})" for i, m in c["nodes"].items() if m[0] == "changed"]
    out += [f"New arrow: {name.get(k[0], k[0])} → {name.get(k[1], k[1])}, “{k[2]}”" for k in c["newLinks"]] + [f"Removed arrow: {name.get(l['from'], l['from'])} → {name.get(l['to'], l['to'])}, “{l.get('label', '')}”" for l in c["goneLinks"]]
    a, b = [[x["text"] for x in y.get("rules", [])] for y in (old, d)]
    out += [f"New rule: {x}" for x in b if x not in a] + [f"Removed rule: {x}" for x in a if x not in b]
    code = [name[i] for i, m in c["nodes"].items() if m[0] == "code"]
    return out + ([f"Looks the same, but its code changed: {', '.join(code)}"] if code else [])


def hashes():
    """A short number for the code of every file. Comments and spaces don't count."""
    return {p: hashlib.sha1(re.sub(r"\s+", " ", without_comments(read(p))).strip().encode()).hexdigest()[:12] for p in files()}


def begin(folder, found):
    state, now = folder.load("state.json"), hashes()
    if not state:
        os.makedirs(folder.source, exist_ok=True)
        print(f"No diagrams yet. Write them in {folder.source}/, then check and build.")
        return show_scan(found)
    was = state["files"]
    changed, new, gone = [p for p in now if p in was and was[p] != now[p]], [p for p in now if p not in was], [p for p in was if p not in now]
    if not changed and not new and not gone: return print(f"The code is the same as on {state['date']}. Nothing to do.")
    before = folder.load("before.json")
    if not before.get("open"):
        before = {"open": True, "date": state["date"], "commit": state["commit"], "pieces": state.get("pieces", {}), "diagrams": {d["id"]: d for d in folder.diagrams}}
    folder.save("before.json", {**before, "files": changed + new + gone})
    print(f"Since {state['date']} (commit {state['commit'] or '–'}): {len(changed)} files changed, {len(new)} new, {len(gone)} gone.")
    if state["commit"]: print(f"To read a change: git diff {state['commit']} -- <file>. Work that wasn't committed then is in it too.")
    in_use = {}
    for d in folder.diagrams:
        for _, x in items(d):
            for p in proofs(x): in_use.setdefault(p.partition("::")[0].strip(), set()).add(d["id"])
    for title, paths in (("CHANGED", changed), ("NEW", new), ("GONE", gone)):
        if paths: print(f"\n{title}"); [print(f"  {p}" + (f"  → {', '.join(sorted(in_use[p]))}" if p in in_use else "")) for p in paths]
    a, b = set(state["found"]), {f"{r[0]}: {r[1]}" for r in found if r[0] != "server data"}
    for title, rows in (("NEW IN THE APP", b - a), ("NO LONGER IN THE APP", a - b)):
        if rows: print(f"\n{title}"); [print("  " + r) for r in sorted(rows)]
    old, rows = state.get("pieces", {}), []
    for d in folder.diagrams:
        for what, x in items(d):
            if any(old.get(p) and piece(p) not in ("", old[p]) for p in proofs(x)): rows.append(f"  {d['id']}: {what}" + (f": {x['note']}" if x.get("note") else "") + (f" / {x['more']}" if x.get("more") else ""))
    if rows: print("\nTHEIR CODE CHANGED: are these words and arrows still true?"); [print(row) for row in rows]
    print("\nPROOFS THAT DON'T FIT ANY MORE")
    n = 0
    for d in folder.diagrams:
        for what, x in items(d):
            for r in map(find, proofs(x)):
                if isinstance(r, str): n += 1; print(f"  {d['id']}: {what}: {r}")
    if not n: print("  none")


def view(folder, ids):
    out = tempfile.mkdtemp(prefix="diagrams-")
    page = os.path.abspath(os.path.join(folder.path, "index.html"))
    if not os.path.exists(page): sys.exit("Build first.")
    data = json.loads(re.search(r"const DATA = (.*?);\n", read(page)).group(1).replace("<\\/", "</"))
    for d in data["diagrams"]:
        for key, name in (("svg", d["id"]), ("svgChanges", d["id"] + "-changes")):
            if not d[key] or (ids and d["id"] not in ids and name not in ids): continue
            x, y, w, h = map(float, re.search(r'viewBox="([^"]+)"', d[key]).group(1).split())
            scale = min(1.0 if w > 1400 else 1.4, 2300 / w, 2300 / h)
            f = os.path.join(out, name + ".html")
            with open(f, "w", encoding="utf-8") as t: t.write(f'<!doctype html><meta charset="utf-8"><style>body{{margin:10px;background:#fff}}svg{{width:{w * scale}px!important;max-width:none!important;height:{h * scale}px}}</style>{d[key]}')
            png = os.path.join(out, name + ".png")
            run_chrome("file://" + f, f"--screenshot={png}", f"--window-size={int(w * scale) + 20},{int(h * scale) + 20}")
            os.remove(f); print(f"{png}  {int(w)} × {int(h)}" + ("  long and thin: try another direction, or two diagrams" if max(w / h, h / w) > 4 and max(w, h) > 1500 else ""))
    png = os.path.join(out, "page.png")
    if not ids: run_chrome("file://" + page, f"--screenshot={png}", "--window-size=1500,950"); print(png)


def main():
    args = sys.argv[1:]
    where = "docs/app-diagrams"
    if "--dir" in args: i = args.index("--dir"); where = args[i + 1]; del args[i:i + 2]
    if not args or args[0] not in ("scan", "begin", "check", "build", "view"): sys.exit(__doc__)
    folder = Folder(where)
    if args[0] == "view": return view(folder, args[1:])
    found = scan()
    if args[0] == "scan": return show_scan([r for r in found if not args[1:] or r[0] == " ".join(args[1:])], 1000 if args[1:] else 70)
    if args[0] == "begin": return begin(folder, found)
    if args[0] == "check": sys.exit(1 if check(folder, found)[0] else 0)
    build(folder, found)


if __name__ == "__main__": main()
