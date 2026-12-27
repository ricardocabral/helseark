"""Validate a selected portable draft or record locally. No file is modified."""
from __future__ import annotations

import argparse
import csv
import io
import re
from dataclasses import dataclass
from datetime import date, datetime
from functools import cache
from pathlib import Path

from jsonschema import Draft6Validator

from clinical_tokens import QUANTITY_RULES, contains_quantity, has_local_clock, parse_quantity
from portable import (MAX_SOURCE, SKILL_ROOT, Invalid, Record, at, decode, load_record,
                      read_bytes, read_json, render, require, safe, sha256, source_path, walk)


@cache
def fhir() -> dict:
    return read_json(SKILL_ROOT / 'definitions/fhir-r4-json-schema/fhir.schema.json')


@cache
def validator(kind: str):
    require(kind in fhir()['discriminator']['mapping'], 'UNKNOWN_FHIR_RESOURCE')
    return Draft6Validator(dict(fhir(), **{'$ref': '#/definitions/' + kind}))


def _ordered_period(start: str, end: str) -> bool:
    """Compare only shared calendar precision unless both endpoints specify a zone."""
    if 'T' not in start or 'T' not in end:
        precision = min(len(start), len(end))
        return start[:precision] <= end[:precision]

    def instant(value: str) -> tuple[datetime, str, str]:
        # Keep FHIR leap seconds and arbitrary fractional precision outside datetime.
        zone = 'Z' if value.endswith('Z') else value[-6:]
        try:
            minute = datetime.fromisoformat(value[:16] + zone)
        except ValueError:
            raise Invalid('INVALID_DATE') from None
        seconds, _, fraction = value[17:-len(zone)].partition('.')
        return minute, seconds, fraction.rstrip('0')

    return instant(start) <= instant(end)


def _check_result_links(resource: dict, record: Record) -> None:
    members = ('Observation', 'QuestionnaireResponse', 'MolecularSequence')
    for field, expected in (
        ('result', ('Observation',)), ('specimen', ('Specimen',)), ('hasMember', members),
        ('derivedFrom', (*members, 'DocumentReference', 'ImagingStudy', 'Media')),
        ('media', ('Media',)),
    ):
        refs = resource.get(field, [])
        if isinstance(refs, dict):
            refs = [refs]  # Observation.specimen is singular.
        for item in refs:
            ref = item['link'] if field == 'media' else item
            if field == 'specimen' and 'reference' not in ref and ref.get('display'):
                require(ref.get('type', 'Specimen') in (
                    'Specimen', 'http://hl7.org/fhir/StructureDefinition/Specimen'), 'REFERENCE_TYPE')
                continue
            target = record.resources.get(ref.get('reference'))
            require(target, 'UNRESOLVED_REFERENCE')
            require(target is not resource, 'SELF_REFERENCE')
            require(target['resourceType'] in expected, 'REFERENCE_TYPE')


