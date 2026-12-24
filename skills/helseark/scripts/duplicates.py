"""Find review candidates between one draft and the same person's current records."""
import argparse
import csv
from pathlib import Path
import re
import subprocess
import unicodedata

from history import current
from inspect_pdf import poppler
from portable import (MAX_SOURCE, Invalid, Record, load_record, read_bytes, render,
                      require, safe, sha256, source_path)
from validate import validate


def documents(record: Record, inspect: bool) -> tuple[set, set]:
    hashes, signatures = set(), set()
    for resource in record.resources.values():
        if resource['resourceType'] != 'DocumentReference':
            continue
        for item in resource['content']:
            path = source_path(record.directory, item['attachment']['url'])
            data = read_bytes(path, MAX_SOURCE)
            hashes.add(sha256(data))
            if inspect and data.startswith(b'%PDF-'):
                text = poppler(['pdftotext', '-layout', '-enc', 'UTF-8'], path)
                signatures.update(re.findall(r'assinatura\s+digital[^\n]{0,60}?\b([a-f0-9]{24,})\b',
                                             text.casefold()))
    return hashes, signatures


def keys(code: dict) -> set:
    labels = {(c['system'], c['code']) for c in code.get('coding', []) if c.get('system') and c.get('code')}
    if code.get('text', '').strip():
        text = unicodedata.normalize('NFD', code['text'].casefold())
        labels.add(('text', ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())))
    return labels


def measurements(record: Record):
    for url, obs in record.resources.items():
        if obs['resourceType'] != 'Observation':
            continue
        day = obs.get('effectiveDateTime') or obs.get('effectiveInstant')
        when = day[:10] if day else obs.get('effectivePeriod')
        for i, node in enumerate([obs, *obs.get('component', [])]):
            pointer = f'/component/{i-1}' if i else ''
            unit = node.get('valueQuantity', {}).get('unit')
            yield url + '#' + pointer, keys(node['code']), when, unit, node


def compare(draft: Record, accepted: list[Record], inspect: bool = False) -> list[dict]:
    """Keep every source and measurement distinct. Never merge on similarity."""
    validate(draft)
    hashes, signatures = documents(draft, inspect)
    index = {}
    for ref, labels, when, unit, node in measurements(draft):
        for label in labels:
            index.setdefault((label, render(when), unit), []).append((ref, node))
    result = []
    for other in accepted:
        require(other.person == draft.person, 'PERSON_MISMATCH')
        past, printed = documents(other, inspect)
        shared = len(signatures & printed)
        matches = {}
        for ref, labels, when, unit, node in measurements(other):
            if not when:
                continue
            for label in labels:
                for target, candidate in index.get((label, render(when), unit), []):
                    def values(item):
                        return {k: v for k, v in item.items() if k.startswith('value') or k == 'dataAbsentReason'}
                    matches[target, ref] = {'draft': target, 'record': ref,
                                            'sameValueFields': values(node) == values(candidate)}
                    require(len(matches) <= 10000, 'TOO_MANY_CANDIDATES')
        if hashes & past or shared or matches:
            result.append({'version': other.version, 'sameSource': bool(hashes & past),
                           'sharedPrintedIdentifiers': shared, 'possibleRepeatsOrConflicts': list(matches.values())})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('draft', type=Path)
    parser.add_argument('--records', type=Path, required=True)
    parser.add_argument('--person', required=True)
    parser.add_argument('--compare-pdf', action='store_true', help='Compare printed signature identifiers via Poppler.')
    args = parser.parse_args()
    try:
        draft = load_record(args.draft, args.person)
        require(draft.directory.parent.name == 'drafts' and
                safe(args.records) == draft.directory.parent.parent / 'records', 'RECORD_LOCATION')
        records = current(args.records, args.person)
        matches = compare(draft, records, args.compare_pdf)
        print(render({'recordsChecked': len(records), 'candidates': matches, 'humanReviewRequired': True}))
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, AttributeError, csv.Error,
            subprocess.SubprocessError, RecursionError) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'INVALID_INPUT'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
