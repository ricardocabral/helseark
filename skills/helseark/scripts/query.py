"""Query current, reviewed portable Observations for one selected person."""
from __future__ import annotations

import argparse
from calendar import monthrange
from collections import defaultdict
import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import re
import unicodedata

import terminology
from history import current
from portable import Invalid, Record, render, require

LOINC = 'http://loinc.org'
DAY = re.compile(r'[0-9]{4}(?:-[0-9]{2}){0,2}')


def bounds(value: str) -> tuple[date, date]:
    """Return inclusive calendar bounds for a day, month or year."""
    require(bool(DAY.fullmatch(value)), 'INVALID_DATE')
    parts = [int(part) for part in value.split('-')]
    year, month, day = (parts + [1, 1])[:3]
    try:
        first = date(year, month, day)
    except ValueError:
        raise Invalid('INVALID_DATE') from None
    if len(parts) == 1:
        return first, date(year, 12, 31)
    if len(parts) == 2:
        return first, date(year, month, monthrange(year, month)[1])
    return first, first


def effective(resource: dict, start: date, end: date) -> tuple[str, str] | None:
    """Classify the effective time without changing the original FHIR value."""
    for field in ('effectiveDateTime', 'effectiveInstant'):
        if value := resource.get(field):
            day, _, clock = value.partition('T')
            first, last = bounds(day)
            precision = 'timestamp' if clock else {4: 'year', 7: 'month', 10: 'day'}[len(day)]
            break
    else:
        if 'effectivePeriod' in resource:
            period = resource['effectivePeriod']
            lower, upper = period.get('start'), period.get('end')
            if not (lower or upper):
                return 'period', 'unknown'
            first = bounds(lower.partition('T')[0])[0] if lower else date.min
            last = bounds(upper.partition('T')[0])[1] if upper else date.max
            # Validation orders instants. Offset changes can reverse the written dates.
            if first > last:
                first, last = last, first
            precision = 'period'
        else:
            return ('timing' if 'effectiveTiming' in resource else 'unknown'), 'unknown'
    if first > end or last < start:
        return None
    return precision, 'contained' if start <= first and last <= end else 'overlap'


def normalized(value: str) -> str:
    plain = ''.join(c for c in unicodedata.normalize('NFKD', value.casefold())
                    if not unicodedata.combining(c))
    return ' '.join(plain.split())


def labels(concept: dict, codings: list[dict] | None = None) -> list[str]:
    if codings is None:
        codings = concept.get('coding', [])
    return [concept.get('text', '')] + [c.get('display', '') for c in codings]


def matches_text(text: str, names: list[str]) -> bool:
    return any(text in normalized(name) for name in names)


@dataclass
class Expansion:
    metadata: dict
    codes: set[str]
    terms: set[frozenset[str]]
    counts: set[str]
    explicit_absolute: bool


def expansion(test: str) -> Expansion:
    """Load local discovery candidates without assigning record codes."""
    found = terminology.search(text=test, limit=100, include_terms=True)
    codes, aliases = set(), set()
    names = set(found['terms'])
    for candidate in found['candidates']:
        codes.add(candidate['code'])
        aliases.update(alias['id'] for alias in candidate['alias_matches'])
        # Fraction components such as Lymphocytes/Leukocytes may be printed
        # as just Lymphocytes with the percentage in valueQuantity.
        axis = candidate['axes']
        if axis['system'] == 'Bld' and axis['property'] == 'NFr':
            names.add(axis['component'].removesuffix('/Leukocytes'))
    metadata = {'purpose': 'retrieval-only', 'catalog': found['catalog'],
                'codes': sorted(codes), 'terms': sorted(names), 'aliasIds': sorted(aliases),
                'truncated': found['truncated']}
    axes = [candidate['axes'] for candidate in found['candidates']]
    counts = {axis['property'] for axis in axes}
    if not counts <= {'NCnc', 'NFr'} or any(axis['system'] != 'Bld' for axis in axes):
        counts = set()
    terms = {frozenset(terminology.tokens(name)) for name in names}
    return Expansion(metadata, codes, terms, counts, explicit_absolute='#' in test)


def matches_expansion(target: dict, codings: list[dict], names: list[str],
                      expanded: Expansion) -> bool:
    """A shared label cannot override a LOINC code, even after filtering."""
    if not expanded.codes:
        return False
    concept = target['code']
    if any(c.get('system') == LOINC and c.get('code') for c in concept.get('coding', [])):
        return any(c.get('system') == LOINC and c.get('code') in expanded.codes for c in codings)
    labels = [frozenset(terminology.tokens(name)) for name in names if name]
    if not expanded.counts:
        return any(tokens in expanded.terms for tokens in labels)
    # Shared aliases such as “Neutrophils” can describe either quantity.
    # Inspect all labels and the unit on this component, never its panel.
    quantity = target.get('valueQuantity', {})
    units = {normalized(quantity[key]) for key in ('unit', 'code') if quantity.get(key)}
    markers = set().union(*labels)
    fraction = bool((units | markers) & {'%', 'percent', 'percentage', 'percentual', 'pct'})
    absolute = bool(markers & {'#', 'absolute', 'absoluto', 'absolutos', 'abs'}) or any(
        re.fullmatch(r'(?:10[*^]?[0-9]+|cells|celulas|#|k)?/(?:[uμ]?l|mm3)', unit) for unit in units)
    if expanded.counts == {'NFr'} and (not fraction or absolute):
        return False
    if expanded.counts == {'NCnc'} and (fraction or (expanded.explicit_absolute and not absolute)):
        return False
    return any(tokens in expanded.terms or tokens - {'%', '#'} in expanded.terms for tokens in labels)


