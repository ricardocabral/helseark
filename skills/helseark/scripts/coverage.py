"""Report unstructured pages, uncoded results and citation gaps for one person."""
import argparse
import csv
from pathlib import Path

from history import current_with_coverage
from portable import Invalid, Record, load_record, render, require, safe
from validate import RecordAnalysis, analyze


def coverage(record: Record) -> dict:
    """Validate the selected record and report its coverage."""
    return _report(record, analyze(record, include_gaps=True))


def _report(record: Record, analysis: RecordAnalysis) -> dict:
    uncoded = []
    for resource in record.resources.values():
        if resource['resourceType'] == 'Observation':
            ref = 'Observation/' + resource['id']
            for i, node in enumerate([resource, *resource.get('component', [])]):
                if not any(c.get('system') and c.get('code') for c in node['code'].get('coding', [])):
                    uncoded.append(ref + '#' + ('/component/' + str(i - 1) if i else '') + '/code')
    pages = (record.manifest or {}).get('pages', [])
    return {'record': record.version, 'resources': len(record.resources), 'warnings': analysis.warnings,
            'pageCount': len(pages) if record.manifest else None,
            'pagesToReview': [{k: p[k] for k in ('page', 'coverage', 'quality')} for p in pages
                              if p['coverage'] != 'structured' or p['quality'] != 'text'],
            'uncoded': uncoded, 'withoutMachineEvidence': analysis.gaps}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--person', required=True)
    args = parser.parse_args()
    try:
        directory = safe(args.directory)
        if directory.name == 'records':
            reports = [_report(record, analysis)
                       for record, analysis in current_with_coverage(directory, args.person)]
        else:
            require(directory.parent.name == 'drafts', 'DRAFT_OR_RECORDS_REQUIRED')
            reports = [coverage(load_record(directory, args.person))]
        print(render({'reports': reports, 'humanReviewRequired': True}))
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, AttributeError, csv.Error, RecursionError) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'INVALID_INPUT'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
