#!/usr/bin/env python3
"""Builds or tests the Swift project in the current folder and prints a short result.
iPhone apps are tested in the simulator, Mac apps on this Mac.

  swift_check.py build                       app and tests compile (Debug)
  swift_check.py release                     app compiles in Release
  swift_check.py test [--only T ...]         build and run tests; T = Target, Target/Suite or Target/Suite/test
Options:
  --scheme NAME     default: the scheme named like the test target in --only, else like the project
  --clean-sim       use a separate simulator ("Swift Check iPhone"), so the user's app data isn't touched
  --sim NAME        the same with a name of your own, to test several copies of a project at the same time
  --optimized       run tests in Release, for honest speed numbers (#if DEBUG code is missing there)
  --repeat N        run each test N times, to find tests that fail only sometimes
A Mac app has no simulator: --clean-sim and --sim change nothing, and its tests run one project at a time, because every
copy of the app shares the same settings and files. They can be the user's real ones.
Exit code 0 only if everything passed and at least one test ran.
"""
import argparse, fcntl, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time

SIM = 'Swift Check iPhone'


def run(cmd, log=None):
    out = open(log, 'w') if log else subprocess.PIPE
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT if log else subprocess.PIPE, text=True)
    return r


def project_folder():
    here = os.getcwd()
    while True:
        for kind in ('*.xcworkspace', '*.xcodeproj', 'Package.swift'):
            found = sorted(glob.glob(os.path.join(here, kind)))
            if found:
                return here, found[0]
        if os.path.dirname(here) == here:
            sys.exit('No Xcode project or Package.swift here. Build this project with its own tools.')
        here = os.path.dirname(here)


def schemes(container):
    r = run(['xcodebuild', '-list', '-json', *container])
    try:
        data = json.loads(r.stdout[r.stdout.index('{'):])
    except ValueError:
        sys.exit('Cannot read the project:\n' + (r.stderr or r.stdout)[-1500:])
    # A shared and a personal scheme with the same name are listed as "App (App project)".
    names = (data.get('project') or data.get('workspace'))['schemes']
    return list(dict.fromkeys(re.sub(r' \(.* (project|workspace)\)$', '', n) for n in names))


def pick_scheme(names, wanted, only, project):
    if wanted:
        return wanted
    targets = {o.split('/')[0] for o in only}
    for name in names:
        if name in targets:
            return name
    if project in names:
        return project
    if len(names) == 1:
        return names[0]
    sys.exit('Several schemes, choose one with --scheme: ' + ', '.join(names))


def is_mac_app(container, scheme):
    """Only for the Mac. An app for both iPhone and Mac is tested in the simulator."""
    r = run(['xcodebuild', '-showBuildSettings', '-json', *container, '-scheme', scheme])
    try:
        targets = json.loads(r.stdout[r.stdout.index('['):])
    except ValueError:
        sys.exit('Cannot read the build settings:\n' + (r.stderr or r.stdout)[-1500:])
    platforms = {p for t in targets for p in t['buildSettings'].get('SUPPORTED_PLATFORMS', '').split()}
    return 'macosx' in platforms and 'iphonesimulator' not in platforms


def simulator(clean, name=SIM):
    devices = json.loads(run(['xcrun', 'simctl', 'list', 'devices', 'available', '-j']).stdout)['devices']
    phones = [(tuple(map(int, re.findall(r'\d+', os.path.basename(runtime).split('iOS')[-1]))), d)
              for runtime, items in devices.items() if 'iOS' in runtime for d in items]
    if clean:
        mine = [d for _, d in phones if d['name'] == name]
        if mine:
            return mine[0]['udid']
    phones = [(v, d) for v, d in phones if d['name'].startswith('iPhone')]
    if not phones:
        sys.exit('No iPhone simulator. Add one in Xcode > Settings > Components.')
    if clean:
        newest = max(phones, key=lambda p: p[0])[1]
        r = run(['xcrun', 'simctl', 'create', name, newest['deviceTypeIdentifier']])
        if r.returncode:
            sys.exit(r.stderr)
        print(f'Made a simulator called "{name}".')
        return r.stdout.strip()
    booted = [p for p in phones if p[1]['state'] == 'Booted']
    return max(booted or phones, key=lambda p: p[0])[1]['udid']