def check_resource(resource: dict, record: Record) -> None:
    kind = resource['resourceType']
    require(validator(kind).is_valid(resource), 'FHIR_SCHEMA')
    if kind in ('Observation', 'DiagnosticReport', 'DocumentReference', 'MedicationStatement',
                'Immunization', 'QuestionnaireResponse', 'FamilyMemberHistory', 'RiskAssessment',
                'Procedure', 'Encounter', 'MedicationRequest', 'Questionnaire'):
        require(resource.get('status'), 'STATUS_REQUIRED')
    for pointer, obj in walk(resource):
        key = pointer.rsplit('/', 1)[-1]
        if isinstance(obj, (list, dict)):
            require(obj, 'FHIR_EMPTY')
        if isinstance(obj, str) and (key.endswith(('Date', 'DateTime', 'Instant'))
                                     or key in ('start', 'end', 'issued', 'date', 'recorded', 'authored',
                                                'authoredOn', 'creation', 'lastUpdated')):
            require(obj == obj.strip(), 'INVALID_DATE')
            parts = obj.split('T', 1)[0].split('-')
            try:
                date(*(int(x) for x in parts + ['1'] * (3 - len(parts))))
            except (ValueError, TypeError, OverflowError):
                raise Invalid('INVALID_DATE') from None
        if not isinstance(obj, dict):
            continue
        if isinstance(obj.get('start'), str) and isinstance(obj.get('end'), str):
            require(_ordered_period(obj['start'].strip(), obj['end'].strip()), 'INVALID_PERIOD')
        # A primitive and its _extension occupy the same FHIR choice.
        keys = {k.removeprefix('_') for k in obj}
        for stem in ('value', 'effective', 'collected', 'fastingStatus', 'occurrence', 'deceased',
                     'medication', 'performed', 'onset', 'abatement', 'multipleBirth', 'reported'):
            fields = [k for k in keys if k.startswith(stem) and k[len(stem):][:1].isupper()]
            if stem == 'value' and 'dataAbsentReason' in obj:
                fields.append('dataAbsentReason')
            require(len(fields) <= 1, 'CHOICE_CONFLICT')
        if 'low' in obj or 'high' in obj:
            lo, hi = obj.get('low', {}), obj.get('high', {})
            require('comparator' not in lo and 'comparator' not in hi, 'RANGE_COMPARATOR')
            if 'value' in lo and 'value' in hi:
                require(all(lo.get(k) == hi.get(k) for k in ('system', 'code', 'unit'))
                        and lo['value'] <= hi['value'], 'INVALID_RANGE')
        if 'referenceRange' in obj:
            require(all({'text', 'low', 'high'} & bounds.keys() for bounds in obj['referenceRange']),
                    'EMPTY_RANGE')
        if 'denominator' in obj:
            require(obj['denominator'].get('value') != 0, 'ZERO_DENOMINATOR')
        if key.endswith('Quantity') or key in ('low', 'high', 'numerator', 'denominator'):
            require('code' not in obj or 'system' in obj, 'MISSING_UNIT_SYSTEM')
            require('comparator' not in obj or 'value' in obj, 'MISSING_BOUND')
    if kind in ('Observation', 'DiagnosticReport'):
        _check_result_links(resource, record)


def sources(record: Record, warnings: set) -> dict:
    """Index attachments by resource and digest, never by a supplied external path."""
    found = {}
    retained = {}
    m = record.manifest
    if m:
        primary = source_path(record.directory, m['sourceUrl'])
        media = m['mediaType'].split(';')[0].strip().lower()
    for resource in record.resources.values():
        if resource['resourceType'] != 'DocumentReference':
            continue
        for item in resource['content']:
            attachment = item['attachment']
            require('data' not in attachment and 'url' in attachment, 'SOURCE_PATH')
            path = source_path(record.directory, attachment['url'])
            if path not in retained:
                retained[path] = sha256(read_bytes(path, MAX_SOURCE))
            if m and path == primary:
                require(attachment.get('contentType', media).split(';')[0].strip().lower() == media,
                        'SOURCE_MISMATCH')
            found['DocumentReference/' + resource['id'], retained[path]] = path
    require(found, 'MISSING_SOURCE')
    # Attachment URLs in Media, reports and other resources must use retained files.
    for pointer, item in walk(record.bundle):
        if isinstance(item, dict) and isinstance(item.get('url'), str) and 'resourceType' not in item:
            url = item['url']
            if ('contentType' in item or url.startswith('../../sources/') or
                    re.search(r'/(?:\w*Attachment|attachment|document|form|image|photo|content|presentedForm)(?:/\d+)?$', pointer)):
                require(source_path(record.directory, url) in retained, 'MISSING_SOURCE')
    bound = set()
    if m:
        for source in (m, *m.get('additionalSources', [])):
            path = source_path(record.directory, source['sourceUrl'])
            require(path not in bound and retained.get(path) == source['sourceSha256'], 'SOURCE_MISMATCH')
            bound.add(path)
        for i, page in enumerate(m['pages'], 1):
            require(page['page'] == i, 'PAGE_SEQUENCE')
            if page['coverage'] != 'structured':
                warnings.add('PAGE_' + page['coverage'].upper())
                if page['coverage'] != 'pending':
                    require(page.get('reason'), 'COVERAGE_REASON_REQUIRED')
            if page['quality'] != 'text':
                warnings.add('PAGE_QUALITY_REVIEW')
        if media == 'application/pdf':
            require(m['pages'], 'MISSING_PAGES')
        if m['issues']:
            warnings.add('IMPORT_ISSUES')
    else:
        warnings.add('NO_IMPORT_MANIFEST')
    if record.evidence:
        for item in record.evidence['entries']:
            if item['kind'] == 'source':
                key = item['sourceDocument'], item['sourceSha256']
                require(key in found, 'SOURCE_MISMATCH')
                bound.add(found[key])
    if retained.keys() - bound:
        warnings.add('UNBOUND_SOURCE')
    return found


