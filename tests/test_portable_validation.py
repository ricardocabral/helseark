"""Read-only probes on invented drafts, independent of the experimental CLI."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills/helseark'
SCRIPTS = SKILL / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from portable import Invalid, load_record, read_json, render, sha256
from validate import validate

PERSON = '11111111-1111-4111-8111-111111111111'


class PortableValidationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for folder in ('sources', 'drafts'):
            shutil.copytree(SKILL / 'examples' / folder, self.root / folder)
        shutil.copyfile(SKILL / 'examples/profile.fhir.json', self.root / 'profile.fhir.json')
        self.draft = self.root / 'drafts/first-import'
        self.file = self.draft / 'bundle.fhir.json'
        self.evidence = self.draft / 'evidence.json'

    def check(self):
        return validate(load_record(self.draft, PERSON))

    def test_actual_example_and_bilingual_draft(self):
        self.assertIn('NO_IMPORT_MANIFEST', self.check())
        bilingual = SKILL / 'examples/terminology/drafts/bilingual-ldl'
        self.assertIn('MANUAL_FIELD_REVIEW', validate(load_record(bilingual, '44444444-4444-4444-8444-444444444444')))

    def assert_coverage(self, warnings, gaps):
        result = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'coverage.py'), self.draft,
                                 '--person', PERSON], capture_output=True, cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertTrue(output['humanReviewRequired'])
        report, = output['reports']
        self.assertEqual(report['warnings'], warnings)
        self.assertEqual(report['warnings'], self.check())
        self.assertEqual(report['withoutMachineEvidence'], gaps)

    def test_coverage_distinguishes_ids_and_expands_parent_evidence(self):
        observation = 'Observation/22222222-2222-4222-8222-222222222222'
        baseline = ['NO_IMPORT_MANIFEST', 'TRANSFORMATION_REVIEW']
        self.assert_coverage(baseline, [])

        evidence = read_json(self.evidence)
        entries = evidence['entries']
        missing = ['MANUAL_FIELD_REVIEW', *baseline]
        for pointer, gaps in [('/id', []), ('/status', [observation + '#/status'])]:
            with self.subTest(pointer=pointer):
                remaining = [entry for entry in entries if entry['target'] != {
                    'reference': observation, 'pointers': [pointer]}]
                self.evidence.write_text(render(dict(evidence, entries=remaining)))
                self.assert_coverage(missing, gaps)

        quantity = next(entry for entry in entries if entry.get('locator', {}).get('column') == 'result')
        quantity['target']['pointers'] = ['/valueQuantity']
        self.evidence.write_text(render(evidence))
        self.assert_coverage(baseline, [])

    def test_coverage_lists_ordered_gaps_for_handwritten_citations(self):
        self.evidence.unlink()
        patient = 'Patient/' + PERSON
        observation = 'Observation/22222222-2222-4222-8222-222222222222'
        document = 'DocumentReference/33333333-3333-4333-8333-333333333333'
        self.assert_coverage(
            ['MANUAL_CITATIONS_ONLY', 'NO_IMPORT_MANIFEST', 'UNBOUND_SOURCE'],
            [f'{patient}#/identifier/0/value', f'{patient}#/name/0/text',
             f'{observation}#/status', f'{observation}#/code/text', f'{observation}#/subject/reference',
             f'{observation}#/effectiveDateTime', f'{observation}#/valueQuantity/value',
             f'{observation}#/valueQuantity/comparator', f'{observation}#/valueQuantity/unit',
             f'{observation}#/note/0/text', f'{document}#/status', f'{document}#/subject/reference',
             f'{document}#/description', f'{document}#/content/0/attachment/contentType',
             f'{document}#/content/0/attachment/url', f'{document}#/content/0/attachment/title'],
        )

    def test_cli_from_another_folder_no_writes_or_clinical_errors(self):
        self.file.write_text(self.file.read_text().replace('0.050', '0.05'))
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        result = subprocess.run([sys.executable, str(SCRIPTS / 'validate.py'), str(self.draft),
                                 '--person', PERSON], capture_output=True, cwd=self.root)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'valid': False, 'error': 'SOURCE_TOKEN_MISMATCH'})
        self.assertFalse(result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_inconsistent_results_and_references(self):
        original = read_json(self.file)
        for patch, error in [
            ({'subject': {'reference': 'Patient/other'}}, 'PERSON_MISMATCH'),
            ({'subject': {'reference': 'urn:uuid:' + PERSON, 'type': 'Observation'}}, 'REFERENCE_TYPE'),
            ({'effectiveDateTime': '2026-02-31'}, 'INVALID_DATE'),
            ({'effectiveDateTime': '2026-02-01T08:00:00Z\n'}, 'INVALID_DATE'),
            ({'valueString': 'conflicting'}, 'CHOICE_CONFLICT'),
            ({'_valueString': {'id': 'conflicting'}}, 'CHOICE_CONFLICT'),
            ({'dataAbsentReason': {'text': 'none'}}, 'CHOICE_CONFLICT'),
            ({'component': [{'code': {'text': 'synthetic'}, 'valueQuantity': {}}]}, 'FHIR_EMPTY'),
            ({'specimen': {'reference': 'urn:uuid:' + PERSON}}, 'REFERENCE_TYPE'),
            ({'specimen': {'display': 'Serum', 'type': 'Patient'}}, 'REFERENCE_TYPE'),
            ({'hasMember': [{'reference': 'urn:uuid:' + PERSON}]}, 'REFERENCE_TYPE'),
            ({'hasMember': [{'display': 'Missing result'}]}, 'UNRESOLVED_REFERENCE'),
            ({'hasMember': [{'reference': 'urn:uuid:22222222-2222-4222-8222-222222222222'}]}, 'SELF_REFERENCE'),
            ({'derivedFrom': [{'reference': 'urn:uuid:' + PERSON}]}, 'REFERENCE_TYPE'),
            ({'derivedFrom': [{'reference': 'https://example.invalid/obs'}]}, 'UNRESOLVED_REFERENCE'),
            ({'valueQuantity': {'value': 1, 'unit': 'mg/L'}}, 'SOURCE_TOKEN_MISMATCH'),
            ({'referenceRange': [{'low': {'value': 5}, 'high': {'value': 1}}]}, 'INVALID_RANGE'),
            ({'referenceRange': [{'low': {'value': 1, 'code': 'g'}}]}, 'MISSING_UNIT_SYSTEM'),
        ]:
            with self.subTest(error=error):
                b = copy.deepcopy(original)
                b['entry'][1]['resource'].update(patch)
                self.file.write_text(render(b))
                with self.assertRaisesRegex(Invalid, error):
                    self.check()

    def test_panel_can_reference_a_questionnaire_response(self):
        bundle = read_json(self.file)
        rid = '44444444-4444-4444-8444-444444444444'
        response = dict(resourceType='QuestionnaireResponse', id=rid, status='completed',
                        subject={'reference': 'urn:uuid:' + PERSON})
        bundle['entry'].append(dict(fullUrl='urn:uuid:' + rid, resource=response))
        bundle['entry'][1]['resource']['hasMember'] = [{'reference': 'urn:uuid:' + rid}]
        self.file.write_text(render(bundle))
        self.assertIn('MANUAL_FIELD_REVIEW', self.check())

    def test_bundle_links_and_nested_patient_references(self):
        bundle = read_json(self.file)
        bundle['signature'] = dict(type=[{'code': 'test'}], when='2026-02-01T00:00:00Z',
                                   who={'reference': 'urn:uuid:44444444-4444-4444-8444-444444444444'})
        self.file.write_text(render(bundle))
        with self.assertRaisesRegex(Invalid, 'UNRESOLVED_REFERENCE'):
            self.check()
        del bundle['signature']
        document = bundle['entry'][2]['resource']
        document['context'] = {'sourcePatientInfo': {'reference': bundle['entry'][1]['fullUrl']}}
        self.file.write_text(render(bundle))
        with self.assertRaisesRegex(Invalid, 'PERSON_MISMATCH'):
            self.check()

    def test_diagnostic_report_links_must_resolve_to_the_right_kind(self):
        bundle = read_json(self.file)
        rid = '44444444-4444-4444-8444-444444444444'
        report = dict(resourceType='DiagnosticReport', id=rid, status='final', code={'text': 'Panel'},
                      subject={'reference': 'urn:uuid:' + PERSON})
        bundle['entry'].append(dict(fullUrl='urn:uuid:' + rid, resource=report))
        report['result'] = [{'display': 'Missing observation'}]
        self.file.write_text(render(bundle))
        with self.assertRaisesRegex(Invalid, 'UNRESOLVED_REFERENCE'):
            self.check()
        report['result'] = [{'reference': bundle['entry'][1]['fullUrl']}]
        report['media'] = [{'link': {'reference': bundle['entry'][2]['fullUrl']}}]
        self.file.write_text(render(bundle))
        with self.assertRaisesRegex(Invalid, 'REFERENCE_TYPE'):
            self.check()

    def test_period_order_respects_precision_and_offsets(self):
        bundle = read_json(self.file)
        observation = bundle['entry'][1]['resource']
        del observation['effectiveDateTime']
        self.evidence.unlink()
        for start, end, valid in [
            ('2026-02-28', '2026-02', True),
            ('2026-03-01', '2026-02', False),
            ('2026-02', '2025', False),
            ('2026-02-28T10:00:00-03:00', '2026-02-28T12:00:00Z', False),
            ('2026-02-28T10:00:00.0000001Z', '2026-02-28T10:00:00Z', False),
            ('2026-02-28T10:00:00.1Z', '2026-02-28T07:00:00.10-03:00', True),
        ]:
            with self.subTest(start=start, end=end):
                observation['effectivePeriod'] = dict(start=start, end=end)
                self.file.write_text(render(bundle))
                if valid:
                    self.assertIn('MANUAL_CITATIONS_ONLY', self.check())
                else:
                    with self.assertRaisesRegex(Invalid, 'INVALID_PERIOD'):
                        self.check()
        observation['effectivePeriod'] = dict(start='2026-02-30T12:00:00Z', end='2026-03-02T12:00:00Z')
        self.file.write_text(render(bundle))
        with self.assertRaisesRegex(Invalid, 'INVALID_DATE'):
            self.check()

    def test_numeric_json_evidence_binds_entire_value_and_integer(self):
        evidence = read_json(self.evidence)
        item = next(e for e in evidence['entries'] if e.get('locator', {}).get('column') == 'result')
        bundle = read_json(self.file)
        observation = bundle['entry'][1]['resource']
        del observation['valueQuantity']
        observation['valueInteger'] = 12
        bundle['entry'][2]['resource']['content'][0]['attachment'].update(
            contentType='application/json', url='../../sources/result.json')
        self.file.write_text(render(bundle))
        item['locator'] = {'kind': 'json-pointer', 'pointer': '/result'}
        item['target']['pointers'] = ['/valueInteger']
        for source, quote, error in [(123, '12', 'QUOTE_MISMATCH'), (123, '123', 'SOURCE_TOKEN_MISMATCH'),
                                     ('<12', '<12', 'SOURCE_TOKEN_MISMATCH'), (12, '12', None)]:
            with self.subTest(source=source, quote=quote):
                data = render({'result': source}).encode()
                (self.root / 'sources/result.json').write_bytes(data)
                item.update(quote=quote, sourceSha256=sha256(data))
                self.evidence.write_text(render(dict(evidence, entries=[item])))
                if error:
                    with self.assertRaisesRegex(Invalid, error):
                        self.check()
                else:
                    self.assertIn('MANUAL_FIELD_REVIEW', self.check())

    def test_explicit_source_person_must_match_selected_patient(self):
        evidence = read_json(self.evidence)
        item = next(e for e in evidence['entries'] if e['target']['pointers'] == ['/subject/reference'])
        source = self.root / 'sources/source.csv'
        source.write_text(source.read_text().replace(PERSON, '44444444-4444-4444-8444-444444444444'))
        item.update(quote='44444444-4444-4444-8444-444444444444', sourceSha256=sha256(source.read_bytes()))
        self.evidence.write_text(render(dict(evidence, entries=[item])))
        with self.assertRaisesRegex(Invalid, 'PERSON_MISMATCH'):
            self.check()

    def test_empty_or_unbound_evidence(self):
        evidence = read_json(self.evidence)
        self.evidence.write_text(render(dict(evidence, entries=[])))
        with self.assertRaisesRegex(Invalid, 'EMPTY_EVIDENCE'):
            self.check()
        evidence['entries'][0]['quote'] = 'missing'
        self.evidence.write_text(render(evidence))
        with self.assertRaisesRegex(Invalid, 'QUOTE_MISMATCH'):
            self.check()

    def test_pdf_location_without_fictitious_visual_verification(self):
        evidence = read_json(self.evidence)
        item = evidence['entries'][0]
        item.update(locator={'kind': 'pdf-page', 'page': 1, 'extractionSha256': '0' * 64,
                             'pageRotationApplied': 0, 'coordinateSpace': 'displayed-cropbox-top-left-normalized',
                             'bbox': [0, 0, 2, 1]},
                    extraction={'provenanceVersion': '1', 'status': 'unknown', 'reason': 'synthetic'})
        self.evidence.write_text(render(evidence))
        with self.assertRaisesRegex(Invalid, 'INVALID_BBOX'):
            self.check()

    def test_pdf_quote_cannot_start_part_way_through_number(self):
        evidence = read_json(self.evidence)
        item = next(e for e in evidence['entries'] if e.get('locator', {}).get('column') == 'result')
        item.update(extraction={'provenanceVersion': '1', 'status': 'unknown', 'reason': 'synthetic'})
        bundle = read_json(self.file)
        del bundle['entry'][1]['resource']['valueQuantity']['comparator']
        item['target']['pointers'] = ['/valueQuantity']
        item['quote'] = '0,050 mg/L'
        source = b'%PDF-1.4\n%%EOF'
        item['sourceSha256'] = sha256(source)
        (self.root / 'sources/report.pdf').write_bytes(source)
        bundle['entry'][2]['resource']['content'][0]['attachment'].update(
            contentType='application/pdf', url='../../sources/report.pdf')
        self.file.write_text(render(bundle))
        for text in ('x 10,050 mg/L', 'x < 0,050 mg/L', 'x 0,050 mg/L'):
            with self.subTest(text=text):
                data = render(dict(sourceSha256=sha256(source),
                                   pages=[dict(page=1, rotation=0, text=text)])).encode()
                (self.draft / 'pages.json').write_bytes(data)
                item['locator'] = dict(kind='pdf-page', page=1, extractionSha256=sha256(data),
                                       pageRotationApplied=0, coordinateSpace='displayed-cropbox-top-left-normalized')
                self.evidence.write_text(render(dict(evidence, entries=[item])))
                if text == 'x 0,050 mg/L':
                    self.assertIn('MANUAL_FIELD_REVIEW', self.check())
                else:
                    with self.assertRaisesRegex(Invalid, 'PDF_EVIDENCE_MISMATCH'):
                        self.check()

    def test_manifest_matches_source_and_preserves_review(self):
        path = self.draft / 'import.json'
        data = dict(version=1, personId=PERSON, sourceUrl='../../sources/source.csv', mediaType='text/csv',
                    sourceSha256=sha256((self.root / 'sources/source.csv').read_bytes()),
                    extraction='manual', pages=[], issues=[])
        path.write_text(render(data))
        self.assertNotIn('NO_IMPORT_MANIFEST', self.check())
        path.write_text(render(dict(data, mediaType='application/pdf')))
        with self.assertRaisesRegex(Invalid, 'SOURCE_MISMATCH'):
            self.check()
        path.write_text(render(dict(data, sourceSha256='0' * 64)))
        with self.assertRaisesRegex(Invalid, 'SOURCE_MISMATCH'):
            self.check()

    def test_never_follows_source_or_record_symlinks(self):
        source = self.root / 'sources/source.csv'
        source.rename(self.root / 'other')
        source.symlink_to(self.root / 'other')
        with self.assertRaisesRegex(Invalid, 'UNSAFE_PATH'):
            self.check()
        with self.assertRaisesRegex(Invalid, 'PERSON_MISMATCH'):
            load_record(self.draft, '44444444-4444-4444-8444-444444444444')

    def test_every_linked_attachment_requires_a_retained_source_and_digest(self):
        bundle = read_json(self.file)
        image = {'url': '../../sources/frame.png'}
        rid = '55555555-5555-4555-8555-555555555555'
        bundle['entry'].append(dict(fullUrl='urn:uuid:' + rid, resource=dict(
            resourceType='Media', id=rid, status='completed', content=image,
            subject={'reference': 'urn:uuid:' + PERSON})))
        self.file.write_text(render(bundle))
        with self.assertRaisesRegex(Invalid, 'MISSING_SOURCE'):
            self.check()
        bundle['entry'][2]['resource']['content'].append({'attachment': image})
        self.file.write_text(render(bundle))
        source = self.root / 'sources/frame.png'
        source.write_bytes(b'synthetic frame')
        self.assertIn('UNBOUND_SOURCE', self.check())
        record = load_record(self.draft, PERSON)
        record.manifest = dict(sourceUrl='../../sources/source.csv', mediaType='text/csv',
                               sourceSha256=sha256((self.root / 'sources/source.csv').read_bytes()),
                               pages=[], issues=[], additionalSources=[
                                   dict(sourceUrl=image['url'], sourceSha256=sha256(source.read_bytes()))])
        self.assertNotIn('UNBOUND_SOURCE', validate(record))
        source.write_bytes(b'changed frame')
        with self.assertRaisesRegex(Invalid, 'SOURCE_MISMATCH'):
            validate(record)

    def test_link_traversal_and_duplicate_keys(self):
        original = self.file.read_text()
        self.file.write_text(original.replace('source.csv', '%2E%2E%2Fother'))
        with self.assertRaisesRegex(Invalid, 'SOURCE_PATH'):
            self.check()
        self.file.write_text('{"entry":[],"entry":[]}')
        with self.assertRaisesRegex(Invalid, 'DUPLICATE_KEY'):
            self.check()
