'''Audit symbolic links under a directory tree.'''

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Iterable


FIELDS = ('path', 'target', 'absolute', 'broken')


def read_target(path: Path) -> str | None:
    try:
        return os.readlink(path)
    except OSError:
        return None


def inspect_link(path: Path) -> dict[str, object] | None:
    target = read_target(path)
    if target is None:
        return None
    absolute = os.path.isabs(target)
    try:
        broken = not path.exists()
    except OSError:
        broken = True
    if not absolute and not broken:
        return None
    return {
        'path': str(path),
        'target': target,
        'absolute': absolute,
        'broken': broken,
    }


def scan(root: Path) -> list[dict[str, object]]:
    root = Path(root)
    records: list[dict[str, object]] = []
    if root.is_symlink():
        record = inspect_link(root)
        if record:
            records.append(record)
    for current, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(current)
        for dirname in list(dirnames):
            candidate = base / dirname
            if candidate.is_symlink():
                record = inspect_link(candidate)
                if record:
                    records.append(record)
                dirnames.remove(dirname)
        for filename in filenames:
            candidate = base / filename
            if candidate.is_symlink():
                record = inspect_link(candidate)
                if record:
                    records.append(record)
    records.sort(key=lambda item: str(item['path']))
    return records


def as_json(root: Path, records: list[dict[str, object]]) -> str:
    payload = {
        'root': str(root),
        'count': len(records),
        'links': records,
    }
    return json.dumps(payload, indent=2, sort_keys=False)


def as_text(records: Iterable[dict[str, object]]) -> str:
    lines = []
    for record in records:
        flags = []
        if record['broken']:
            flags.append('broken')
        if record['absolute']:
            flags.append('absolute')
        lines.append('{} -> {} [{}]'.format(record['path'], record['target'], ','.join(flags)))
    return chr(10).join(lines)


def write_csv(path: Path, records: list[dict[str, object]]) -> None:
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='linkaudit',
        description='Report broken and absolute symlinks under a root.',
    )
    parser.add_argument('root', nargs='?', default='.', help='directory to scan')
    parser.add_argument('--json', action='store_true', help='emit JSON')
    parser.add_argument('--csv', metavar='PATH', help='write CSV report')
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser()
    if not root.exists() and not root.is_symlink():
        print(f'linkaudit: root does not exist: {root}', file=sys.stderr)
        return 2
    if not root.is_dir() and not root.is_symlink():
        print(f'linkaudit: root is not a directory: {root}', file=sys.stderr)
        return 2
    records = scan(root)
    if args.csv:
        try:
            write_csv(Path(args.csv).expanduser(), records)
        except OSError as exc:
            print(f'linkaudit: cannot write csv: {exc}', file=sys.stderr)
            return 2
    if args.json:
        print(as_json(root, records))
    elif not args.csv:
        output = as_text(records)
        if output:
            print(output)
    return 1 if records else 0


if __name__ == '__main__':
    raise SystemExit(main())