def retained_pages(record: Record) -> tuple[str, dict] | None:
    """Check opt-in page retention even when all citations are handwritten."""
    path = safe(record.directory / 'pages.json')
    manifest = record.manifest or {}
    expected = manifest.get('extractionSha256')
    if not path.exists():
        require(not expected, 'MISSING_PDF_EVIDENCE')
        return None
    data = read_bytes(path)
    digest = sha256(data)
    require(not expected or expected == digest, 'PDF_EVIDENCE_MISMATCH')
    artifact = decode(data)
    require(isinstance(artifact, dict) and isinstance(artifact.get('pages'), list)
            and 1 <= len(artifact['pages']) <= 500, 'PDF_EVIDENCE_MISMATCH')
    if expected:
        require(manifest['mediaType'].split(';')[0].strip().lower() == 'application/pdf'
                and artifact.get('sourceSha256') == manifest['sourceSha256']
                and isinstance(artifact.get('extraction'), dict)
                and len(artifact['pages']) == len(manifest['pages']), 'PDF_EVIDENCE_MISMATCH')
    for number, page in enumerate(artifact['pages'], 1):
        require(isinstance(page, dict) and type(page.get('page')) is int and page['page'] == number
                and type(page.get('rotation')) is int and page['rotation'] in (0, 90, 180, 270)
                and isinstance(page.get('text'), str), 'PDF_EVIDENCE_MISMATCH')
    return digest, artifact


def check_locator(item: dict, path: Path, record: Record, warnings: set, cache: dict,
                  pages: tuple[str, dict] | None) -> None:
    loc, quote = item['locator'], item['quote']
    kind = loc['kind']
    numeric = item.get('transformation', {}).get('rule') in QUANTITY_RULES
    if kind == 'csv-cell':
        key = (path, loc['delimiter'])
        if key not in cache:
            reader = csv.DictReader(io.StringIO(read_bytes(path).decode('utf-8-sig')), delimiter=loc['delimiter'])
            require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), 'CSV_COLUMNS')
            cache[key] = list(reader)
        require(loc['row'] <= len(cache[key]) and cache[key][loc['row'] - 1].get(loc['column']) == quote,
                'QUOTE_MISMATCH')
    elif kind == 'json-pointer':
        if path not in cache:
            cache[path] = decode(read_bytes(path))
        value = at(cache[path], loc['pointer']) if loc['pointer'] else cache[path]
        text = value if isinstance(value, str) else render(value)
        require(quote == text if numeric else quote in text, 'QUOTE_MISMATCH')
    elif kind == 'pdf-page':
        box = loc.get('bbox')
        require(box is None or (0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1), 'INVALID_BBOX')
        if record.manifest and item['sourceSha256'] == record.manifest['sourceSha256']:
            require(loc['page'] <= len(record.manifest['pages']), 'INVALID_PAGE')
        if pages is None:
            warnings.add('PDF_QUOTE_UNCHECKED')
            return
        digest, artifact = pages
        require(loc['page'] <= len(artifact['pages']), 'PDF_EVIDENCE_MISMATCH')
        if 'extraction' in artifact:
            require(artifact['extraction'] == item['extraction'], 'PDF_PROVENANCE_MISMATCH')
        page = artifact['pages'][loc['page'] - 1]
        require(digest == loc['extractionSha256'] and artifact.get('sourceSha256') == item['sourceSha256']
                and page['rotation'] == loc['pageRotationApplied']
                and (contains_quantity(page['text'], quote) if numeric else quote in page['text']),
                'PDF_EVIDENCE_MISMATCH')
    else:
        require(loc['start'] < loc['end'], 'INVALID_SPAN')
        warnings.add('TEXT_QUOTE_UNCHECKED')


