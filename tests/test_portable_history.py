"""Portable acceptance, supersession, and read-only reporting on invented files."""
import hashlib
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
from history import current
from portable import Invalid, load_record, schema

PERSON = '11111111-1111-4111-8111-111111111111'


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for name in ('sources', 'drafts'):
            shutil.copytree(SKILL / 'examples' / name, self.root / name)
        shutil.copy(SKILL / 'examples/profile.fhir.json', self.root)
        self.draft = self.root / 'drafts/first-import'
        self.records = self.root / 'records'
        self.records.mkdir()

    def accept_synthetic(self, name, supersedes=None):
        target = self.records / name
        shutil.copytree(self.draft, target)
        decision = dict(version=1, record=name, personId=PERSON, date='2026-02-01', reviewer='Synthetic reviewer',
                        files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in target.iterdir()},
                        decision='approved', concerns=[])
        if supersedes:
            decision.update(supersedes=supersedes, reason='Synthetic citation correction')
        (target / 'acceptance.json').write_text(json.dumps(decision))
        return target

    def cli(self, tool, *args):
        p = subprocess.run([sys.executable, str(SCRIPTS / (tool + '.py')), *args, '--person', PERSON],
                           capture_output=True, cwd=self.root)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_inventory_is_not_a_decision(self):
        result = self.cli('history', self.draft, '--inventory')
        self.assertNotIn('decision', result)
        self.assertIn('review.md', result['files'])
        self.assertEqual(current(self.records, PERSON), [])
        shutil.copytree(self.draft, self.records / 'unreviewed')
        with self.assertRaises(Invalid):
            current(self.records, PERSON)

    def test_mutation_and_fork_never_choose_a_winner(self):
        a = self.accept_synthetic('v1')
        self.accept_synthetic('v2', 'v1')
        self.assertEqual([r.version for r in current(self.records, PERSON)], ['v2'])
        self.assertEqual(len(self.cli('history', self.records)['versions']), 2)
        self.accept_synthetic('v3', 'v1')
        with self.assertRaisesRegex(Invalid, 'CORRECTION_CONFLICT'):
            current(self.records, PERSON)
        (a / 'review.md').write_text('later change')
        with self.assertRaisesRegex(Invalid, 'REVIEWED_BYTES_CHANGED'):
            current(self.records, PERSON)

    def test_draft_cannot_carry_an_acceptance(self):
        approved = self.accept_synthetic('first-import')
        shutil.copy(approved / 'acceptance.json', self.draft)
        with self.assertRaisesRegex(Invalid, 'DRAFT_ACCEPTANCE'):
            load_record(self.draft, PERSON)

    def test_decisions_match_the_acceptance_schema(self):
        self.accept_synthetic('v1')
        path = self.accept_synthetic('v2', 'v1') / 'acceptance.json'
        original = json.loads(path.read_text())
        self.assertTrue(schema('acceptance').is_valid(original))
        missing_reason = original.copy()
        del missing_reason['reason']
        for decision in [missing_reason, dict(original, date='2026-02-01\n'), dict(original, date='2026-02-29'),
                         dict(original, files={**original['files'], 'acceptance.json': '0' * 64})]:
            with self.subTest(decision=decision):
                path.write_text(json.dumps(decision))
                self.assertFalse(schema('acceptance').is_valid(decision))
                with self.assertRaisesRegex(Invalid, 'INVALID_ACCEPTANCE'):
                    current(self.records, PERSON)

    def test_cycle_or_dangling_predecessor(self):
        self.accept_synthetic('v2', 'v1')
        with self.assertRaisesRegex(Invalid, 'MISSING_PREDECESSOR'):
            current(self.records, PERSON)
        self.accept_synthetic('v1', 'v2')
        with self.assertRaisesRegex(Invalid, 'CORRECTION_CYCLE'):
            current(self.records, PERSON)

    def test_duplicate_candidates_and_coverage_do_not_edit_the_source(self):
        self.accept_synthetic('old')
        original = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        result = self.cli('duplicates', self.draft, '--records', self.records)
        self.assertEqual(result['recordsChecked'], 1)
        self.assertTrue(result['candidates'][0]['sameSource'])
        matches = result['candidates'][0]['possibleRepeatsOrConflicts']
        self.assertEqual(len(matches), 1)
        self.assertTrue(matches[0]['sameValueFields'])
        report = self.cli('coverage', self.records)['reports'][0]
        self.assertEqual(len(report['uncoded']), 1)
        self.assertIsNone(report['pageCount'])
        self.assertEqual(original, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_different_files_with_conflicting_values_remain_candidates(self):
        self.accept_synthetic('old')
        (self.draft / 'evidence.json').unlink()
        (self.root / 'sources/other.csv').write_text('Synthetic second source')
        file = self.draft / 'bundle.fhir.json'
        file.write_text(file.read_text().replace('source.csv', 'other.csv').replace('0.050', '0.200'))
        result = self.cli('duplicates', self.draft, '--records', self.records)
        self.assertFalse(result['candidates'][0]['sameSource'])
        self.assertFalse(result['candidates'][0]['possibleRepeatsOrConflicts'][0]['sameValueFields'])

    def test_decimal_scale_change_is_visible_in_overlap_report(self):
        self.accept_synthetic('old')
        (self.draft / 'evidence.json').unlink()
        file = self.draft / 'bundle.fhir.json'
        file.write_text(file.read_text().replace('0.050', '0.05'))
        result = self.cli('duplicates', self.draft, '--records', self.records)
        match, = result['candidates'][0]['possibleRepeatsOrConflicts']
        self.assertFalse(match['sameValueFields'])

    def test_coverage_reports_the_current_version_after_a_correction(self):
        path = self.draft / 'evidence.json'
        evidence = json.loads(path.read_bytes())
        observation = 'Observation/22222222-2222-4222-8222-222222222222'
        for name, pointer, predecessor in [('v1', '/status', None), ('v2', '/code/text', 'v1')]:
            entries = [e for e in evidence['entries'] if e['target'] != {
                'reference': observation, 'pointers': [pointer]}]
            path.write_text(json.dumps(dict(evidence, entries=entries)))
            self.accept_synthetic(name, predecessor)
        output = self.cli('coverage', self.records)
        report, = output['reports']
        self.assertEqual(report['record'], 'v2')
        self.assertEqual(report['warnings'], ['MANUAL_FIELD_REVIEW', 'NO_IMPORT_MANIFEST', 'TRANSFORMATION_REVIEW'])
        self.assertEqual(report['withoutMachineEvidence'], [observation + '#/code/text'])

    def test_coverage_checks_the_superseded_version_even_after_loading_its_successor(self):
        path = self.draft / 'bundle.fhir.json'
        original = path.read_text()
        path.write_text(original.replace('0.050', '0.05'))
        self.accept_synthetic('older')
        path.write_text(original)
        self.accept_synthetic('newer', 'older')
        result = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'coverage.py'), self.records,
                                 '--person', PERSON], capture_output=True, cwd=self.root)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout), {'error': 'SOURCE_TOKEN_MISMATCH'})

    def test_coverage_does_not_bypass_history_for_an_unreviewed_record(self):
        target = self.records / 'unreviewed'
        shutil.copytree(self.draft, target)
        result = subprocess.run([sys.executable, str(SCRIPTS / 'coverage.py'), target,
                                 '--person', PERSON], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout), {'error': 'DRAFT_OR_RECORDS_REQUIRED'})
