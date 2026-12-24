"""Read-only probes on invented drafts, independent of the experimental CLI."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/helseark/scripts'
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
            shutil.copytree(ROOT / 'examples' / folder, self.root / folder)
        shutil.copyfile(ROOT / 'examples/profile.fhir.json', self.root / 'profile.fhir.json')
        self.draft = self.root / 'drafts/first-import'
        self.file = self.draft / 'bundle.fhir.json'
        self.evidence = self.draft / 'evidence.json'

    def check(self):
        return validate(load_record(self.draft, PERSON))

    def test_actual_example_and_bilingual_draft(self):
        self.assertIn('NO_IMPORT_MANIFEST', self.check())
        bilingual = ROOT / 'examples/terminology/drafts/bilingual-ldl'
        self.assertIn('MANUAL_FIELD_REVIEW', validate(load_record(bilingual, '44444444-4444-4444-8444-444444444444')))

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
            ({'effectiveDateTime': '2026-02-31'}, 'INVALID_DATE'),
            ({'valueString': 'conflicting'}, 'CHOICE_CONFLICT'),
            ({'dataAbsentReason': {'text': 'none'}}, 'CHOICE_CONFLICT'),
            ({'specimen': {'reference': 'urn:uuid:' + PERSON}}, 'REFERENCE_TYPE'),
            ({'derivedFrom': [{'reference': 'https://example.invalid/obs'}]}, 'UNRESOLVED_REFERENCE'),
            ({'valueQuantity': {'value': 1, 'unit': 'mg/L'}}, 'SOURCE_TOKEN_MISMATCH'),
            ({'referenceRange': [{'low': {'value': 5}, 'high': {'value': 1}}]}, 'INVALID_RANGE'),
        ]:
            with self.subTest(error=error):
                b = copy.deepcopy(original)
                b['entry'][1]['resource'].update(patch)
                self.file.write_text(render(b))
                with self.assertRaisesRegex(Invalid, error):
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

    def test_manifest_matches_source_and_preserves_review(self):
        path = self.draft / 'import.json'
        data = dict(version=1, personId=PERSON, sourceUrl='../../sources/source.csv', mediaType='text/csv',
                    sourceSha256=sha256((self.root / 'sources/source.csv').read_bytes()),
                    extraction='manual', pages=[], issues=[])
        path.write_text(render(data))
        self.assertNotIn('NO_IMPORT_MANIFEST', self.check())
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

    def test_link_traversal_and_duplicate_keys(self):
        original = self.file.read_text()
        self.file.write_text(original.replace('source.csv', '%2E%2E%2Fother'))
        with self.assertRaisesRegex(Invalid, 'SOURCE_PATH'):
            self.check()
        self.file.write_text('{"entry":[],"entry":[]}')
        with self.assertRaisesRegex(Invalid, 'DUPLICATE_KEY'):
            self.check()