def check_evidence(record: Record, files: dict, warnings: set, gaps: list[str] | None) -> None:
    pages = retained_pages(record)
    if record.evidence is None:
        warnings.add('MANUAL_CITATIONS_ONLY')
        if gaps is None:
            return
        entries = []
    else:
        entries = record.evidence['entries']
        require(any(e['kind'] == 'source' for e in entries), 'EMPTY_EVIDENCE')
    resources = {r['resourceType'] + '/' + r['id']: r for r in record.resources.values()}
    covered, cache = set(), {}
    for item in entries:
        require('target' in item, 'TARGET_REQUIRED')
        target = item['target']
        ref = target['reference']
        require(ref in resources, 'INVALID_TARGET')
        if item['kind'] == 'source':
            key = item['sourceDocument'], item['sourceSha256']
            require(key in files, 'SOURCE_MISMATCH')
            check_locator(item, files[key], record, warnings, cache, pages)
            if has_local_clock(item['quote']):
                warnings.add('DATE_TIMEZONE_UNKNOWN')
        rule = item.get('transformation', {}).get('rule', '')
        token = None
        if rule in QUANTITY_RULES:
            token = parse_quantity(item['quote'], rule)
            require(token, 'SOURCE_TOKEN_MISMATCH')
        elif rule == 'explicit-subject-v1':
            require(item['quote'] == record.person, 'PERSON_MISMATCH')
        elif rule:
            warnings.add('TRANSFORMATION_REVIEW')
        for pointer in target['pointers']:
            for suffix, value in walk(at(resources[ref], pointer)):
                if isinstance(value, (dict, list)):
                    continue
                field = pointer + suffix
                if item['kind'] == 'generated':
                    require(field == '/id' or (ref.startswith('DocumentReference/') and
                            re.fullmatch(r'/status|/content/\d+/attachment/(url|contentType|title)', field)),
                            'GENERATED_CLINICAL_EVIDENCE')
                covered.add((ref, field))
                if token and field.endswith('/valueInteger'):
                    require(token.matches_value(value) and not token.unit and not token.comparator,
                            'SOURCE_TOKEN_MISMATCH')
                if token and field.endswith('/value'):
                    require(token.matches_value(value), 'SOURCE_TOKEN_MISMATCH')
                    parent = at(resources[ref], field[:-6])
                    require(parent.get('comparator') == token.comparator and
                            (not token.unit or parent.get('unit') == token.unit), 'SOURCE_TOKEN_MISMATCH')
                if token and field.endswith('/comparator'):
                    require(value == token.comparator, 'SOURCE_TOKEN_MISMATCH')
                if token and field.endswith('/unit'):
                    require(value == token.unit, 'SOURCE_TOKEN_MISMATCH')
    for ref, resource in resources.items():
        for pointer, value in walk(resource):
            if isinstance(value, (dict, list)) or pointer == '/resourceType' or (ref, pointer) in covered:
                continue
            if record.evidence is not None:
                warnings.add('MANUAL_FIELD_REVIEW')
            if gaps is not None and pointer != '/id':
                gaps.append(ref + '#' + pointer)


@dataclass
class RecordAnalysis:
    warnings: list[str]
    gaps: list[str]


def analyze(record: Record, *, include_gaps: bool = False) -> RecordAnalysis:
    """Validate a record and return warnings and any requested evidence gaps."""
    warnings = set()
    require(validator('Bundle').is_valid(record.bundle), 'BUNDLE_SCHEMA')
    for resource in record.resources.values():
        check_resource(resource, record)
    for filename in ('evidence.md', 'review.md'):
        note = read_bytes(record.directory / filename).strip()
        require(note, 'EMPTY_NOTE')
        if note.startswith((b'# Citations pending', b'# Unreviewed draft')):
            warnings.add('DRAFT_SCAFFOLD')
    files = sources(record, warnings)
    gaps: list[str] = []
    check_evidence(record, files, warnings, gaps if include_gaps else None)
    return RecordAnalysis(sorted(warnings), gaps)


def validate(record: Record) -> list[str]:
    """Raise Invalid for failed checks. Return sorted validation warnings."""
    return analyze(record).warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--person', required=True)
    args = parser.parse_args()
    try:
        record = load_record(args.directory, args.person)
        warnings = validate(record)
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, AttributeError, csv.Error, RecursionError) as exc:
        print(render({'valid': False, 'error': str(exc) if isinstance(exc, Invalid) else 'INVALID_INPUT'}))
        return 2
    print(render({'valid': True, 'humanReviewRequired': True, 'resources': len(record.resources),
                  'warnings': warnings}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