def binary_file(app):
    """The app's code. Debug builds keep it in a library."""
    name = run(['plutil', '-extract', 'CFBundleExecutable', 'raw', os.path.join(app, 'Info.plist')]).stdout.strip()
    library = os.path.join(app, f'{name}.debug.dylib')
    return library if os.path.isfile(library) else os.path.join(app, name)


def binary(app):
    if not os.path.isfile(binary_file(app)):
        return None
    return hashlib.sha1(open(binary_file(app), 'rb').read()).hexdigest()


def other_apps(device, derived, optimized):
    """The built apps that are not the ones on the simulator. Copies of one project have the same bundle id, and the
    installer can skip a file it thinks it knows: the tests would then run in the app of another copy, without any error."""
    kind = 'Release' if optimized else 'Debug'
    different = []
    for app in glob.glob(os.path.join(derived, 'Build', 'Products', f'{kind}-iphonesimulator', '*.app')):
        if app.endswith('-Runner.app'):
            continue
        bundle = run(['plutil', '-extract', 'CFBundleIdentifier', 'raw', os.path.join(app, 'Info.plist')]).stdout.strip()
        r = run(['xcrun', 'simctl', 'get_app_container', device, bundle, 'app'])
        if r.returncode == 0 and binary(r.stdout.strip()) != binary(app):
            different.append(app)
    return different


def show_errors(log):
    text = open(log, errors='replace').read()
    lines = list(dict.fromkeys(l.strip() for l in text.split('\n')
                               if re.search(r'(^|\s)(fatal )?error:|\*\* .* FAILED|^✘', l)))
    print('\n'.join(l[:300] for l in lines[:25]) or text[-1500:])
    print('Full log:', log)


