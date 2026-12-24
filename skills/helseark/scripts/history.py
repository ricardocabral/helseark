"""Read approved complete imports and their explicit supersession chains."""
from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path

from portable import (Invalid, Record, load_record, profile, read_bytes, read_json,
                      render, require, safe, schema, sha256)
from validate import validate


def inventory(directory: Path) -> dict[str, str]:
    """Return exact file bindings for review. This makes no approval decision."""
    return {p.name: sha256(read_bytes(p)) for p in sorted(safe(directory).iterdir())
            if p.name != 'acceptance.json'}


def history(records: Path, person: str) -> tuple[dict[str, Record], dict[str, str]]:
    records = safe(records)
    require(records.is_dir() and records.name == 'records', 'RECORDS_REQUIRED')
    profile(records.parent, person)
    reviewed, successor = {}, {}
    for folder in sorted(records.iterdir()):
        if not safe(folder).is_dir():
            require(folder.name in ('README.md', '.DS_Store'), 'UNEXPECTED_RECORD_FILE')
            continue
        decision = read_json(folder / 'acceptance.json')
        require(schema('acceptance').is_valid(decision), 'INVALID_ACCEPTANCE')
        require(decision['personId'] == person and decision['record'] == folder.name, 'ACCEPTANCE_MISMATCH')
        date.fromisoformat(decision['date'])
        require(decision['files'] == inventory(folder), 'REVIEWED_BYTES_CHANGED')
        record = load_record(folder, person)
        warnings = validate(record)
        require('DRAFT_SCAFFOLD' not in warnings, 'DRAFT_SCAFFOLD')
        require('PAGE_PENDING' not in warnings, 'PENDING_COVERAGE')
        require('UNBOUND_SOURCE' not in warnings, 'UNBOUND_SOURCE')
        reviewed[folder.name] = record
        if 'supersedes' in decision:
            old = decision['supersedes']
            require(decision.get('reason') and old not in successor, 'CORRECTION_CONFLICT')
            successor[old] = folder.name
    require(successor.keys() <= reviewed.keys(), 'MISSING_PREDECESSOR')
    # Each version has at most one predecessor and successor. Visit every
    # chain from its first member. Unvisited versions form cycles.
    seen = set()
    for version in reviewed.keys() - set(successor.values()):
        while version:
            seen.add(version)
            version = successor.get(version)
    require(len(seen) == len(reviewed), 'CORRECTION_CYCLE')
    return reviewed, successor


def current(records: Path, person: str) -> list[Record]:
    reviewed, successor = history(records, person)
    return [record for name, record in reviewed.items() if name not in successor]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--person', required=True)
    parser.add_argument('--inventory', action='store_true', help='Print hashes for one selected draft only.')
    args = parser.parse_args()
    try:
        if args.inventory:
            require(args.directory.parent.name == 'drafts', 'DRAFT_REQUIRED')
            record = load_record(args.directory, args.person)
            print(render({'files': inventory(record.directory), 'warnings': validate(record),
                          'humanReviewRequired': True}))
        else:
            reviewed, successor = history(args.directory, args.person)
            print(render({'versions': [{'record': v, 'supersededBy': successor.get(v),
                                       'current': v not in successor} for v in reviewed]}))
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, AttributeError, csv.Error, RecursionError) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'INVALID_INPUT'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
