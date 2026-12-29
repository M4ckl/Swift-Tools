#!/usr/bin/env python3
"""Puts mistakes into a copy of the project, one at a time, and shows which ones the tests notice.

  mistake_check.py mistakes.json    run in the project's folder
  mistake_check.py mistakes.json --short    one short line for each mistake
  mistake_check.py --clean          delete the copies of this project and their simulators

mistakes.json: [{"name": "one day too few", "file": "App/A.swift", "old": "a < b", "new": "a <= b", "tests": ["AppTests/ATests"]}]
"old" must be in the file exactly once. Without "tests", all tests run. "name" is optional. The project itself is never changed.
Mac apps work too. Their tests run one copy at a time on this Mac, because all copies share the app's settings and files.
"""
import concurrent.futures, glob, hashlib, json, os, queue, re, shutil, subprocess, sys, tempfile, time

CHECK = os.path.expanduser('~/.claude/skills/refactor-code/scripts/swift_check.py')
# More copies at once make each one slower. A Mac that is already busy gets one less.
WORKERS = 3 if os.getloadavg()[0] < 2 * os.cpu_count() else 2


def project_folder():
    here = os.getcwd()
    while True:
        if any(glob.glob(os.path.join(here, k)) for k in ('*.xcworkspace', '*.xcodeproj', 'Package.swift')):
            return here
        if os.path.dirname(here) == here:
            sys.exit('No Xcode project or Package.swift here.')
        here = os.path.dirname(here)


