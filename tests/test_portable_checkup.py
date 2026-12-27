"""Check the invented multi-domain draft through the offline portable validator."""
from decimal import Decimal
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills/helseark'
sys.path.insert(0, str(SKILL / 'scripts'))
from history import current, inventory
from portable import Invalid, load_record, render, source_path
from validate import validate


EXAMPLE = SKILL / 'examples/checkup'
DRAFT = EXAMPLE / 'drafts/combined'
PERSON = '55555555-5555-4555-8555-555555555555'


class PortableCheckupTests(unittest.TestCase):
    def setUp(self):
        self.record = load_record(DRAFT, PERSON)

    def members(self, kind, label=None):
        return [
            r for r in self.record.resources.values()
            if r['resourceType'] == kind and (label is None or r['code']['text'] == label)
        ]

    def dereference(self, reference):
        return self.record.resources[reference['reference']]

    def assert_quantity(self, quantity, token, unit, comparator=None):
        value = quantity['value']
        self.assertIn(type(value), (int, Decimal))
        self.assertEqual((str(value), quantity['unit'], quantity.get('comparator')),
                         (token, unit, comparator))

    def test_validator_checks_actual_draft(self):
        self.assertEqual(validate(self.record), ['IMPORT_ISSUES', 'MANUAL_CITATIONS_ONLY'])
        self.assertEqual(self.record.manifest['sourceUrl'], '../../sources/checkup.txt')
        self.assertFalse((EXAMPLE / 'records/combined').exists())

    def test_differential_retains_distinct_quantities_and_a_historical_repeat(self):
        by_date = {r['effectiveDateTime']: r for r in self.members('Observation', 'Neutrophils')}
        self.assertEqual(set(by_date), {'2026-04-18', '2025-10'})
        current = by_date['2026-04-18']
        historical = by_date['2025-10']
        self.assert_quantity(current['valueQuantity'], '3.40', '10*3/uL')
        self.assert_quantity(historical['valueQuantity'], '3.10', '10*3/uL')
        percent, = self.members('Observation', 'Neutrophils (%)')
        self.assert_quantity(percent['valueQuantity'], '54.0', '%')
        report, = self.members('DiagnosticReport', 'Checkup laboratory report')
        results = [self.dereference(r) for r in report['result']]
        self.assertIn(current, results)
        self.assertIn(percent, results)
        self.assertNotIn(historical, results)

    def test_collection_conditions_serology_and_reported_derivation(self):
        albumin, = self.members('Observation', '24-hour urine albumin')
        collection = self.dereference(albumin['specimen'])['collection']
        self.assertEqual(collection['collectedPeriod'], albumin['effectivePeriod'])
        self.assertEqual(albumin['effectivePeriod'], {
            'start': '2026-04-17T07:00:00-03:00', 'end': '2026-04-18T07:00:00-03:00',
        })
        self.assert_quantity(collection['duration'], '24', 'h')
        self.assert_quantity(collection['quantity'], '1650', 'mL')
        self.assert_quantity(albumin['valueQuantity'], '3.00', 'mg/24 h', '<')

        erythrocytes, = self.members('Observation', 'Erythrocytes')
        bacteria, = self.members('Observation', 'Bacteria')
        self.assertEqual(erythrocytes['specimen'], bacteria['specimen'])
        self.assert_quantity(erythrocytes['valueRange']['low'], '2', '/HPF')
        self.assert_quantity(erythrocytes['valueRange']['high'], '4', '/HPF')
        self.assertEqual(bacteria['valueCodeableConcept']['text'], 'rare')

        renin, = self.members('Observation', 'Plasma renin activity')
        conditional_ranges = {r['appliesTo'][0]['text']: r for r in renin['referenceRange']}
        self.assertEqual(set(conditional_ranges), {'Supine', 'upright'})
        for position, low, high in [('Supine', '0.20', '1.60'), ('upright', '0.50', '4.00')]:
            with self.subTest(position=position):
                self.assert_quantity(conditional_ranges[position]['low'], low, 'ng/mL/h')
                self.assert_quantity(conditional_ranges[position]['high'], high, 'ng/mL/h')
        self.assertNotIn('interpretation', renin)

        serology, = self.members('Observation', 'Rubella IgG index')
        self.assert_quantity(serology['valueQuantity'], '0.320', 'index')
        self.assertEqual(serology['interpretation'], [{'text': 'Non-reactive'}])

        non_hdl, = self.members('Observation', 'calculated non-HDL cholesterol')
        self.assert_quantity(non_hdl['valueQuantity'], '142.00', 'mg/dL')
        inputs = [self.dereference(r)['code']['text'] for r in non_hdl['derivedFrom']]
        self.assertEqual(inputs, ['Total cholesterol', 'HDL cholesterol'])

    def test_imaging_media_and_all_retained_attachments_survive_relocation(self):
        imaging, = self.members('DiagnosticReport', 'Renal ultrasound')
        self.assertEqual(imaging['conclusion'], 'No collecting system dilatation was reported.')
        by_side = {r['bodySite']['text']: r for r in map(self.dereference, imaging['result'])}
        self.assertEqual(set(by_side), {'Right kidney', 'Left kidney'})
        self.assert_quantity(by_side['Right kidney']['valueQuantity'], '10.40', 'cm')
        self.assert_quantity(by_side['Left kidney']['valueQuantity'], '10.10', 'cm')
        media, = imaging['media']
        self.assertEqual(media['comment'], 'Right kidney length view')
        content = self.dereference(media['link'])['content']
        self.assertEqual(content['url'], '../../sources/renal-still.png')

        doc, = self.members('DocumentReference')
        attachments = [item['attachment'] for item in doc['content']]
        self.assertEqual({a['url'] for a in attachments}, {
            '../../sources/checkup.txt', content['url'], '../../sources/unlabelled-frame.png',
        })
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory).resolve() / 'checkup'
            shutil.copytree(EXAMPLE, copy)
            relocated = copy / 'records/combined'
            relocated.parent.mkdir()
            shutil.copytree(copy / 'drafts/combined', relocated)
            self.assertEqual(validate(load_record(relocated, PERSON)), validate(self.record))
            for attachment in [*attachments, content]:
                url = attachment['url']
                self.assertEqual(source_path(relocated, url).read_bytes(),
                                 source_path(DRAFT, url).read_bytes())

    def test_stress_phases_spirometry_and_body_composition(self):
        stress, = self.members('DiagnosticReport', 'Treadmill stress test')
        peak, first, third = map(self.dereference, stress['result'])
        self.assertEqual(peak['code']['text'], 'Peak effort')
        self.assert_quantity(peak['component'][1]['valueQuantity'], '9.0', 'MET')
        for recovery, offset, pulse in [(first, '1', '121'), (third, '3', '101')]:
            self.assertEqual(recovery['effectiveDateTime'], '2026-04-18')
            offset_result, pulse_result = recovery['component']
            self.assertEqual(offset_result['code']['text'], 'Time since exercise ended')
            self.assert_quantity(offset_result['valueQuantity'], offset, 'min')
            self.assert_quantity(pulse_result['valueQuantity'], pulse, '/min')

        spirometry, = self.members('Observation', 'Baseline spirometry')
        composition, = self.members('Observation', 'Body composition')
        for observation, expected in [
            (spirometry, [('FEV1', '2.680', 'L'), ('FVC', '3.420', 'L'),
                          ('FEV1/FVC', '78.4', '%'), ('FEV1 (% predicted)', '95.0', '%')]),
            (composition, [('Body mass', '72.40', 'kg'), ('Body fat', '24.0', '%')]),
        ]:
            with self.subTest(label=observation['code']['text']):
                parts = {c['code']['text']: c['valueQuantity'] for c in observation['component']}
                self.assertEqual(set(parts), {label for label, _, _ in expected})
                for label, token, unit in expected:
                    self.assert_quantity(parts[label], token, unit)
        self.assertEqual(composition['method']['text'], 'bioelectrical impedance')

    def test_uncoded_count_queries_respect_markers_across_languages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / 'checkup'
            shutil.copytree(EXAMPLE, root)
            target = root / 'records/combined'
            shutil.copytree(root / 'drafts/combined', target)
            decision = dict(version=1, record='combined', personId=PERSON, date='2026-05-01',
                            reviewer='Synthetic reviewer', decision='approved', concerns=[],
                            files=inventory(target))
            (target / 'acceptance.json').write_text(json.dumps(decision))
            for term, units in [('Neutrófilos %', ['%']), ('Neutrófilos #', ['10*3/uL'] * 2),
                                ('Neutrófilos', ['%', '10*3/uL', '10*3/uL'])]:
                with self.subTest(term=term):
                    output = subprocess.check_output([
                        sys.executable, SKILL / 'scripts/query.py', target.parent,
                        '--person', PERSON, '--test', term, '--expand'])
                    rows = json.loads(output, parse_float=Decimal)['results']
                    self.assertCountEqual([row['observation']['valueQuantity']['unit'] for row in rows], units)

    def test_history_requires_both_images_to_remain_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / 'checkup'
            shutil.copytree(EXAMPLE, root)
            records = root / 'records'
            target = records / 'combined'
            shutil.copytree(root / 'drafts/combined', target)
            decision = dict(version=1, record='combined', personId=PERSON, date='2026-05-01',
                            reviewer='Synthetic reviewer', decision='approved', concerns=[],
                            files=inventory(target))
            (target / 'acceptance.json').write_text(json.dumps(decision))
            self.assertEqual(len(current(records, PERSON)), 1)
            for name in ('renal-still.png', 'unlabelled-frame.png'):
                with self.subTest(name=name):
                    image = root / 'sources' / name
                    original = image.read_bytes()
                    image.write_bytes(b'changed')
                    with self.assertRaisesRegex(Invalid, 'SOURCE_MISMATCH'):
                        current(records, PERSON)
                    image.write_bytes(original)

            manifest = target / 'import.json'
            data = json.loads(manifest.read_bytes())
            del data['additionalSources']
            manifest.write_text(json.dumps(data))
            decision['files'] = inventory(target)
            (target / 'acceptance.json').write_text(json.dumps(decision))
            with self.assertRaisesRegex(Invalid, 'UNBOUND_SOURCE'):
                current(records, PERSON)

    def test_observation_targets_in_query_coverage_and_overlap(self):
        panel, = self.members('Observation', 'Baseline spirometry')
        standalone, = self.members('Observation', '24-hour urine albumin')
        panel_ref = 'urn:uuid:' + panel['id']
        standalone_ref = 'urn:uuid:' + standalone['id']
        lab_report, = self.members('DiagnosticReport', 'Checkup laboratory report')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / 'checkup'
            shutil.copytree(EXAMPLE, root)
            draft = root / 'drafts/combined'
            records = root / 'records'
            accepted = records / 'combined'
            record = load_record(draft, PERSON)
            parts = record.resources[panel_ref]['component']
            for part in parts:
                part['code']['text'] = 'Spirometry ' + part['code']['text']
            parts[0]['code']['coding'] = [{'system': 'urn:local', 'code': 'A'}]
            del parts[2]['valueQuantity']
            del parts[3]['valueQuantity']
            parts[3]['dataAbsentReason'] = {'text': 'Not reported'}
            (draft / 'bundle.fhir.json').write_text(render(record.bundle), encoding='utf-8')

            shutil.copytree(draft, accepted)
            parts[1]['valueQuantity']['value'] = Decimal('3.42')
            accepted_standalone = record.resources[standalone_ref]
            for field in ('effectivePeriod', 'valueQuantity'):
                accepted_standalone[field] = dict(reversed(standalone[field].items()))
            (accepted / 'bundle.fhir.json').write_text(render(record.bundle), encoding='utf-8')
            decision = dict(version=1, record=accepted.name, personId=PERSON, date='2026-05-01',
                            reviewer='Synthetic reviewer', decision='approved', concerns=[],
                            files=inventory(accepted))
            (accepted / 'acceptance.json').write_text(render(decision), encoding='utf-8')
            original = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}

            def run(tool, *args):
                result = subprocess.run([sys.executable, '-B', SKILL / 'scripts' / (tool + '.py'),
                                         *args, '--person', PERSON], capture_output=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return json.loads(result.stdout, parse_float=Decimal)

            rows = {r['reference']: r for r in run('query', records)['results']}
            for ref in (panel_ref, standalone_ref):
                self.assertEqual(rows[ref]['matches'], [{'pointer': '/code', 'kind': 'all'}])
            text_match, = run('query', records, '--test', 'spirometry')['results']
            self.assertEqual(text_match['matches'], [
                {'pointer': pointer, 'kind': 'text'} for pointer in
                ('/code', '/component/0/code', '/component/1/code', '/component/2/code', '/component/3/code')
            ])
            self.assertEqual(text_match['observation'], rows[panel_ref]['observation'])
            coded, = run('query', records, '--code', 'A', '--system', 'urn:local')['results']
            self.assertEqual(coded['matches'], [{'pointer': '/component/0/code', 'kind': 'coding'}])
            albumin, = run('query', records, '--test', '24-hour urine albumin',
                           '--from', '2026-04-18', '--to', '2026-04-18')['results']
            self.assertEqual(albumin['matches'], [{'pointer': '/code', 'kind': 'text'}])
            self.assertEqual(albumin['observation']['effectivePeriod'], standalone['effectivePeriod'])
            self.assertEqual((albumin['datePrecision'], albumin['dateRelation']), ('period', 'overlap'))
            self.assertEqual(albumin['parents'], [
                {'reference': 'urn:uuid:' + lab_report['id'], 'pointer': '/result/2',
                 'code': lab_report['code'], 'status': lab_report['status']},
            ])

            report, = run('coverage', draft)['reports']
            panel_target, standalone_target = ('Observation/' + r['id'] for r in (panel, standalone))
            uncoded = [p for p in report['uncoded'] if p.partition('#')[0] in (panel_target, standalone_target)]
            self.assertEqual(uncoded, [
                standalone_target + '#/code',
                panel_target + '#/code',
                panel_target + '#/component/1/code',
                panel_target + '#/component/2/code',
                panel_target + '#/component/3/code',
            ])

            candidate, = run('duplicates', draft, '--records', records)['candidates']
            self.assertTrue(candidate['sameSource'])
            matches = candidate['possibleRepeatsOrConflicts']
            self.assertEqual([m for m in matches
                              if m['draft'].partition('#')[0] in (panel_ref, standalone_ref)], [
                {'draft': ref, 'record': ref, 'sameValueFields': same} for ref, same in (
                    (standalone_ref + '#', True),
                    (panel_ref + '#/component/0', True),
                    (panel_ref + '#/component/1', False),
                    (panel_ref + '#/component/3', True),
                )
            ])
            self.assertEqual({p: p.read_bytes() for p in root.rglob('*') if p.is_file()}, original)

    def test_answers_history_and_recommendation_keep_their_attribution(self):
        answers, = self.members('QuestionnaireResponse')
        self.assertEqual(self.dereference(answers['source'])['id'], PERSON)
        self.assertIs(answers['item'][0]['answer'][0]['valueBoolean'], False)
        self.assertEqual(answers['item'][1]['answer'][0]['valueString'], 'Walks to work most days.')

        history, = self.members('FamilyMemberHistory')
        self.assertEqual(history['relationship']['text'], 'sibling')
        self.assertEqual(history['condition'][0]['code']['text'], 'asthma')
        self.assertEqual(self.dereference(history['note'][0]['authorReference'])['id'], PERSON)
        self.assertEqual(self.members('Condition'), [])

        recommendation, = self.members('Communication')
        sender = self.dereference(recommendation['sender'])
        self.assertEqual(sender['name'][0]['text'], 'Casey Example')
        self.assertEqual(recommendation['payload'][0]['contentString'],
                         'Bring the previous spirometry report to the next visit.')