def show_tests(bundle):
    r = run(['xcrun', 'xcresulttool', 'get', 'test-results', 'summary', '--path', bundle])
    if r.returncode:
        return None
    s = json.loads(r.stdout)
    print(f"Tests: {s.get('passedTests', 0)} passed, {s.get('failedTests', 0)} failed, "
          f"{s.get('skippedTests', 0)} skipped, {s.get('expectedFailures', 0)} known issues")
    for f in s.get('testFailures', [])[:20]:
        print(f"  FAILED {f.get('testIdentifierString') or f.get('testName')}: {f.get('failureText', '')[:400]}")
    r = run(['xcrun', 'xcresulttool', 'get', 'test-results', 'metrics', '--path', bundle])
    try:
        metrics = json.loads(r.stdout)
    except ValueError:
        metrics = []
    for test in metrics:
        for one in test.get('testRuns', []):
            for m in one.get('metrics', []):
                v = m.get('measurements', [])
                if v:
                    mean = sum(v) / len(v)
                    spread = (sum((x - mean) ** 2 for x in v) / len(v)) ** .5 / mean * 100 if mean else 0
                    print(f"  MEASURED {test.get('testIdentifier')}: {m.get('displayName')} "
                          f"average {mean:.4g} {m.get('unitOfMeasurement')}, varies {spread:.0f}%, {len(v)} runs")
    return s


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('action', choices=['build', 'release', 'test'])
    a.add_argument('--only', nargs='+', default=[])
    a.add_argument('--scheme')
    a.add_argument('--clean-sim', action='store_true')
    a.add_argument('--sim')
    a.add_argument('--optimized', action='store_true')
    a.add_argument('--repeat', type=int)
    o = a.parse_args()
    folder, found = project_folder()
    os.chdir(folder)
    name = os.path.splitext(os.path.basename(found))[0]
    key = hashlib.sha1(folder.encode()).hexdigest()[:8]
    work = os.path.join(tempfile.gettempdir(), 'swift-check', f'{name}-{key}')
    os.makedirs(work, exist_ok=True)
    log = os.path.join(work, f'{o.action}.log')
    start = time.time()

    if found.endswith('Package.swift'):
        cmd = ['swift', 'test' if o.action == 'test' else 'build']
        if o.action == 'build':
            cmd.append('--build-tests')
        if o.action == 'release' or o.optimized:
            cmd += ['-c', 'release'] + (['-Xswiftc', '-enable-testing'] if o.action == 'test' else [])
        for only in o.only:
            cmd += ['--filter', only.replace('/', '.')]
        code = run(cmd, log).returncode
        text = open(log, errors='replace').read()
        empty = False
        ran = sum(map(int, re.findall(r'Test run with (\d+) test', text) + re.findall(r'Executed (\d+) test', text)))
        ok = code == 0 and (o.action != 'test' or ran > 0)
        if o.action == 'test':
            print(f'Tests run: {ran}')
    else:
        container = ['-workspace' if found.endswith('.xcworkspace') else '-project', found]
        scheme = pick_scheme(schemes(container), o.scheme, o.only, name)
        mac = is_mac_app(container, scheme)
        optimized = o.action == 'release' or o.optimized
        derived = os.path.join(work, 'Release' if optimized else 'Debug')
        cmd = ['xcodebuild', {'build': 'build-for-testing', 'release': 'build', 'test': 'test'}[o.action], *container,
               '-scheme', scheme, '-derivedDataPath', derived]
        if o.action == 'release':
            cmd += ['-destination', 'generic/platform=' + ('macOS' if mac else 'iOS Simulator'), '-configuration', 'Release']
        elif mac:
            cmd += ['-destination', f'platform=macOS,arch={os.uname().machine}']
        else:
            device = simulator(o.clean_sim or o.sim, o.sim or SIM)
            cmd += ['-destination', 'id=' + device]
        if o.optimized:
            cmd += ['-configuration', 'Release', 'ENABLE_TESTABILITY=YES']
        bundle = os.path.join(work, 'result.xcresult')
        building = ['build-for-testing' if c == 'test' else c for c in cmd]
        if o.action == 'test':
            shutil.rmtree(bundle, ignore_errors=True)
            cmd += ['-resultBundlePath', bundle]
            if o.clean_sim or o.sim or o.optimized:
                cmd += ['-parallel-testing-enabled', 'NO']
            if o.repeat:
                cmd += ['-test-iterations', str(o.repeat)]
            cmd += ['-only-testing:' + t for t in o.only]
        # Two test runs on one simulator replace each other's app, so the second one waits.
        # Only runs on the same simulator wait for each other.
        # Copies of a Mac app share their settings, files and ports, so all Mac tests wait for each other.
        own = 'Mac' if mac else o.sim or (SIM if o.clean_sim else '')
        with open(os.path.join(os.path.dirname(work), f"simulator{'-' + own.replace('/', '-') if own else ''}.lock"), 'w') as lock:
            wrong = []
            code = 0
            if mac and o.action == 'test':
                code = run(building, log).returncode   # before waiting: builds don't disturb each other
                cmd = ['test-without-building' if c == 'test' else c for c in cmd]
                fcntl.flock(lock, fcntl.LOCK_EX)
            elif o.action == 'test':
                fcntl.flock(lock, fcntl.LOCK_EX)
                start = time.time()
                run(['xcrun', 'simctl', 'bootstatus', device, '-b'])
                code = run(building, log).returncode
                # The installer skips a file whose size and time are the same as before, so it gets a new time.
                # Installing over the old app keeps its data.
                for app in other_apps(device, derived, optimized) if code == 0 else []:
                    os.utime(binary_file(app))
                    run(['xcrun', 'simctl', 'install', device, app])
            if code == 0:
                code = run(cmd, log).returncode
                if o.action == 'test' and not mac:
                    wrong = other_apps(device, derived, optimized)
        if wrong:
            sys.exit('FAILED: the simulator has another build of the app, so this run shows nothing. Run it again: ' + ', '.join(wrong))
        ok = code == 0
        empty = False
        if o.action == 'test':
            s = show_tests(bundle)
            if ok and not (s or {}).get('totalTestCount'):
                ok, empty = False, True
                print('No tests ran. Check the name in --only (a Swift Testing function needs "()": Target/Suite/name()).')
    print(f"{'OK' if ok else 'FAILED'}: {o.action}, {time.time() - start:.0f} s")
    if not ok and not empty:
        show_errors(log)
    sys.exit(0 if ok else 1)


main()
