#!/usr/bin/env python3
"""Helper for the refactor skills.

  scan PATH...               long files, types and functions, plus suspicious comments
  snapshot PATH...           save the files as they are now; prints a snapshot folder
  comments SNAPSHOT          prove that only comments and blank lines changed
  moves SNAPSHOT [PATH...]   after a split: list code lines that were added or lost
                             (PATH = folders to look in for new files)

Numbers from `scan` are hints about where to look, not rules.
"""
import collections, difflib, json, os, re, shutil, sys, tempfile

C_LIKE = {'.swift', '.dart', '.kt', '.java', '.js', '.jsx', '.ts', '.tsx', '.c', '.h', '.cpp', '.m', '.cs', '.go', '.rs'}
NESTED = {'.swift', '.dart', '.kt', '.rs'}
HASH = {'.py', '.rb', '.sh'}
SKIP = {'.git', 'build', '.build', 'DerivedData', 'Pods', 'node_modules', '.dart_tool', 'Carthage', '.venv'}
FILE_MAX, TYPE_MAX, FUNC_MAX, COMMENT_MAX = 400, 250, 50, 3


def files(paths):
    for path in paths:
        if os.path.isfile(path):
            yield os.path.abspath(path)
        elif os.path.isdir(path):
            for root, dirs, names in os.walk(path):
                dirs[:] = sorted(d for d in dirs if d not in SKIP)
                for name in sorted(names):
                    if os.path.splitext(name)[1] in C_LIKE | HASH:
                        yield os.path.abspath(os.path.join(root, name))
        else:
            sys.exit(f'Not found: {path}')


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read().replace('\r\n', '\n')


