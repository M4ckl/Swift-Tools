#!/usr/bin/env python3
"""Lists the places in a Swift project that matter for security. It only reads files and never prints a secret.

security_scan.py <project or folder>          entry points, risky calls, settings
security_scan.py <project or folder> --all    without the limit per group

Every line is a place to look at, not a finding.
"""
import argparse, plistlib, re, sys
from pathlib import Path

SKIP = {'.git', '.build', 'build', 'DerivedData', 'Pods', 'Carthage', 'node_modules', 'SourcePackages'}

# Where data from outside comes in.
INPUTS = {
    'links and files opened from other apps': r'onOpenURL|open url: URL|openURLContexts|fileImporter|onDrop|dropDestination|UIDocumentPicker|onContinueUserActivity|continue userActivity|startAccessingSecurityScopedResource',
    'iCloud and friends': r'CKShare\.Metadata|userDidAcceptCloudKitShare|fetchedRecordZoneChanges|CKQueryOperation|CKFetch\w+|record\["\w+"\]|CKAsset|NSUbiquitousKeyValueStore|startDownloadingUbiquitousItem',
    'network, push, nearby': r'URLSession|NWConnection|NWListener|WebSocket|MCSession|didReceiveRemoteNotification|UNNotificationResponse',
    'pasteboard, camera codes, web, intents': r'UIPasteboard|PasteButton|AVMetadataMachineReadableCode|DataScanner|VNDetectBarcodes|WKScriptMessage|WKNavigationDelegate|: AppIntent\b|WCSession|NSXPC',
    'decoding': r'JSONDecoder\(|PropertyListDecoder\(|NSKeyedUnarchiver|XMLParser|PropertyListSerialization|MKGeoJSONDecoder',
}
# Where data can do damage or leave the app.
SINKS = {
    'file paths and deleting': r'\.appending\(path|appendingPathComponent|removeItem|moveItem|copyItem|replaceItem|createSymbolicLink|unzip|Archive\(',
    'whole files in memory': r'Data\(contentsOf|String\(contentsOf|FileManager\.default\.contents',
    'saved data and its protection': r'\.write\(to|FileProtection|fileProtection|isExcludedFromBackup|UserDefaults|AppStorage|SecItem\w+|kSecAttr\w+|containerURL\(forSecurityApplicationGroup',
    'sharing and access': r'publicPermission|participantPermission|CKShare\(|oneTimeURLParticipant|allowedSharing|localOnly|expirationDate',
    'logs': r'privacy: \.public|(?<![.\w])(?<!func )print\(|debugPrint\(|NSLog\(|\bdump\(',
    'cryptography and login': r'Insecure\.|kCC\w+|CC_MD5|CC_SHA1|AES\.|ChaChaPoly|HMAC|SymmetricKey|LAContext|evaluatePolicy|SecRandom|arc4random|SecTrust|serverTrust|didReceive challenge|URLCredential',
    'code from text': r'NSPredicate\(format|#sql|sqlite3_exec|evaluateJavaScript|loadHTMLString|NSClassFromString|Selector\(\(|dlopen|javaScriptEnabled|NSExpression\(',
    'swallowed errors near access and deleting': r'try\?.*(remove|delete|save|share|modify|revoke|get\(\)|SecItem|write)',
    'opening links': r'UIApplication\.shared\.open|openURL\(|SFSafariViewController|\.load\(URLRequest',
    'checks switched off': r'requiresSecureCoding = false|noFileProtection|FileProtectionType\.none|nonisolated\(unsafe\)|@unchecked Sendable|Unsafe\w*Pointer|unsafeBitCast|\w\+\w*\.withUnsafe',
}
SECRETS = {
    'private key': r'-----BEGIN [A-Z ]*PRIVATE KEY',
    'cloud or service key': r'\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_\-]{35}\b|\bgh[pousr]_[0-9A-Za-z]{36,}|\bsk[-_](live|ant|proj)[-_0-9A-Za-z]{16,}|\bxox[abprs]-[0-9A-Za-z-]{10,}|\beyJ[\w-]{15,}\.eyJ[\w-]{15,}\.',
    'name like a secret': r'(?i)(api_?key|secret|passw(or)?d|access_?token|auth_?token|client_?secret|private_?key)\w*"?\s*(:\s*String\s*)?[=:]\s*"[^"\\ ]{8,}"',
    'plain http': r'"http://(?!localhost|127\.|www\.apple\.com/DTDs)',
}
REASONS = {  # APIs that need a reason in the privacy manifest
    'UserDefaults': r'UserDefaults|AppStorage|SceneStorage',
    'FileTimestamp': r'creationDate(Key)?\b.{0,40}(resource|attribute|Key)|contentModificationDate|\.modificationDate|attributesOfItem|fileModificationDate|\bstat\(',
    'SystemBootTime': r'systemUptime|mach_absolute_time',
    'DiskSpace': r'volumeAvailableCapacity|systemFreeSize|systemSize\b|statfs',
    'ActiveKeyboards': r'activeInputModes',
}


