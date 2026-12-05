"""Exercise both caches across real linked worktrees and retained file versions."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from selected_stdio import Stdio

ZUSTAND = '0ea8be27db13019819fc1c0492e5b672dd7b6f4b'
MODES = ('lexical', 'declarations')


def source_check(binary, root, cache, marker, expected):
    env = dict(os.environ, ASTROGRAPH_NO_CACHE='0', ASTROGRAPH_CACHE_DIR=str(cache))
    paths = {}
    for mode in MODES:
        with Stdio(binary, root, env) as server:
            hits = server.call('search_code', dict(query=marker, mode=mode, limit=5))
            found = []
            for hit in hits:
                source = (root / hit['path']).read_bytes()
                start, end = hit['start_byte'], hit['end_byte']
                excerpt = hit['excerpt']
                assert excerpt.encode() == source[start:end]
                assert hit['start_line'] == 1 + source[:start].count(b'\n')
                assert hit['end_line'] == hit['start_line'] + len(excerpt.splitlines()) - 1
                if marker in excerpt:
                    found.append(hit['path'])
            assert found == ([expected] if expected else []), (mode, marker, found)
            paths[mode] = found
    return paths


def linked(binary, fixture, parent):
    database = parent / 'repo.git'
    subprocess.run(['git', 'clone', '--bare', '--no-local', '-q', fixture, database], check=True)
    records = []
    for storage in ('private', 'unavailable'):
        cache = parent / (storage + '-cache')
        if storage == 'private':
            cache.mkdir(mode=0o700)
        else:
            cache.write_text('non-directory')
        a, b = [parent / (storage + suffix) for suffix in ('-a', '-b')]
        for root in (a, b):
            subprocess.run(['git', '--git-dir', database, 'worktree', 'add', '-q',
                            '--detach', root, ZUSTAND], check=True)
        path, moved = 'src/probe.ts', 'src/moved.ts'

        def write(root, name, marker):
            (root / name).write_text(f'export function {marker}() {{ return "é"; }}\n')

        def check(root, phase, marker, expected=None):
            paths = source_check(binary, root, cache, marker, expected)
            records.append(dict(storage=storage, phase=phase, paths=paths))

        write(a, path, 'pinaaaa')
        write(b, path, 'pinbbbb')
        check(a, 'original', 'pinaaaa', path)
        check(b, 'other-original', 'pinbbbb', path)
        check(b, 'other-isolation', 'pinaaaa')
        before = (a / path).stat()
        write(a, path, 'pincccc')
        os.utime(a / path, ns=(before.st_atime_ns, before.st_mtime_ns))
        after = (a / path).stat()
        assert (after.st_mtime_ns, after.st_size) == (before.st_mtime_ns, before.st_size)
        check(a, 'same-size-mtime', 'pincccc', path)
        check(a, 'old-gone', 'pinaaaa')
        (a / path).rename(a / moved)
        check(a, 'renamed', 'pincccc', moved)
        (a / moved).unlink()
        check(a, 'deleted', 'pincccc')
        write(a, moved, 'pindddd')
        check(a, 'replacement', 'pindddd', moved)
        check(a, 'replaced-old', 'pincccc')
        check(b, 'other-still-current', 'pinbbbb', path)
        check(b, 'other-no-leak', 'pindddd')
        if storage == 'unavailable':
            assert cache.read_text() == 'non-directory'
    return records


def churn(binary, parent):
    root, cache = parent / 'root', parent / 'churn-cache'
    root.mkdir()
    cache.mkdir(mode=0o700)
    path = root / 'view.ts'
    records = []
    for version in [*range(33), None, 0, 1, 0]:
        if version is None:
            path.unlink()
        else:
            path.write_text(f'export const lookup = () => "{version}";\n')
        source_check(binary, root, cache, 'lookup', path.name if version is not None else None)
        counts = {}
        for mode, query in [('lexical', 'SELECT COUNT(*) FROM passages'),
                            ('declarations', 'SELECT COUNT(*) FROM declarations')]:
            db_file = cache / f'{mode}-v1.sqlite3'
            db = sqlite3.connect(f'{db_file.as_uri()}?mode=ro', uri=True)
            try:
                counts[mode] = dict(rows=db.execute(query).fetchone()[0], bytes=db_file.stat().st_size)
            finally:
                db.close()
        records.append(dict(version=version, database=counts))
    return records


if __name__ == '__main__':
    import hashlib

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('zustand_repo', type=Path)
    args = parser.parse_args()
    binary = args.binary.resolve()
    with tempfile.TemporaryDirectory() as temp:
        parent = Path(temp).resolve()
        print(json.dumps(dict(binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                              zustand_revision=ZUSTAND, linked=linked(binary, args.zustand_repo.resolve(), parent),
                              churn=churn(binary, parent)), indent=2))
