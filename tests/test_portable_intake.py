"""Inspect invented PDFs and start private drafts through real tool boundaries."""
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
from inspect_pdf import inspect_pdf
from pdf_quality import quality

PDF = ROOT / 'tests/fixtures/synthetic'
PERSON = '11111111-1111-4111-8111-111111111111'
POPPLER = all(shutil.which(t) for t in ('pdfinfo', 'pdftotext', 'pdfimages'))


class IntakeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        shutil.copyfile(ROOT / 'examples/profile.fhir.json', self.root / 'profile.fhir.json')

    def run_import(self, source, name='sample', person=PERSON):
        result = subprocess.run([sys.executable, str(SCRIPTS / 'import.py'), str(source),
                                 '--root', str(self.root), '--name', name, '--person', person],
                                cwd=self.root, capture_output=True)
        self.assertFalse(result.stderr, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def test_quality_never_accepts_garbage_as_usable_text(self):
        for text, images, expected in [
            (' \n', False, 'empty'), ('', True, 'image'), ('Text', True, 'mixed'),
            ('\x03\x13X', True, 'corrupt'), ('Bad \ufffd', False, 'corrupt'),
            ('--', False, 'unknown'), ('1.234 /mm³', False, 'text'),
        ]:
            self.assertEqual(quality(text, images), expected)

    @unittest.skipUnless(POPPLER, 'Local Poppler tools required')
    def test_parser_error_never_becomes_an_empty_page(self):
        # Poppler can report a stream decoding error while exiting zero and
        # emitting a page separator for the missing content.
        source = self.root / 'invalid.pdf'
        source.write_bytes((PDF / 'lab-text.pdf').read_bytes().replace(
            b'/FlateDecode', b'/WrongDecode', 1))
        status, summary = self.run_import(source)
        self.assertEqual(status, 2)
        self.assertEqual(summary, {'error': 'PDF_READ_FAILED'})
        self.assertFalse((self.root / 'drafts').exists())

    @unittest.skipUnless(POPPLER, 'Local Poppler tools required')
    def test_page_count_rotation_scan_and_import(self):
        self.assertEqual(inspect_pdf(PDF / 'lab-rotated.pdf')['pages'][0]['rotation'], 90)
        self.assertEqual(inspect_pdf(PDF / 'lab-scan.pdf')['pages'][0]['quality'], 'image')
        source = PDF / 'lab-text.pdf'
        rc, summary = self.run_import(source)
        self.assertEqual(rc, 0, summary)
        self.assertEqual(summary['clinicalFactsExtracted'], 0)
        draft = self.root / 'drafts/sample'
        manifest = json.loads((draft / 'import.json').read_bytes())
        self.assertEqual([(p['page'], p['coverage']) for p in manifest['pages']], [(1, 'pending'), (2, 'pending')])
        bundle = json.loads((draft / 'bundle.fhir.json').read_bytes())
        self.assertEqual(bundle['entry'][0]['resource']['id'], PERSON)
        self.assertEqual((draft / manifest['sourceUrl']).read_bytes(), source.read_bytes())
        self.assertEqual(list((self.root / 'records').iterdir()), [])

    def test_person_collision_and_repeat_retention(self):
        source = ROOT / 'examples/sources/source.csv'
        self.assertEqual(self.run_import(source, person='x')[0], 2)
        self.assertFalse((self.root / 'sources').exists())
        self.assertEqual(self.run_import(source)[0], 0)
        note = self.root / 'drafts/sample/review.md'
        note.write_text('Private review')
        self.assertEqual(self.run_import(source)[0], 2)
        self.assertEqual(note.read_text(), 'Private review')
        self.assertEqual(self.run_import(source, name='sample2')[0], 0)
        self.assertEqual(len(list((self.root / 'sources').iterdir())), 1)
        self.assertEqual(self.run_import(source, name='../escape')[0], 2)
