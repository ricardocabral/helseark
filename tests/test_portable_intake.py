"""Inspect invented PDFs and start private drafts through real tool boundaries."""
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
from inspect_pdf import inspect_pdf
from pdf_quality import quality
from history import current, inventory
from portable import Invalid, load_record, read_json, sha256
from validate import validate

PDF = Path(__file__).resolve().parent / 'fixtures/synthetic'
PERSON = '11111111-1111-4111-8111-111111111111'
POPPLER = all(shutil.which(t) for t in ('pdfinfo', 'pdftotext', 'pdfimages'))


class IntakeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        shutil.copyfile(SKILL / 'examples/profile.fhir.json', self.root / 'profile.fhir.json')

    def run_import(self, source, name='sample', person=PERSON, flags=(), *,
                   scripts=SCRIPTS, root=None):
        result = subprocess.run([sys.executable, str(scripts / 'import.py'), str(source),
                                 '--root', str(root if root is not None else self.root),
                                 '--name', name, '--person', person, *flags],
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
        self.assertFalse((draft / 'pages.json').exists())
        manifest = json.loads((draft / 'import.json').read_bytes())
        self.assertEqual([(p['page'], p['coverage']) for p in manifest['pages']], [(1, 'pending'), (2, 'pending')])
        bundle = json.loads((draft / 'bundle.fhir.json').read_bytes())
        self.assertEqual(bundle['entry'][0]['resource']['id'], PERSON)
        self.assertEqual((draft / manifest['sourceUrl']).read_bytes(), source.read_bytes())
        self.assertEqual(list((self.root / 'records').iterdir()), [])

    @unittest.skipUnless(POPPLER, 'Local Poppler tools required')
    def test_private_page_citation_round_trip(self):
        source = PDF / 'lab-text.pdf'
        rc, summary = self.run_import(source, flags=['--retain-pages'])
        self.assertEqual(rc, 0, summary)
        self.assertNotIn('Analyte', json.dumps([summary, inspect_pdf(source)]))
        draft = self.root / 'drafts/sample'
        path = draft / 'pages.json'
        self.assertEqual(summary['extractionSha256'], sha256(path.read_bytes()))
        self.assertEqual(path.stat().st_mode & 0o077, 0)
        artifact = read_json(path)
        doc = read_json(draft / 'bundle.fhir.json')['entry'][1]['resource']
        ref = 'DocumentReference/' + doc['id']
        item = dict(kind='source', sourceDocument=ref, sourceSha256=sha256(source.read_bytes()),
                    quote='SYNTHETIC - NOT A REAL REPORT', extraction=artifact['extraction'],
                    locator=dict(kind='pdf-page', page=1, pageRotationApplied=0,
                                 coordinateSpace='displayed-cropbox-top-left-normalized',
                                 extractionSha256=summary['extractionSha256']),
                    target=dict(reference=ref, pointers=['/description']))
        bundle = read_json(draft / 'bundle.fhir.json')
        bundle['entry'][1]['resource']['description'] = item['quote']
        (draft / 'bundle.fhir.json').write_text(json.dumps(bundle))
        (draft / 'evidence.json').write_text(json.dumps(dict(contractVersion='0.1.0', personId=PERSON,
                                                            entries=[item])))
        record = load_record(draft, PERSON)
        self.assertNotIn('PDF_QUOTE_UNCHECKED', validate(record))
        record.evidence['entries'][0]['extraction']['version'] = 'wrong'
        with self.assertRaisesRegex(Invalid, 'PDF_PROVENANCE_MISMATCH'):
            validate(record)
        record = load_record(draft, PERSON)
        path.write_bytes(path.read_bytes() + b' ')
        with self.assertRaisesRegex(Invalid, 'PDF_EVIDENCE_MISMATCH'):
            validate(record)

        path.unlink()
        with self.assertRaisesRegex(Invalid, 'MISSING_PDF_EVIDENCE'):
            validate(record)
        # Earlier manual imports may cite an external extraction.
        del record.manifest['extractionSha256']
        self.assertIn('PDF_QUOTE_UNCHECKED', validate(record))

    @unittest.skipUnless(POPPLER, 'Local Poppler tools required')
    def test_retained_pages_protect_manual_citations_before_review(self):
        rc, summary = self.run_import(PDF / 'lab-text.pdf', flags=['--retain-pages'])
        self.assertEqual(rc, 0, summary)
        draft = self.root / 'drafts/sample'
        manifest = draft / 'import.json'
        path = draft / 'pages.json'
        original = path.read_bytes()
        self.assertIn('MANUAL_CITATIONS_ONLY', validate(load_record(draft, PERSON)))
        path.write_bytes(original + b' ')
        with self.assertRaisesRegex(Invalid, 'PDF_EVIDENCE_MISMATCH'):
            validate(load_record(draft, PERSON))
        path.write_bytes(original)
        data = read_json(manifest)
        self.assertEqual(data['extractionSha256'], sha256(original))
        data['pages'].pop()
        manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(Invalid, 'PDF_EVIDENCE_MISMATCH'):
            validate(load_record(draft, PERSON))

    def test_checkout_rejects_intake_inside_repository(self):
        source = SKILL / 'examples/sources/source.csv'
        checkout_tests = SKILL.parent.parent / 'tests'
        code, result = self.run_import(source, root=checkout_tests)
        self.assertEqual((code, result), (2, {'error': 'PRIVATE_FOLDER_REQUIRED'}))

    def copy_skill(self):
        project = self.root / 'project'
        skill = project / 'skills/helseark'
        shutil.copytree(SCRIPTS, skill / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(SKILL / 'schemas/portable', skill / 'schemas/portable')
        return skill

    def test_checkout_without_experimental_runtime_rejects_intake(self):
        skill = self.copy_skill()
        project = skill.parent.parent
        for filename in ('SCOPE.md', 'pyproject.toml'):
            shutil.copyfile(SKILL.parent.parent / filename, project / filename)
        private = project / 'private'
        private.mkdir()
        shutil.copyfile(self.root / 'profile.fhir.json', private / 'profile.fhir.json')
        code, result = self.run_import(SKILL / 'examples/sources/source.csv',
                                       scripts=skill / 'scripts', root=private)
        self.assertEqual((code, result), (2, {'error': 'PRIVATE_FOLDER_REQUIRED'}))
        self.assertFalse((private / 'sources').exists())

    def test_installed_skill_rejects_alternate_case_on_case_insensitive_filesystems(self):
        skill = self.copy_skill()
        alias = skill.with_name('Helseark')
        if not alias.exists():
            self.skipTest('Case-sensitive filesystem')
        shutil.copyfile(self.root / 'profile.fhir.json', skill / 'profile.fhir.json')
        code, result = self.run_import(SKILL / 'examples/sources/source.csv',
                                       scripts=skill / 'scripts', root=alias)
        self.assertEqual((code, result), (2, {'error': 'PRIVATE_FOLDER_REQUIRED'}))
        self.assertFalse((skill / 'sources').exists())

    def test_installed_skill_accepts_sibling_private_folder(self):
        skill = self.copy_skill()
        project = skill.parent.parent
        private = project / 'private'
        private.mkdir()
        (project / '.git').mkdir()
        (project / 'pyproject.toml').touch()
        for root in (skill, private):
            shutil.copyfile(self.root / 'profile.fhir.json', root / 'profile.fhir.json')
        source = SKILL / 'examples/sources/source.csv'
        code, result = self.run_import(source, scripts=skill / 'scripts', root=skill)
        self.assertEqual((code, result), (2, {'error': 'PRIVATE_FOLDER_REQUIRED'}))
        self.assertFalse((skill / 'drafts').exists())
        code, result = self.run_import(source, scripts=skill / 'scripts', root=private)
        self.assertEqual(code, 0, result)
        self.assertEqual(result['draft'], 'sample')
        self.assertTrue((private / 'drafts/sample/bundle.fhir.json').is_file())

    def test_scaffold_cannot_enter_current_history(self):
        source = SKILL / 'examples/sources/source.csv'
        self.assertEqual(self.run_import(source, flags=['--retain-pages'])[0], 2)
        self.assertEqual(self.run_import(source)[0], 0)
        folder = self.root / 'records/sample'
        shutil.copytree(self.root / 'drafts/sample', folder)
        decision = dict(version=1, record='sample', personId=PERSON, date='2026-01-01',
                        reviewer='Synthetic', files=inventory(folder), decision='approved', concerns=[])
        (folder / 'acceptance.json').write_text(json.dumps(decision))
        with self.assertRaisesRegex(Invalid, 'DRAFT_SCAFFOLD'):
            current(folder.parent, PERSON)

    def test_person_collision_and_repeat_retention(self):
        source = SKILL / 'examples/sources/source.csv'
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