def results(record: Record, args: argparse.Namespace, start: date, end: date,
            expanded: Expansion | None) -> list[dict]:
    parents, evidence = defaultdict(list), defaultdict(list)
    for reference, resource in record.resources.items():
        field = {'Observation': 'hasMember', 'DiagnosticReport': 'result'}.get(resource['resourceType'])
        if field:
            for i, member in enumerate(resource.get(field, [])):
                if child := member.get('reference'):
                    parents[child].append({'reference': reference, 'pointer': f'/{field}/{i}',
                                           'code': resource.get('code', {}),
                                           'status': resource['status']})
    for item in (record.evidence or {}).get('entries', []):
        evidence[item['target']['reference']].append(item)
    rows = []
    for reference, resource in record.resources.items():
        if resource['resourceType'] != 'Observation':
            continue
        when = effective(resource, start, end)
        if when is None:
            continue
        specimen_ref = resource.get('specimen', {})
        specimen = record.resources.get(specimen_ref.get('reference'), {})
        if args.method and not matches_text(args.method, labels(resource.get('method', {}))):
            continue
        if args.specimen and not matches_text(
                args.specimen, labels(specimen.get('type', {})) + [specimen_ref.get('display', '')]):
            continue
        targets = [('/code', resource)]
        if args.test or args.code or args.system:
            targets.extend((f'/component/{i}/code', component)
                           for i, component in enumerate(resource.get('component', [])))
        matches = []
        for pointer, target in targets:
            concept = target.get('code', {})
            codings = [c for c in concept.get('coding', [])
                       if (args.code is None or c.get('code') == args.code)
                       and (args.system is None or c.get('system') == args.system)]
            if (args.code or args.system) and not codings:
                continue
            names = labels(concept, codings)
            if not args.test:
                kind = 'coding' if args.code or args.system else 'all'
            elif matches_text(args.test, names):
                kind = 'text'
            elif expanded and matches_expansion(target, codings, names, expanded):
                kind = 'vocabulary-retrieval-only'
            else:
                continue
            matches.append({'pointer': pointer, 'kind': kind})
        if matches:
            rows.append({'record': record.version, 'reference': reference, 'observation': resource,
                         'matches': matches, 'datePrecision': when[0], 'dateRelation': when[1],
                         'specimen': specimen or None, 'parents': parents[reference],
                         'evidence': evidence['Observation/' + resource['id']]})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('records', type=Path)
    parser.add_argument('--person', required=True)
    parser.add_argument('--test')
    parser.add_argument('--expand', action='store_true', help='Use the bundled multilingual vocabulary for retrieval.')
    parser.add_argument('--code')
    parser.add_argument('--system')
    parser.add_argument('--from', dest='start')
    parser.add_argument('--to', dest='end')
    parser.add_argument('--method')
    parser.add_argument('--specimen')
    args = parser.parse_args()
    try:
        require(all(value is None or value.strip() for value in
                    (args.test, args.code, args.system, args.start, args.end, args.method, args.specimen)),
                'EMPTY_FILTER')
        require(not args.expand or args.test, 'EXPANSION_REQUIRES_TEST')
        start = bounds(args.start)[0] if args.start else date.min
        end = bounds(args.end)[1] if args.end else date.max
        require(start <= end, 'INVALID_DATE_RANGE')
        for name in ('test', 'method', 'specimen'):
            if (value := getattr(args, name)) is not None:
                require(bool(normalized(value)), 'EMPTY_FILTER')
                setattr(args, name, normalized(value))
        expanded = expansion(args.test) if args.expand else None
        rows, searched, sources = [], [], {}
        for record in current(args.records, args.person):
            searched.append(record.version)
            if found := results(record, args, start, end, expanded):
                rows.extend(found)
                sources[record.version] = [r for r in record.resources.values()
                                           if r['resourceType'] == 'DocumentReference']
        output = render({'version': 1, 'personId': args.person, 'searched': searched,
                         'retrieval': expanded.metadata if expanded else None,
                         'results': rows, 'sources': sources})
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, AttributeError, csv.Error, RecursionError) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'INVALID_INPUT'}))
        return 2
    print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
