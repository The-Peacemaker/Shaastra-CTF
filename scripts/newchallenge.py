#!/usr/bin/env python3
"""Scaffold a new challenge folder under writeups/<category>/<slug>/.

Example:
  python scripts/newchallenge.py web "Login Bypass"
  python scripts/newchallenge.py crypto "RSA Warmup" --points 300
"""
import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

CATEGORIES = {'web', 'crypto', 'pwn', 'rev', 'forensics', 'misc', 'osint', 'blockchain'}

TEMPLATE = """# {name}

- **Category:** {category}
- **Points:** {points}
- **Solver(s):** TBD
- **Status:** WORKING
- **Flag:** TBD
- **Files / URL:** TBD
- **Started:** {started}

## Description

What the challenge gave us.

## Recon / observations

Commands run and what we actually saw.

## Hypothesis

What we think the bug is.

## Solve

```text

```

Final solver script: `solve.py` (put it in this folder when done).

## Dead ends

What we tried that did not work.
"""


def slugify(name: str) -> str:
    s = re.sub(r'[^A-Za-z0-9]+', '-', name.strip().lower()).strip('-')
    return s or 'challenge'


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('category', help='web | crypto | pwn | rev | forensics | misc | osint | blockchain')
    ap.add_argument('name', help='challenge name')
    ap.add_argument('--points', default='TBD')
    ap.add_argument('--root', default='writeups', help='writeups root (default: writeups)')
    args = ap.parse_args(argv)

    category = args.category.strip().lower()
    if category not in CATEGORIES:
        print(f'warning: unknown category {category!r} (expected one of {sorted(CATEGORIES)})', file=sys.stderr)

    slug = slugify(args.name)
    folder = Path(args.root) / category / slug
    readme = folder / 'README.md'
    if readme.exists():
        print(f'error: {readme} already exists', file=sys.stderr)
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    started = datetime.now().astimezone().isoformat(timespec='minutes')
    readme.write_text(TEMPLATE.format(name=args.name, category=category, points=args.points, started=started),
                      encoding='utf-8')
    print(f'created {readme}')
    print('remember to add a row to notes/challenges.md')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
