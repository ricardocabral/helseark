"""Query accepted invented records through the standalone CLI."""
from decimal import Decimal
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/helseark/scripts'
sys.path.insert(0, str(SCRIPTS))
from portable import at, read_json, render, sha256

PERSON = '11111111-1111-4111-8111-111111111111'
SUBJECT = {'reference': 'urn:uuid:' + PERSON}
PANEL = '44444444-4444-4444-8444-444444444444'
MEMBER = '55555555-5555-4555-8555-555555555555'
SPECIMEN = '66666666-6666-4666-8666-666666666666'
REPORT = '77777777-7777-4777-8777-777777777777'
RESULT_SCHEMA = read_json(ROOT / 'schemas/portable/query-result.schema.json')


class PortableQueryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for folder in ('sources', 'drafts', 'records'):
            shutil.copytree(ROOT / 'examples' / folder, self.root / folder)
        shutil.copyfile(ROOT / 'examples/profile.fhir.json', self.root / 'profile.fhir.json')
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
                                                            {'system': 'urn:other', 'code': 'B'}]},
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
        self.assertEqual(self.query('--test', 'analite a', '--from', '2026-03')['results'], [member])


if __name__ == '__main__':
    unittest.main()