def split(text, ext):
    """Returns (code, blank, comments). Both texts keep every newline; `blank` also has strings blanked out."""
    code, blank, comments = [], [], []
    i, n = 0, len(text)

    def put(s, is_string=False):
        code.append(s)
        blank.append(re.sub(r'[^\n]', ' ', s) if is_string else s)

    def string_end(i):
        """Index just after the string starting at i, or None."""
        m = re.compile(r'(#*)("""|"|\'\'\'|\'|`)').match(text, i)
        if not m:
            return None
        hashes, quote = m.groups()
        if hashes and ext not in ('.swift', '.rs'):
            return None
        if quote in ("'", "'''") and ext in ('.swift', '.rs', '.go'):
            return None
        if quote == '`' and ext not in ('.js', '.jsx', '.ts', '.tsx', '.go'):
            return None
        close, escape, j = quote + hashes, '\\' + hashes, m.end()
        while j < n:
            if text.startswith(close, j):
                return j + len(close)
            if text.startswith(escape, j):
                j += len(escape)
                if ext == '.swift' and j < n and text[j] == '(':
                    depth, j = 1, j + 1
                    while j < n and depth:
                        inner = string_end(j)
                        if inner:
                            j = inner
                            continue
                        depth += {'(': 1, ')': -1}.get(text[j], 0)
                        j += 1
                else:
                    j += 1
                continue
            if text[j] == '\n' and len(quote) == 1 and quote != '`':
                return j
            j += 1
        return n

    while i < n:
        end = string_end(i)
        if end:
            put(text[i:end], True)
            i = end
        elif ext in C_LIKE and text.startswith('//', i) or ext in HASH and text[i] == '#':
            j = text.find('\n', i)
            j = n if j < 0 else j
            comments.append((text.count('\n', 0, i) + 1, text[i:j]))
            i = j
        elif ext in C_LIKE and text.startswith('/*', i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith('*/', j):
                    depth, j = depth - 1, j + 2
                elif ext in NESTED and text.startswith('/*', j):
                    depth, j = depth + 1, j + 2
                else:
                    j += 1
            comments.append((text.count('\n', 0, i) + 1, text[i:j]))
            put(' ' + '\n' * text.count('\n', i, j))
            i = j
        else:
            put(text[i])
            i += 1
    return ''.join(code), ''.join(blank), comments


def code_lines(path_or_text, ext, is_text=False):
    code = split(path_or_text if is_text else read(path_or_text), ext)[0]
    return [line.rstrip() for line in code.split('\n') if line.strip()]


DECLARATION = re.compile(
    r'\b(?P<type>class|struct|enum|actor|extension|protocol|interface|mixin)\s+(?P<tname>[A-Z][\w.]*)'
    r'|\b(?P<func>func|fun|function|fn)\s+(?P<fname>[\w$]+)|\b(?P<init>init)[?!]?\s*(?=[(<])'
    r'|\bvar\s+(?P<vname>\w+)\s*:[^={}\n]+(?=\{)')


def blocks(blank):
    """(kind, name, first line, length) for each type, function and computed property with a body."""
    for m in DECLARATION.finditer(blank):
        if m.group('init') and blank[max(0, m.start() - 1)] == '.':
            continue
        j, depth, start = m.end(), 0, None
        while j < len(blank):
            ch = blank[j]
            if ch in '([':
                depth += 1
            elif ch in ')]':
                depth -= 1
                if depth < 0:
                    break
            elif ch == '{' and depth == 0:
                start = j
                break
            elif ch in ';}' and depth == 0:
                break
            elif ch == '\n' and depth == 0 and not re.match(r'\s*(\{|->|where\b|async\b|throws\b|:|,)', blank[j:j + 300]) \
                    and blank[:j].rstrip()[-1:] not in (',', ':', '>', '&'):
                break
            j += 1
        if start is None:
            continue
        depth, k = 0, start
        while k < len(blank):
            depth += {'{': 1, '}': -1}.get(blank[k], 0)
            if depth == 0:
                break
            k += 1
        kind = 'type' if m.group('type') else 'function'
        name = m.group('tname') or m.group('fname') or m.group('vname') or 'init'
        if m.group('type') == 'extension':
            name = 'extension ' + name
        first = blank.count('\n', 0, m.start()) + 1
        yield kind, name, first, sum(1 for line in blank[start + 1:k].split('\n') if line.strip())


OLD_CODE = re.compile(r'^\s*(//+|#)\s*((let|var|func|return|import|guard|if|for|switch|case|def|final|const)\b.*[({=:;]|[\w.]+\(.*\)\s*;?$|\}\s*$|[\w.]+ = .+)')


COMMENT_LINE = re.compile(r'^(\s*)(///|//|#)(?!/)(.*)$')
# Lines that stand alone: empty, MARK/TODO, list items, code fences, `- Parameter`, headings, tool directives.
OWN_LINE = re.compile(r'^\s*($|MARK:|TODO|FIXME|HACK|XXX|[-*+] |\d+[.)] |```|#|!|swiftlint:|swift-|ignore|noqa|type:)')


def cut_comments(text, comments):
    """Runs of full-line comments with the same marker and indent: probably one comment cut into several lines."""
    lines, starts = text.splitlines(), {line for line, comment in comments if '\n' not in comment}
    run, runs, fenced = [], [], False
    for number, line in enumerate(lines, 1):
        m = COMMENT_LINE.match(line) if number in starts else None
        if m and m.group(3).strip().startswith('```'):
            fenced = not fenced
        joins = m and not fenced and not OWN_LINE.match(m.group(3))
        if joins and run and run[-1][1] == m.group(1, 2):
            run.append((number, m.group(1, 2)))
            continue
        if len(run) > 1:
            runs.append((run[0][0], len(run)))
        run = [(number, m.group(1, 2))] if joins else []
        if not m:
            fenced = False
    if len(run) > 1:
        runs.append((run[0][0], len(run)))
    return runs


def scan(paths):
    total = 0
    for path in files(paths):
        text, ext = read(path), os.path.splitext(path)[1]
        code, blank, comments = split(text, ext)
        lines = len(text.splitlines())
        found = []
        if lines > FILE_MAX:
            found.append(f'  file      {lines} lines')
        if ext in C_LIKE:
            for kind, name, first, length in blocks(blank):
                if length > (TYPE_MAX if kind == 'type' else FUNC_MAX):
                    found.append(f'  {kind:<9} {name} is {length} lines (line {first})')
        run_start = previous = None
        run = 0
        for line, comment in comments + [(-9, '')]:
            is_continued = previous is not None and line == previous + 1
            if not is_continued:
                if run > COMMENT_MAX:
                    found.append(f'  comment   {run} lines long (line {run_start})')
                run_start, run = line, 0
            run += 1 + comment.count('\n')
            previous = line + comment.count('\n')
            if re.search(r'\b(TODO|FIXME|HACK|XXX)\b', comment):
                found.append(f'  todo      line {line}: {comment.strip()[:80]}')
            elif not comment.startswith('///') and OLD_CODE.match(comment):
                found.append(f'  old code? line {line}: {comment.strip()[:80]}')
        for first, count in cut_comments(text, comments):
            found.append(f'  cut       {count} comment lines in a row, join if they are one comment (line {first})')
        total += 1
        if found:
            print(f'{os.path.relpath(path)}  ({lines} lines, {len(comments)} comments)')
            print('\n'.join(found))
    print(f'\n{total} files checked.')


def snapshot(paths):
    folder = tempfile.mkdtemp(prefix='refactor-')
    index = {}
    for number, path in enumerate(files(paths)):
        copy = f'{number}{os.path.splitext(path)[1]}'
        shutil.copyfile(path, os.path.join(folder, copy))
        index[path] = copy
    if not index:
        sys.exit('No source files found.')
    with open(os.path.join(folder, 'index.json'), 'w') as f:
        json.dump(index, f)
    print(folder)


def load(folder):
    with open(os.path.join(folder, 'index.json')) as f:
        return {path: os.path.join(folder, copy) for path, copy in json.load(f).items()}


def check_comments(folder):
    bad = 0
    for path, copy in load(folder).items():
        ext = os.path.splitext(path)[1]
        if not os.path.exists(path):
            print(f'MISSING {path}')
            bad += 1
            continue
        before, after = code_lines(copy, ext), code_lines(path, ext)
        if before != after:
            bad += 1
            print(f'CODE CHANGED {path}')
            print('\n'.join(list(difflib.unified_diff(before, after, 'before', 'after', lineterm='', n=0))[2:40]))
    print('Code changed in %d file(s).' % bad if bad else 'OK: only comments and blank lines changed.')
    sys.exit(1 if bad else 0)


def check_moves(folder, paths):
    old = load(folder)
    before, after = collections.Counter(), collections.Counter()
    for path, copy in old.items():
        before.update(line.strip() for line in code_lines(copy, os.path.splitext(path)[1]))
    now = {path for path in old if os.path.exists(path)} | set(files(paths))
    for path in now:
        after.update(line.strip() for line in code_lines(path, os.path.splitext(path)[1]))
    lost, added = before - after, after - before
    # The same line without `private`: listed apart, as the price of a split into files.
    opened = collections.Counter()
    for line in list(lost):
        public = re.sub(r'\b(?:private|fileprivate) ', '', line, count=1)
        count = min(lost[line], added[public]) if public != line else 0
        if count:
            opened[public] = count
            lost[line] -= count
            added[public] -= count
    lost, added = +lost, +added
    print(f'LESS PRIVATE: {sum(opened.values())} line(s)')
    for line, count in opened.items():
        print(f'  {count}x {line[:150]}')
    for title, lines in (('LOST', lost), ('ADDED', added)):
        print(f'{title}: {sum(lines.values())} line(s)')
        for line, count in lines.items():
            print(f'  {count}x {line[:150]}')
    print('\nExpected: imports, `extension X {`, closing braces, and access changes such as `private`. Explain anything else.')


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    command, args = sys.argv[1], sys.argv[2:]
    if command == 'scan':
        scan(args)
    elif command == 'snapshot':
        snapshot(args)
    elif command == 'comments':
        check_comments(args[0])
    elif command == 'moves':
        check_moves(args[0], args[1:])
    else:
        sys.exit(__doc__)
