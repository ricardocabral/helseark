"""Query accepted invented records through the standalone CLI."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator

SKILL = Path(__file__).resolve().parents[1] / 'skills/helseark'
SCRIPTS = SKILL / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from portable import at, read_json, render, sha256

PERSON = '11111111-1111-4111-8111-111111111111'
SUBJECT = {'reference': 'urn:uuid:' + PERSON}
PANEL = '44444444-4444-4444-8444-444444444444'
MEMBER = '55555555-5555-4555-8555-555555555555'
SPECIMEN = '66666666-6666-4666-8666-666666666666'
REPORT = '77777777-7777-4777-8777-777777777777'
RESULT_SCHEMA = read_json(SKILL / 'schemas/portable/query-result.schema.json')


class PortableQueryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for folder in ('sources', 'drafts', 'records'):
            shutil.copytree(SKILL / 'examples' / folder, self.root / folder)
        shutil.copyfile(SKILL / 'examples/profile.fhir.json', self.root / 'profile.fhir.json')
        self.records = self.root / 'records'

    def copy_draft(self, name='first-import'):
        destination = self.records / name
        shutil.copytree(self.root / 'drafts/first-import', destination)
        return destination

    def approve_fixture(self, directory, **correction):
        decision = dict(version=1, personId=PERSON, record=directory.name, decision='approved',
                        reviewer='Invented Reviewer', date='2026-03-01', concerns=[], **correction)
        decision['files'] = {p.name: sha256(p.read_bytes()) for p in directory.iterdir()
                             if p.name != 'acceptance.json'}
        (directory / 'acceptance.json').write_text(render(decision), encoding='utf-8')

    def query(self, *options, person=PERSON, error=None):
        cmd = [sys.executable, str(SCRIPTS / 'query.py'), str(self.records), '--person', person, *options]
        run = subprocess.run(cmd, capture_output=True, cwd=self.root)
        self.assertEqual(run.returncode, 2 if error else 0, run.stderr or run.stdout)
        self.assertFalse(run.stderr)
        result = json.loads(run.stdout, parse_float=Decimal)
        if error:
            self.assertEqual(result, {'error': error})
        else:
            Draft202012Validator(RESULT_SCHEMA).validate(result)
        return result

    def test_review_and_unchanged_archive(self):
        self.assertEqual(self.query()['results'], [])
        folder = self.copy_draft()
        self.query(error='FILE_REQUIRED')
        self.approve_fixture(folder)
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        out = self.query('--test', 'C-RÉACTIVE PrOtEiN', '--from', '2026-02-15', '--to', '2026-02-15')
        self.assertEqual(out['searched'], ['first-import'])
        self.assertIsNone(out['retrieval'])
        row, = out['results']
        self.assertEqual(row['matches'], [{'pointer': '/code', 'kind': 'text'}])
        self.assertEqual((row['datePrecision'], row['dateRelation']), ('month', 'overlap'))
        observation = row['observation']
        self.assertEqual(observation['effectiveDateTime'], '2026-02')
        self.assertEqual(observation['status'], 'final')
        self.assertEqual(str(observation['valueQuantity']['value']), '0.050')
        self.assertEqual(observation['valueQuantity']['comparator'], '<')
        item, = (item for item in row['evidence'] if item.get('quote') == '<0,050 mg/L')
        self.assertEqual(at(observation, item['target']['pointers'][1]), '<')
        self.assertEqual(item['locator']['column'], 'result')
        source, = out['sources']['first-import']
        self.assertEqual(item['sourceDocument'], 'DocumentReference/' + source['id'])
        self.assertEqual(source['content'][0]['attachment']['url'], '../../sources/source.csv')
        self.assertEqual(self.query('--from', '2026-03')['results'], [])
        self.query(person=PANEL, error='PERSON_MISMATCH')
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        (folder / 'review.md').write_text('changed', encoding='utf-8')
        self.query(error='REVIEWED_BYTES_CHANGED')

    def test_optional_retrieval_of_multilingual_names_and_aliases(self):
        self.approve_fixture(self.copy_draft())
        for term in ('proteina c reativa', 'hs-crp'):
            with self.subTest(term=term):
                self.assertEqual(self.query('--test', term)['results'], [])
                out = self.query('--test', term, '--expand')
                row, = out['results']
                self.assertEqual(row['matches'], [{'pointer': '/code', 'kind': 'vocabulary-retrieval-only'}])
                self.assertEqual(row['observation']['code'], {'text': 'C-reactive protein'})
                self.assertEqual(out['retrieval']['purpose'], 'retrieval-only')
                self.assertIn('30522-7', out['retrieval']['codes'])

    def test_expansion_finds_aliases_in_components_and_keeps_their_source(self):
        folder = self.copy_draft()
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        panel = bundle['entry'][1]['resource']
        panel['component'] = [{'code': {'text': 'mau colesterol'}}]
        source = self.root / 'sources' / 'component.csv'
        source.write_text('label\nmau colesterol\n', encoding='utf-8')
        document = dict(resourceType='DocumentReference', id=REPORT, status='current', subject=SUBJECT,
                        content=[{'attachment': {'url': '../../sources/component.csv', 'contentType': 'text/csv'}}])
        bundle['entry'].append({'fullUrl': 'urn:uuid:' + REPORT, 'resource': document})
        path.write_text(render(bundle), encoding='utf-8')
        evidence_path = folder / 'evidence.json'
        evidence = read_json(evidence_path)
        citation = {
            'kind': 'source', 'sourceDocument': 'DocumentReference/' + REPORT,
            'target': {'reference': 'Observation/' + panel['id'], 'pointers': ['/component/0/code/text']},
            'quote': 'mau colesterol', 'sourceSha256': sha256(source.read_bytes()),
            'locator': {'kind': 'csv-cell', 'row': 1, 'column': 'label', 'delimiter': ','},
        }
        evidence['entries'].append(citation)
        evidence_path.write_text(render(evidence), encoding='utf-8')
        self.approve_fixture(folder)

        self.assertEqual(self.query('--test', 'LDL cholesterol')['results'], [])
        out = self.query('--test', 'LDL cholesterol', '--expand')
        row, = out['results']
        self.assertEqual(row['matches'], [{'pointer': '/component/0/code', 'kind': 'vocabulary-retrieval-only'}])
        self.assertIn('mau colesterol', out['retrieval']['terms'])
        self.assertIn(citation, row['evidence'])
        self.assertIn(document, out['sources'][row['record']])
        self.assertEqual(row['observation'], panel)

    def test_expansion_cannot_override_explicit_loinc_with_a_shared_label(self):
        folder = self.copy_draft()
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        bundle['entry'][1]['resource']['component'] = [
            {'code': {'text': 'Lymphocytes', 'coding': [{'system': 'http://loinc.org', 'code': code},
                                                       {'system': 'urn:local', 'code': 'shared'}]}}
            for code in ('731-0', '736-9')
        ]
        path.write_text(render(bundle), encoding='utf-8')
        self.approve_fixture(folder)
        for marker, index in (('#', 0), ('%', 1)):
            with self.subTest(marker=marker):
                row, = self.query('--test', 'Linfócitos ' + marker, '--expand')['results']
                self.assertEqual(row['matches'], [{'pointer': f'/component/{index}/code',
                                                   'kind': 'vocabulary-retrieval-only'}])
        self.assertEqual(self.query('--test', 'Linfócitos #', '--expand', '--code', 'shared')['results'], [])
        self.assertEqual(self.query('--test', 'Linfócitos #', '--expand', '--system', 'urn:local')['results'], [])
        row, = self.query('--test', 'Linfócitos #', '--expand', '--system', 'http://loinc.org')['results']
        self.assertEqual(row['matches'], [{'pointer': '/component/0/code', 'kind': 'vocabulary-retrieval-only'}])

    def test_bilingual_search_and_uncoded_query_use_component_markers(self):
        folder = self.copy_draft()
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        panel = dict(resourceType='Observation', id=PANEL, subject=SUBJECT, status='final',
                     code={'text': 'Invented panel'}, valueQuantity={'value': 25, 'unit': '%'})
        panel['component'] = [
            {'code': {'text': 'Lymphocytes'}, 'valueQuantity': {'value': 25, 'unit': '%'}},
            {'code': {'text': 'Lymphocytes'}, 'valueQuantity': {'value': 1500, 'unit': '/mm³'}},
            {'code': {'text': 'Lymphocytes'}},
            {'code': {'text': 'Lymphocytes (%)'}},
            {'code': {'text': 'Lymphocytes #'}, 'valueQuantity': {'value': 10, 'unit': '%'}},
            {'code': {'text': 'Lymphocytes (#)'}},
            {'code': {'text': 'Lymphocytes'}, 'valueQuantity': {'value': 1, 'unit': 'mg/L'}},
        ]
        bundle['entry'].append({'fullUrl': 'urn:uuid:' + PANEL, 'resource': panel})
        path.write_text(render(bundle), encoding='utf-8')
        self.approve_fixture(folder)

        manifest = (SKILL / 'vocabulary/manifest.json').read_bytes()
        cases = [
            ('Linfócitos %', [('736-9', 'NFr')], True, [0, 3]),
            ('Linfócitos #', [('731-0', 'NCnc')], False, [1, 5]),
            ('Linfócitos', [('731-0', 'NCnc'), ('736-9', 'NFr')], True, range(7)),
            ('Lymphocytes%', [('736-9', 'NFr')], False, [0, 3]),
            ('Lymphocytes#', [('731-0', 'NCnc')], False, [1, 5]),
            ('Unknown synthetic term', [], False, []),
        ]
        for term, candidates, has_alias, indices in cases:
            with self.subTest(term=term):
                raw = subprocess.check_output([sys.executable, SCRIPTS / 'terminology.py',
                                               'search', '--text', term])
                search = json.loads(raw)
                self.assertEqual([(item['code'], item['axes']['property']) for item in search['candidates']],
                                 candidates)
                self.assertTrue(search['human_review_required'])
                aliases = {alias['id']: alias for item in search['candidates'] for alias in item['alias_matches']}
                self.assertEqual(len(aliases), int(has_alias))
                for alias in aliases.values():
                    self.assertEqual(alias['term'].casefold(), term.casefold())
                    self.assertEqual(alias['source'], {'name': 'Helseark', 'metric': 'LYMPHOCYTES'})
                    self.assertEqual(alias['review_status'], 'retrieval_only')
                self.assertEqual(search['catalog']['manifest_sha256'], hashlib.sha256(manifest).hexdigest())
                self.assertFalse(search['truncated'])

                out = self.query('--test', term, '--expand')
                metadata = out['retrieval']
                self.assertEqual(metadata['purpose'], 'retrieval-only')
                self.assertEqual(metadata['codes'], [code for code, _ in candidates])
                self.assertEqual(metadata['catalog'], search['catalog'])
                self.assertEqual(metadata['aliasIds'], sorted(aliases))
                self.assertFalse(metadata['truncated'])
                if indices:
                    row, = out['results']
                    self.assertIn('Lymphocytes', metadata['terms'])
                    self.assertEqual(row['observation'], panel)
                    self.assertEqual(row['matches'], [
                        {'pointer': f'/component/{index}/code', 'kind': 'vocabulary-retrieval-only'}
                        for index in indices
                    ])
                else:
                    self.assertEqual(metadata['terms'], [])
                    self.assertEqual(out['results'], [])

        row, = self.query('--test', 'Lymphocytes #', '--expand')['results']
        self.assertEqual(row['matches'], [
            {'pointer': '/component/1/code', 'kind': 'vocabulary-retrieval-only'},
            {'pointer': '/component/4/code', 'kind': 'text'},
            {'pointer': '/component/5/code', 'kind': 'vocabulary-retrieval-only'},
        ])

    def test_other_person_in_unmatched_record_blocks_the_entire_query(self):
        self.approve_fixture(self.copy_draft())
        folder = self.copy_draft('another-import')
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        bundle['entry'][1]['resource']['subject'] = {'reference': 'urn:uuid:' + MEMBER}
        path.write_text(render(bundle), encoding='utf-8')
        self.approve_fixture(folder)
        self.query('--from', '2030', error='PERSON_MISMATCH')

    def test_correction_head_and_date_bounds(self):
        self.approve_fixture(self.copy_draft())
        correction = self.copy_draft('corrected')
        bundle = correction / 'bundle.fhir.json'
        bundle.write_text(bundle.read_text(encoding='utf-8').replace('"2026-02"', '"2026"'), encoding='utf-8')
        self.approve_fixture(correction, supersedes='first-import', reason='Invented correction')
        out = self.query('--from', '2026', '--to', '2026')
        self.assertEqual(out['searched'], ['corrected'])
        row, = out['results']
        self.assertEqual((row['record'], row['datePrecision'], row['dateRelation']),
                         ('corrected', 'year', 'contained'))
        self.query('--from', '2026-02-29', error='INVALID_DATE')
        self.query('--from', '2027', '--to', '2026', error='INVALID_DATE_RANGE')
        self.query('--expand', error='EXPANSION_REQUIRES_TEST')

    def test_timestamps_use_written_dates_and_open_periods_can_overlap(self):
        folder = self.copy_draft()
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        observation = bundle['entry'][1]['resource']
        observation['effectiveDateTime'] = '2026-02-28T23:45:00-03:00'
        other = dict(resourceType='Observation', id=MEMBER, subject=SUBJECT, status='final',
                     code={'text': 'Open period'}, effectivePeriod={'start': '2026-02-27'})
        bundle['entry'].append({'fullUrl': 'urn:uuid:' + MEMBER, 'resource': other})
        path.write_text(render(bundle), encoding='utf-8')
        self.approve_fixture(folder)

        stamp, period = self.query('--from', '2026-02-28', '--to', '2026-02-28')['results']
        self.assertEqual((stamp['datePrecision'], stamp['dateRelation']), ('timestamp', 'contained'))
        self.assertEqual(stamp['observation']['effectiveDateTime'], '2026-02-28T23:45:00-03:00')
        self.assertEqual((period['datePrecision'], period['dateRelation']), ('period', 'overlap'))
        self.assertEqual(period['observation']['effectivePeriod'], {'start': '2026-02-27'})
        self.assertEqual(self.query('--from', '2026-03', '--to', '2026-03')['results'], [period])

    def test_partial_period_end_includes_leap_day_and_timing_stays_unknown(self):
        folder = self.copy_draft()
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        for rid, fields in ((PANEL, {'effectivePeriod': {'end': '2024-02'}}),
                            (MEMBER, {'effectiveTiming': {'event': ['2023-01-01']}})):
            observation = dict(resourceType='Observation', id=rid, subject=SUBJECT, status='final',
                               code={'text': 'Invented measure'}, **fields)
            bundle['entry'].append({'fullUrl': 'urn:uuid:' + rid, 'resource': observation})
        path.write_text(render(bundle), encoding='utf-8')
        self.approve_fixture(folder)
        period, timing = self.query('--from', '2024-02-29', '--to', '2024-02')['results']
        self.assertEqual((period['datePrecision'], period['dateRelation']), ('period', 'overlap'))
        self.assertEqual((timing['datePrecision'], timing['dateRelation']), ('timing', 'unknown'))
        self.assertEqual(self.query('--from', '2024-03', '--to', '2024')['results'], [timing])

    def test_ordered_period_across_offsets_covers_both_written_dates(self):
        folder = self.copy_draft()
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        period = {'start': '2026-03-01T00:30:00+02:00', 'end': '2026-02-28T23:00:00Z'}
        observation = dict(resourceType='Observation', id=PANEL, subject=SUBJECT, status='final',
                           code={'text': 'Across offsets'}, effectivePeriod=period)
        bundle['entry'].append({'fullUrl': 'urn:uuid:' + PANEL, 'resource': observation})
        path.write_text(render(bundle))
        self.approve_fixture(folder)
        for day in ('2026-02-28', '2026-03-01'):
            row, = self.query('--test', 'Across offsets', '--from', day, '--to', day)['results']
            self.assertEqual(row['dateRelation'], 'overlap')
            self.assertEqual(row['observation']['effectivePeriod'], period)

    def test_components_members_and_context_filters(self):
        folder = self.copy_draft()
        path = folder / 'bundle.fhir.json'
        bundle = read_json(path)
        for rid, kind, fields in (
            (SPECIMEN, 'Specimen', {'type': {'text': 'Sôro'}}),
            (PANEL, 'Observation', {
                'status': 'preliminary', 'code': {'text': 'Invented panel'},
                'effectivePeriod': {'start': '2026-01-20', 'end': '2026-02-10'},
                'method': {'text': 'Técnica A'}, 'specimen': {'reference': 'urn:uuid:' + SPECIMEN},
                'hasMember': [{'reference': 'urn:uuid:' + MEMBER}],
                'component': [{
                    'code': {'text': 'Analíte A', 'coding': [{'system': 'urn:local', 'code': 'A'},
                                                            {'system': 'urn:other', 'code': 'B', 'display': 'Other'}]},
                    'valueQuantity': {'value': Decimal('1.2300'), 'unit': 'mg/L'},
                    'referenceRange': [{'high': {'value': Decimal('3.00'), 'unit': 'mg/L'}}]
                }]
            }),
            (MEMBER, 'Observation', {
                'status': 'entered-in-error', 'code': {'text': 'Analíte A'},
                'method': {'text': 'Técnica B'}, 'dataAbsentReason': {'text': 'Invalidated'}
            }),
            (REPORT, 'DiagnosticReport', {
                'status': 'final', 'code': {'text': 'Invented report'},
                'result': [{'reference': 'urn:uuid:' + MEMBER}]
            })
        ):
            resource = dict(resourceType=kind, id=rid, subject=SUBJECT, **fields)
            bundle['entry'].append({'fullUrl': 'urn:uuid:' + rid, 'resource': resource})
        path.write_text(render(bundle), encoding='utf-8')
        self.approve_fixture(folder)

        filters = ('--test', 'analite a', '--from', '2026-02', '--to', '2026-02')
        panel, member = self.query(*filters)['results']
        self.assertEqual(panel['matches'], [{'pointer': '/component/0/code', 'kind': 'text'}])
        self.assertEqual((panel['datePrecision'], panel['dateRelation']), ('period', 'overlap'))
        self.assertEqual(panel['specimen']['id'], SPECIMEN)
        self.assertEqual(panel['observation']['status'], 'preliminary')
        component, = panel['observation']['component']
        self.assertEqual(str(component['valueQuantity']['value']), '1.2300')
        self.assertEqual(str(component['referenceRange'][0]['high']['value']), '3.00')
        self.assertEqual((member['datePrecision'], member['dateRelation']), ('unknown', 'unknown'))
        self.assertEqual(member['observation']['status'], 'entered-in-error')
        self.assertEqual(member['observation']['dataAbsentReason'], {'text': 'Invalidated'})
        self.assertEqual([(p['reference'], p['pointer']) for p in member['parents']],
                         [('urn:uuid:' + PANEL, '/hasMember/0'), ('urn:uuid:' + REPORT, '/result/0')])
        self.assertEqual(self.query(*filters, '--method', 'tecnica a', '--specimen', 'SORO')['results'], [panel])
        self.assertEqual(self.query(*filters, '--method', 'tecnica b')['results'], [member])
        coded, = self.query('--code', 'A', '--system', 'urn:local')['results']
        self.assertEqual(coded['matches'], [{'pointer': '/component/0/code', 'kind': 'coding'}])
        self.assertEqual(self.query('--code', 'A', '--system', 'urn:other')['results'], [])
        self.assertEqual(self.query('--code', 'A', '--test', 'Other')['results'], [])
        self.assertEqual(self.query('--test', 'analite a', '--from', '2026-03')['results'], [member])


if __name__ == '__main__':
    unittest.main()