def check(folder, *args):
    r = subprocess.run([sys.executable, CHECK, *args], cwd=folder, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return r.returncode, r.stdout


def build_folder(copy):
    """Where swift_check.py keeps the build of this copy."""
    key = hashlib.sha1(os.path.realpath(copy).encode()).hexdigest()[:8]
    return glob.glob(os.path.join(tempfile.gettempdir(), 'swift-check', f'*-{key}'))


def simulator(copy):
    """The name has the project's key: another project or copy may be doing the same right now."""
    return f"Mistake Check {os.path.basename(os.path.dirname(copy))} {os.path.basename(copy).split('-')[0]}"


def test(copy, only):
    """Each copy has its own simulator, or one copy's tests could run in the app of another. (A Mac app ignores it.)"""
    return check(copy, 'test', '--sim', simulator(copy), *(['--only', *only] if only else []))


def load(path, project):
    mistakes = json.load(open(path))
    if not mistakes:
        sys.exit('The list is empty.')
    for i, m in enumerate(mistakes, 1):
        file = os.path.realpath(os.path.join(project, m['file']))
        if not file.startswith(os.path.realpath(project) + os.sep) or not os.path.isfile(file):
            sys.exit(f'{i}. No such file in the project: {m["file"]}')
        found = open(file, encoding='utf-8').read().count(m['old'])
        if found != 1:
            sys.exit(f'{i}. {m["file"]}: "old" is there {found} times, it must be there once: {m["old"][:80]!r}')
        if m['old'] == m['new']:
            sys.exit(f'{i}. "old" and "new" are the same.')
    return mistakes


def run(copy, m):
    file = os.path.join(copy, m['file'])
    original = open(file, encoding='utf-8').read()
    try:
        with open(file, 'w', encoding='utf-8') as f:
            f.write(original.replace(m['old'], m['new']))
        # Building doesn't need the simulator, so the copies can do it at the same time.
        code, out = check(copy, 'build')
        if code:
            error = re.search(r'error: .*', out)
            return 'NOT BUILT', error.group(0)[:200] if error else out[-200:]
        code, out = test(copy, m.get('tests'))
        failed = re.findall(r'^  FAILED (\S+?):? ', out, re.M)
        if code == 0:
            return 'MISSED', 'every test passed'
        if failed:
            more = f' and {len(failed) - 3} more' if len(failed) > 3 else ''
            return 'CAUGHT', 'by ' + ', '.join(f.rstrip(':') for f in failed[:3]) + more
        return 'NO RESULT', out[-300:].replace('\n', ' ')
    finally:
        with open(file, 'w', encoding='utf-8') as f:
            f.write(original)


def build_products(project):
    """Folders at the top of the project that hold only Xcode's builds, often gigabytes."""
    found = glob.glob(os.path.join(glob.escape(project), '*', 'Build', 'Products'))
    return [os.path.basename(os.path.dirname(os.path.dirname(f))) for f in found]


def main():
    short = '--short' in sys.argv
    sys.argv = [a for a in sys.argv if a != '--short']
    if len(sys.argv) != 2 or sys.argv[1] in ('-h', '--help'):
        sys.exit(__doc__)
    project = project_folder()
    key = hashlib.sha1(os.path.realpath(project).encode()).hexdigest()[:8]
    base = os.path.join(tempfile.gettempdir(), 'mistake-check', key)
    if sys.argv[1] == '--clean':
        for copy in glob.glob(os.path.join(base, '*', '')):
            copy = copy.rstrip('/')
            for folder in build_folder(copy):
                shutil.rmtree(folder, ignore_errors=True)
            for action in ('shutdown', 'delete'):
                subprocess.run(['xcrun', 'simctl', action, simulator(copy)], capture_output=True)
        shutil.rmtree(base, ignore_errors=True)
        print('The copies and their simulators are deleted.')
        return
    mistakes = load(sys.argv[1], project)
    start = time.time()

    print(f'{len(mistakes)} mistakes, {min(WORKERS, len(mistakes))} at a time. First the copies are built and tested without a mistake.', flush=True)
    copies = queue.Queue()
    folders = [os.path.join(base, f'{n}-{os.path.basename(project)}') for n in range(1, min(WORKERS, len(mistakes)) + 1)]
    skip = [a for name in build_products(project) for a in ('--exclude', f'/{name}')]
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        subprocess.run(['rsync', '-a', '--delete', '--exclude', '.git', '--exclude', '.build', *skip, project + '/', folder + '/'], check=True)

    with concurrent.futures.ThreadPoolExecutor(len(folders)) as pool:
        # Without a mistake everything must pass, or "caught" would mean nothing.
        for code, out in pool.map(lambda f: check(f, 'build'), folders):
            if code:
                sys.exit('The copy does not build, so nothing can be shown:\n' + out[-1500:])
        wanted = sorted({t for m in mistakes for t in m.get('tests', [])})
        everything = any(not m.get('tests') for m in mistakes)
        for code, out in pool.map(lambda f: test(f, [] if everything else wanted), folders):
            if code:
                sys.exit('The tests already fail without a mistake:\n' + out[-1500:])
        for folder in folders:
            copies.put(folder)

        def one(numbered):
            i, m = numbered
            copy = copies.get()
            try:
                result, detail = run(copy, m)
            finally:
                copies.put(copy)
            if short:
                note = detail[:160] if result.startswith('NO') else ''
                print(f"{i}. {result}  {m.get('name') or os.path.basename(m['file'])}  {note}".rstrip(), flush=True)
                return result, detail
            print(f"{i}. {result}  {m['file']}: {' '.join(m['old'].split())[:70]!r} -> {' '.join(m['new'].split())[:70]!r}\n     {detail}", flush=True)
            return result, detail

        results = list(pool.map(one, enumerate(mistakes, 1)))

    names = [r for r, _ in results]
    print(', '.join(f'{names.count(n)} {n.lower()}' for n in ('CAUGHT', 'MISSED', 'NOT BUILT', 'NO RESULT') if n in names)
          + f', {time.time() - start:.0f} s')
    if len(names) > 3 and 'CAUGHT' not in names and 'MISSED' in names:
        print('Nothing was caught. Add one mistake that an old test surely notices, to see that the check itself works.')
    sys.exit(0 if set(names) == {'CAUGHT'} else 1)


main()
