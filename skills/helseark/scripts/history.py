"""Read approved complete imports and their explicit supersession chains."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from portable import (Invalid, Record, load_record, profile, read_bytes, read_json,
                      render, require, safe, schema, sha256)
from validate import RecordAnalysis, analyze, validate


def inventory(directory: Path) -> dict[str, str]:
    """Return exact file bindings for review. This makes no approval decision."""
    return {p.name: sha256(read_bytes(p)) for p in sorted(safe(directory).iterdir())
            if p.name != 'acceptance.json'}


def _history(
    records: Path, person: str, *, include_gaps: bool = False
) -> tuple[dict[str, Record], dict[str, str], dict[str, RecordAnalysis]]:
    records = safe(records)
    require(records.is_dir() and records.name == 'records', 'RECORDS_REQUIRED')
    profile(records.parent, person)
    reviewed, successor, analyses = {}, {}, {}
    for folder in sorted(records.iterdir()):
        if not safe(folder).is_dir():
            require(folder.name in ('README.md', '.DS_Store'), 'UNEXPECTED_RECORD_FILE')
            continue
        decision = read_json(folder / 'acceptance.json')
        require(schema('acceptance').is_valid(decision), 'INVALID_ACCEPTANCE')
        require(decision['personId'] == person and decision['record'] == folder.name, 'ACCEPTANCE_MISMATCH')
        require(decision['files'] == inventory(folder), 'REVIEWED_BYTES_CHANGED')
        record = load_record(folder, person)
        collect_gaps = include_gaps and folder.name not in successor
        analysis = analyze(record, include_gaps=collect_gaps)
        require('DRAFT_SCAFFOLD' not in analysis.warnings, 'DRAFT_SCAFFOLD')
        require('PAGE_PENDING' not in analysis.warnings, 'PENDING_COVERAGE')
        require('UNBOUND_SOURCE' not in analysis.warnings, 'UNBOUND_SOURCE')
        reviewed[folder.name] = record
        if collect_gaps:
            analyses[folder.name] = analysis
        if 'supersedes' in decision:
            old = decision['supersedes']
            require(old not in successor, 'CORRECTION_CONFLICT')
            successor[old] = folder.name
            analyses.pop(old, None)
    require(successor.keys() <= reviewed.keys(), 'MISSING_PREDECESSOR')
    # Each version has at most one predecessor and successor. Visit every
    # chain from its first member. Unvisited versions form cycles.
    seen = set()
    for version in reviewed.keys() - set(successor.values()):
        while version:
            seen.add(version)
            version = successor.get(version)
    require(len(seen) == len(reviewed), 'CORRECTION_CYCLE')
    return reviewed, successor, analyses


def history(records: Path, person: str) -> tuple[dict[str, Record], dict[str, str]]:
    reviewed, successor, _ = _history(records, person)
    return reviewed, successor


def _current(reviewed: dict[str, Record], successor: dict[str, str]) -> list[Record]:
    return [record for name, record in reviewed.items() if name not in successor]


def current(records: Path, person: str) -> list[Record]:
    return _current(*history(records, person))


def current_with_coverage(records: Path, person: str) -> list[tuple[Record, RecordAnalysis]]:
    """Verify every accepted version and return current records with evidence gaps."""
    reviewed, successor, analyses = _history(records, person, include_gaps=True)
    return [(record, analyses[record.version]) for record in _current(reviewed, successor)]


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
