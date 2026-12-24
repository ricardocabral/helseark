"""Report unstructured pages, uncoded results and citation gaps for one person."""
import argparse
import csv
from pathlib import Path

from history import current
from portable import Invalid, Record, at, load_record, render, require, safe, walk
from validate import validate


def coverage(record: Record) -> dict:
    warnings = validate(record)
    gaps, uncoded, cited = [], [], set()
    by_ref = {r['resourceType'] + '/' + r['id']: r for r in record.resources.values()}
    for entry in (record.evidence or {}).get('entries', []):
        target = entry['target']
        ref = target['reference']
        for pointer in target['pointers']:
            for suffix, _ in walk(at(by_ref[ref], pointer)):
                cited.add((ref, pointer + suffix))
    for ref, resource in by_ref.items():
        if resource['resourceType'] == 'Observation':
            for i, node in enumerate([resource, *resource.get('component', [])]):
                if not any(c.get('system') and c.get('code') for c in node['code'].get('coding', [])):
                    uncoded.append(ref + '#' + ('/component/' + str(i - 1) if i else '') + '/code')
        for pointer, value in walk(resource):
            if (not isinstance(value, (list, dict)) and pointer not in ('/resourceType', '/id')
                    and (ref, pointer) not in cited):
                gaps.append(ref + '#' + pointer)
    pages = (record.manifest or {}).get('pages', [])
    return {'record': record.version, 'resources': len(by_ref), 'warnings': warnings,
            'pageCount': len(pages) if record.manifest else None,
            'pagesToReview': [{k: p[k] for k in ('page', 'coverage', 'quality')} for p in pages
                              if p['coverage'] != 'structured' or p['quality'] != 'text'],
            'uncoded': uncoded, 'withoutMachineEvidence': gaps}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--person', required=True)
    args = parser.parse_args()
    try:
        directory = safe(args.directory)
        if directory.name == 'records':
            items = current(directory, args.person)
        else:
            require(directory.parent.name == 'drafts', 'DRAFT_OR_RECORDS_REQUIRED')
            items = [load_record(directory, args.person)]
        print(render({'reports': [coverage(r) for r in items], 'humanReviewRequired': True}))
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, AttributeError, csv.Error, RecursionError) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'INVALID_INPUT'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