def files(root, *suffixes):
    if root.is_file():
        return [root] if root.suffix in suffixes else []
    return sorted(p for p in root.rglob('*') if p.suffix in suffixes and p.is_file() and not SKIP & set(p.relative_to(root).parts))


def is_test(path):
    return any(re.search(r'Tests?$', part) for part in path.parts[:-1]) or path.stem.endswith('Tests')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('path', type=Path)
    parser.add_argument('--all', action='store_true')
    args = parser.parse_args()
    root = args.path.resolve()
    if not root.exists():
        sys.exit(f'not found: {root}')
    base = root if root.is_dir() else root.parent
    limit = 10_000 if args.all else 14
    short = lambda p: str(p.relative_to(base))
    code = {p: p.read_text(errors='replace').splitlines() for p in files(root, '.swift', '.m', '.mm') if not is_test(p.relative_to(base))}
    print(f'{len(code)} source files, {sum(map(len, code.values()))} lines (tests left out)')

    def group(name, pattern):
        hits = {}
        for path, lines in code.items():
            for number, line in enumerate(lines, 1):
                if not line.lstrip().startswith('//') and re.search(pattern, line):
                    hits.setdefault(path, []).append(number)
        if not hits:
            return False
        print(f'\n[{name}] {sum(map(len, hits.values()))}')
        ordered = sorted(hits, key=lambda p: -len(hits[p]))
        for path in ordered[:limit]:
            shown = ' '.join(map(str, hits[path][:limit])) + (' …' if len(hits[path]) > limit else '')
            print(f'  {short(path)}: {shown}')
        if len(ordered) > limit:
            print(f'  … and {len(ordered) - limit} more files (--all)')
        return True

    for title, groups in (('DATA COMES IN', INPUTS), ('DATA CAN DO DAMAGE OR GET OUT', SINKS)):
        print(f'\n=== {title}')
        missing = [name for name, pattern in groups.items() if not group(name, pattern)]
        if missing:
            print('\nnot found: ' + '; '.join(missing))

    print('\n=== SECRETS (values are not shown)')
    found = False
    for path in files(root, '.swift', '.m', '.mm', '.h', '.plist', '.xcconfig', '.json', '.yml', '.yaml', '.sh', '.env', '.p8', '.pem', '.storekit'):
        if path.stat().st_size > 2_000_000:
            continue
        for number, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
            for name, pattern in SECRETS.items():
                if re.search(pattern, line):
                    found = True
                    print(f'  {name}: {short(path)}:{number}')
    if not found:
        print('  none')

    print('\n=== SETTINGS')
    interesting = ('NSAppTransportSecurity', 'CFBundleURLTypes', 'LSApplicationQueriesSchemes', 'UIFileSharingEnabled', 'LSSupportsOpeningDocumentsInPlace',
                   'CFBundleDocumentTypes', 'UTExportedTypeDeclarations', 'UTImportedTypeDeclarations', 'NSBonjourServices', 'UIBackgroundModes', 'CKSharingSupported')
    for path in files(root, '.plist', '.entitlements', '.xcprivacy'):
        try:
            data = plistlib.loads(path.read_bytes())
        except Exception:
            print(f'  {short(path)}: could not be read')
            continue
        if not isinstance(data, dict):
            continue
        shown = data if path.suffix != '.plist' else {k: v for k, v in data.items() if k in interesting or k.endswith('UsageDescription')}
        if shown:
            print(f'  {short(path)}')
        for key, value in shown.items():
            print(f'    {key}: {str(value)[:260]}')
    for path in files(root, '.pbxproj'):
        text = path.read_text(errors='replace')
        keys = sorted(set(re.findall(r'"?(INFOPLIST_KEY_(?:NS\w+|LSSupports\w+|UIFileSharing\w+)|ENABLE_USER_SCRIPT_SANDBOXING|CODE_SIGN_ENTITLEMENTS)"? = ([^;]+);', text)))
        print(f'  {short(path)}')
        for key, value in keys:
            print(f'    {key}: {value[:120]}')
        packages = sorted(set(re.findall(r'repositoryURL = "([^"]+)"', text)))
        print(f'    packages: {", ".join(packages) or "none"}')

    joined = '\n'.join('\n'.join(lines) for lines in code.values())
    used = [name for name, pattern in REASONS.items() if re.search(pattern, joined)]
    manifests = files(root, '.xcprivacy')
    declared = ' '.join(p.read_text(errors='replace') for p in manifests)
    undeclared = [name for name in used if f'APICategory{name}' not in declared]
    print(f'  privacy manifest: {"found" if manifests else "not in this folder"}; APIs that need a reason: {", ".join(used) or "none"}; without a reason: {", ".join(undeclared) or "none"}')


if __name__ == '__main__':
    main()
