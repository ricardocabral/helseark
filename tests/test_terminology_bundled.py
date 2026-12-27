"""Synthetic bundled packages and copied-skill offline resolver behavior."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from test_terminology import AXES, HEADERS, ROWS, SCRIPT, XML, table


class BundledTerminologyTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.skill = self.root / 'copied-skill'
        self.script = self.skill / 'scripts/terminology.py'
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(SCRIPT, self.script)
        self.package = self.skill / 'vocabulary'
        self.package.mkdir()
        self.aliases = [self.alias('ldl-br', 'gordura ruim', 'pt-BR', ['1234-5', '3456-7']),
                        self.alias('ldl-en', 'bad fat', 'en', ['1234-5']),
                        self.alias('neutral', 'LDLX', 'und', ['1234-5']),
                        self.alias('percent', 'cells %', 'en', ['2345-6']),
                        self.alias('absolute', 'cells absolute', 'en', ['1234-5'])]
        self.write_bundle()

    def alias(self, identifier, term, language, candidates):
        return {'id': identifier, 'term': term, 'language': language,
                'source': {'name': 'Janusmed synthetic', 'metric': 'synthetic-family', 'synonym_id': identifier},
                'candidates': candidates, 'review_status': 'retrieval_only'}

    def write_bundle(self, *, aliases=None, rules=None):
        files = {'loinc.csv': table(HEADERS, ROWS).encode(),
                 'pt-BR.csv': table(['LOINC_NUM', 'COMPONENT'], [['1234-5', 'Colesterol LDL']]).encode(),
                 'ucum.xml': XML,
                 'aliases.json': json.dumps({'format': 1, 'aliases': self.aliases if aliases is None else aliases}).encode(),
                 'mappings.json': json.dumps({'format': 1, 'rules': [] if rules is None else rules}).encode(),
                 'LICENSES/synthetic.txt': b'Synthetic terms fixture'}
        for name, content in files.items():
            path = self.package / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content)
        manifest = {'format': 2, 'kind': 'bundled', 'vocabulary_version': '0.1.0',
                    'loinc_version': 'synthetic', 'ucum_version': 'test-1', 'languages': ['en', 'pt-BR'],
                    'artifacts': {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}}
        (self.package / 'manifest.json').write_text(json.dumps(manifest))

    def run_cli(self, *args, success=True):
        wrapper = "import runpy,socket,sys,urllib.request; socket.socket=lambda *a,**k: (_ for _ in ()).throw(AssertionError('network forbidden')); sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
        result = subprocess.run([sys.executable, '-c', wrapper, str(self.script), *map(str, args)],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        return json.loads(result.stdout) if success else result.stderr

    def search(self, text, *args):
        return self.run_cli('search', '--text', text, *args)

    def check(self, *args, **changes):
        observation = self.root / 'observation.json'
        observation.write_text('{"resourceType":"Observation","code":{"text":"gordura ruim"},"valueQuantity":{"value":100.00,"unit":"mg/dL"}}')
        proposal = self.root / 'proposal.json'
        proposed = {'loinc': '1234-5', 'ucum': 'mg/dL', 'context': dict(AXES, unit='mg/dL'),
                    'evidence': {key: 'invented line 1' for key in (*AXES, 'unit')}}
        proposal.write_text(json.dumps(dict(proposed, **changes)))
        before = observation.read_bytes(), proposal.read_bytes()
        result = self.run_cli('check', '--observation', observation, '--proposal', proposal, *args)
        self.assertEqual(before, (observation.read_bytes(), proposal.read_bytes()))
        return result

    def full_package(self, version='synthetic', rows=None):
        package = self.root / 'full'
        package.mkdir(exist_ok=True)
        with zipfile.ZipFile(package / 'loinc.zip', 'w') as archive:
            archive.writestr('LoincTable/Loinc.csv', table(HEADERS, ROWS if rows is None else rows))
            archive.writestr('AccessoryFiles/LinguisticVariants/ptBR11LinguisticVariant.csv',
                             table(['LOINC_NUM', 'COMPONENT', 'ConsumerName'],
                                   [['1234-5', 'Colesterol LDL', 'Invented ZIP display']]))
        (package / 'ucum.xml').write_bytes(XML)
        manifest = {'format': 1, 'loinc_version': version, 'ucum_version': 'test-1',
                    'artifacts': {name: hashlib.sha256((package / name).read_bytes()).hexdigest()
                                  for name in ('loinc.zip', 'ucum.xml')}}
        (package / 'manifest.json').write_text(json.dumps(manifest))
        return package

    def test_default_copied_skill_search_is_offline_from_another_cwd(self):
        result = self.search('gordura ruim')
        self.assertEqual([item['code'] for item in result['candidates']], ['1234-5', '3456-7'])
        self.assertTrue(result['human_review_required'])
        self.assertEqual(result['catalog']['vocabulary_version'], '0.1.0')
        match = result['candidates'][0]['alias_matches'][0]
        self.assertEqual(match['id'], 'ldl-br')
        self.assertEqual(match['source']['synonym_id'], 'ldl-br')
        self.assertEqual(match['review_status'], 'retrieval_only')
        self.assertEqual(match['catalog']['loinc_version'], 'synthetic')
        self.assertEqual(result['candidates'][0]['provenance']['loinc_sha256'],
                         hashlib.sha256((self.package / 'loinc.csv').read_bytes()).hexdigest())

    def test_aliases_are_individual_bilingual_neutral_and_preserve_percent(self):
        for term, codes in [('BAD FAT', ['1234-5']), ('LDLX', ['1234-5']),
                            ('cells %', ['2345-6']), ('cells absolute', ['1234-5']),
                            ('gordura fat', []), ('cells % absolute', [])]:
            with self.subTest(term=term):
                self.assertEqual([item['code'] for item in self.search(term)['candidates']], codes)
        filtered = self.search('gordura ruim', '--system', 'Urine')
        self.assertEqual([item['code'] for item in filtered['candidates']], ['3456-7'])
        self.assertEqual(self.search('uncovered synthetic analyte')['candidates'], [])

    def test_alias_union_has_one_candidate_per_code_with_all_matches(self):
        self.aliases.append(self.alias('duplicate-term', 'bad fat', 'en', ['1234-5', '2345-6']))
        self.write_bundle()
        result = self.search('bad fat')
        self.assertEqual([item['code'] for item in result['candidates']], ['1234-5', '2345-6'])
        self.assertEqual({item['id'] for item in result['candidates'][0]['alias_matches']}, {'ldl-en', 'duplicate-term'})

    def test_source_synonym_ids_preserve_numeric_type_without_invented_ids(self):
        self.aliases[0]['source'] = {'name': 'Janusmed', 'metric': 'LDL', 'synonym_id': 1541}
        self.aliases[1]['source'] = {'name': 'Helseark', 'metric': 'LDL'}
        self.write_bundle()
        self.assertEqual(self.search('gordura ruim')['candidates'][0]['alias_matches'][0]['source']['synonym_id'], 1541)
        self.assertNotIn('synonym_id', self.search('bad fat')['candidates'][0]['alias_matches'][0]['source'])
        for invalid in (True, -1, [], ''):
            self.aliases[0]['source']['synonym_id'] = invalid
            self.write_bundle()
            self.assertIn('alias', self.run_cli('search', '--text', 'gordura ruim', success=False))
        del self.aliases[0]['source']['synonym_id']
        self.write_bundle()
        self.assertIn('alias', self.run_cli('search', '--text', 'gordura ruim', success=False))

    def test_check_default_abstains_without_axes_and_keeps_exact_source_bytes(self):
        result = self.check(context={}, evidence={})
        self.assertEqual(result['decision'], 'human_review_required')
        self.assertEqual(result['proposed_additions'], {})
        self.assertTrue(result['issues'])
        result = self.check()
        self.assertEqual(result['issues'], [])
        self.assertEqual(result['proposed_additions']['code.coding']['version'], 'synthetic')
        self.assertEqual(result['unit']['status'], 'valid_syntax')

    def test_explicit_bundled_package_reports_pins_and_translation_members(self):
        path = self.package / 'manifest.json'
        before = path.read_bytes()
        manifest = json.loads(before)
        result = self.search('Colesterol LDL', '--package', self.package)
        candidate, = result['candidates']
        self.assertEqual(candidate['code'], '1234-5')
        self.assertEqual(candidate['provenance']['translation_members'], {'pt-BR': 'pt-BR.csv'})
        pins = {'loinc_version': 'synthetic', 'ucum_version': 'test-1', 'vocabulary_version': '0.1.0',
                'artifacts': manifest['artifacts'], 'manifest_sha256': hashlib.sha256(before).hexdigest()}
        self.assertEqual(result['catalog'], dict(pins, diagnostics=[]))
        self.assertEqual(self.check('--package', self.package)['catalog'], result['catalog'])
        match = self.search('gordura ruim')['candidates'][0]['alias_matches'][0]
        self.assertEqual(match['catalog'], pins)
        self.assertFalse(match['revalidated'])
        self.assertEqual(path.read_bytes(), before)

    def test_every_declared_artifact_including_notices_is_verified(self):
        for name in ('loinc.csv', 'pt-BR.csv', 'ucum.xml', 'aliases.json', 'mappings.json', 'LICENSES/synthetic.txt'):
            with self.subTest(name=name):
                self.write_bundle()
                path = self.package / name
                path.write_bytes(path.read_bytes() + b' ')
                error = self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False)
                self.assertIn('SHA256 mismatch', error)

    def test_alias_metadata_and_references_fail_closed(self):
        for field, value in [('language', 'xx'), ('review_status', 'approved'),
                             ('candidates', ['9999-9']), ('term', ''), ('source', {}), ('id', '')]:
            with self.subTest(field=field):
                aliases = json.loads(json.dumps(self.aliases))
                aliases[0][field] = value
                self.write_bundle(aliases=aliases)
                self.assertIn('alias', self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False))
        self.write_bundle(aliases=[self.aliases[0], self.aliases[0]])
        self.assertIn('alias', self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False))

    def test_unsafe_paths_missing_pins_and_invalid_rules_fail_closed(self):
        for name in ('../outside', '/absolute', 'LICENSES/../escape', 'LICENSES\\escape'):
            self.write_bundle()
            path = self.package / 'manifest.json'
            manifest = json.loads(path.read_text())
            manifest['artifacts'][name] = '0' * 64
            path.write_text(json.dumps(manifest))
            self.assertIn('unsafe', self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False))
        for rule in ({'loinc': '9999-9'}, {'loinc': '1234-5', 'loinc_version': 'another'}):
            self.write_bundle(rules=[rule])
            self.assertIn('rule', self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False))
        self.write_bundle()
        path = self.package / 'manifest.json'
        manifest = json.loads(path.read_text())
        del manifest['artifacts']['aliases.json']
        path.write_text(json.dumps(manifest))
        self.assertIn('manifest', self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False))
        self.write_bundle()
        manifest = json.loads(path.read_bytes())
        del manifest['artifacts']['LICENSES/synthetic.txt']
        path.write_text(json.dumps(manifest))
        self.assertIn('manifest artifacts', self.run_cli('search', '--text', 'LDL', success=False))

    def test_bundle_symlinks_unknown_status_and_unknown_translation_fail_closed(self):
        path = self.package / 'aliases.json'
        target = self.root / 'aliases.json'
        shutil.copyfile(path, target)
        path.unlink()
        path.symlink_to(target)
        self.assertIn('symlink', self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False))
        path.unlink()
        self.write_bundle()
        for name, content in [('loinc.csv', table(HEADERS, [ROWS[0][:7] + ['UNKNOWN'] + ROWS[0][8:]]).encode()),
                              ('pt-BR.csv', table(['LOINC_NUM', 'COMPONENT'], [['9999-9', 'Invented']]).encode())]:
            self.write_bundle()
            (self.package / name).write_bytes(content)
            manifest_path = self.package / 'manifest.json'
            manifest = json.loads(manifest_path.read_text())
            manifest['artifacts'][name] = hashlib.sha256(content).hexdigest()
            manifest_path.write_text(json.dumps(manifest))
            self.run_cli('search', '--package', self.package, '--text', 'LDL', success=False)

    def test_flat_artifact_and_aggregate_budgets_are_enforced(self):
        spec = importlib.util.spec_from_file_location('bundled_terminology', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.write_bundle(aliases=[])
        manifest_path = self.package / 'manifest.json'
        manifest_size = manifest_path.stat().st_size
        artifacts = json.loads(manifest_path.read_bytes())['artifacts']
        sizes = {name: (self.package / name).stat().st_size for name in artifacts}
        self.assertGreater(manifest_size, max(sizes['aliases.json'], sizes['mappings.json']))
        for constant, size in [('MAX_FILE', sizes['loinc.csv']), ('MAX_TOTAL', sum(sizes.values())),
                               ('MAX_JSON', manifest_size)]:
            with self.subTest(limit=constant):
                with patch.object(module, constant, size):
                    self.assertEqual(module.search(self.package, 'Colesterol LDL')['total_candidates'], 1)
                with patch.object(module, constant, size - 1):
                    with self.assertRaisesRegex(ValueError, '^input exceeds size limit$'):
                        module.search(self.package, 'Colesterol LDL')
        self.aliases[0]['source']['notes'] = 'x' * 1000
        self.write_bundle()
        alias_size = (self.package / 'aliases.json').stat().st_size
        self.assertGreater(alias_size, manifest_path.stat().st_size)
        with patch.object(module, 'MAX_JSON', alias_size):
            self.assertEqual(module.search(self.package, 'gordura ruim')['total_candidates'], 2)
        with patch.object(module, 'MAX_JSON', alias_size - 1):
            with self.assertRaisesRegex(ValueError, '^input exceeds size limit$'):
                module.search(self.package, 'gordura ruim')

    def test_full_package_preserves_compatible_aliases_and_uses_its_own_pins(self):
        package = self.full_package()
        result = self.search('gordura ruim', '--package', package)
        self.assertEqual([item['code'] for item in result['candidates']], ['1234-5', '3456-7'])
        candidate = result['candidates'][0]
        manifest_bytes = (package / 'manifest.json').read_bytes()
        zip_digest = hashlib.sha256((package / 'loinc.zip').read_bytes()).hexdigest()
        pins = {'loinc_version': 'synthetic', 'ucum_version': 'test-1',
                'artifacts': {'loinc.zip': zip_digest, 'ucum.xml': hashlib.sha256(XML).hexdigest()},
                'manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest()}
        self.assertEqual(result['catalog'], dict(pins, diagnostics=[]))
        checked = self.check('--package', package)
        self.assertEqual(checked['catalog'], result['catalog'])
        self.assertEqual(checked['issues'], [])
        self.assertEqual(candidate['provenance'], {
            'loinc_version': 'synthetic', 'loinc_sha256': zip_digest,
            'translation_members': {'pt-BR': 'AccessoryFiles/LinguisticVariants/ptBR11LinguisticVariant.csv'},
        })
        self.assertEqual(candidate['translations']['pt-BR']['ConsumerName'], 'Invented ZIP display')
        bundled_pins = self.check()['catalog']
        self.assertEqual(dict(candidate['alias_matches'][0]['catalog'], diagnostics=[]), bundled_pins)

    def test_full_release_revalidates_aliases_and_records_both_pins(self):
        conditions = {'lab': 'invented-lab', 'local_test': 'LDL1', 'specimen': 'Ser/Plas',
                      'method': '', 'unit': 'mg/dL'}
        rule = {'decision': 'approved', 'version': '1', 'loinc_version': 'synthetic',
                'evidence': 'Synthetic reviewed mapping', 'approved_by': 'Invented human',
                'approved_at': '2026-11-16', 'conditions': conditions, 'loinc': '1234-5', 'ucum': 'mg/dL'}
        self.write_bundle(rules=[rule])
        package = self.full_package(version='synthetic-new')
        result = self.search('gordura ruim', '--package', package)
        self.assertEqual([item['code'] for item in result['candidates']], ['1234-5', '3456-7'])
        match = result['candidates'][0]['alias_matches'][0]
        self.assertTrue(match['revalidated'])
        self.assertEqual(match['catalog']['loinc_version'], 'synthetic')
        self.assertEqual(match['selected_loinc_version'], 'synthetic-new')
        self.assertEqual(result['catalog']['loinc_version'], 'synthetic-new')
        self.assertEqual(self.search('LDL', '--package', package)['candidates'][0]['provenance']['loinc_version'], 'synthetic-new')
        context = dict(AXES, **conditions)
        self.assertEqual(self.check(context=context, rule=rule)['rule_reuse'], 'eligible_for_human_review')
        checked = self.check('--package', package, context=context, rule=rule)
        self.assertEqual(checked['catalog'], result['catalog'])
        self.assertEqual(checked['issues'], [])
        self.assertEqual(checked['proposed_additions']['code.coding']['version'], 'synthetic-new')
        self.assertEqual(checked['rule_reuse'], 'ineligible')
        self.assertEqual(self.check('--package', package, context=context)['rule_reuse'], 'not_requested')

    def test_exact_alias_matches_precede_broad_native_hits_before_limiting(self):
        self.aliases.append(self.alias('crp', 'PCR', 'pt-BR', ['1234-5', '3456-7']))
        self.write_bundle()
        rows = json.loads(json.dumps(ROWS))
        for code in ('0001-1', '0002-2'):
            native = list(ROWS[1])
            native[0], native[8] = code, 'PCR molecular invented test'
            rows.append(native)
        package = self.full_package(rows=rows)
        result = self.search('PCR', '--package', package, '--limit', '1')
        self.assertEqual([item['code'] for item in result['candidates']], ['1234-5'])
        self.assertEqual(result['total_candidates'], 4)
        self.assertTrue(result['truncated'])
        self.assertTrue(result['human_review_required'])
        complete = self.search('PCR', '--package', package, '--limit', '4')
        self.assertEqual([item['code'] for item in complete['candidates']], ['1234-5', '3456-7', '0001-1', '0002-2'])
        self.assertEqual(complete['total_candidates'], 4)
        self.assertFalse(complete['truncated'])
        self.assertTrue(all(item['alias_matches'] for item in complete['candidates'][:2]))
        self.assertTrue(all(not item['alias_matches'] for item in complete['candidates'][2:]))

    def test_search_reports_total_and_truncation_for_native_and_empty_results(self):
        limited = self.search('LDL', '--limit', '1')
        self.assertIn('total_candidates', limited)
        self.assertEqual(limited['total_candidates'], 2)
        self.assertTrue(limited['truncated'])
        empty = self.search('invented unsupported analyte')
        self.assertEqual(empty['total_candidates'], 0)
        self.assertFalse(empty['truncated'])

    def test_full_conflicting_axes_status_or_missing_codes_have_diagnostics(self):
        rows = json.loads(json.dumps(ROWS))
        rows[0][2] = 'SCnc'
        rows[2][7] = 'DEPRECATED'
        rows = [row for row in rows if row[0] != '2345-6']
        package = self.full_package(version='synthetic-new', rows=rows)
        result = self.search('gordura ruim', '--package', package)
        self.assertEqual(result['candidates'], [])
        self.assertEqual(result['catalog']['diagnostics'], [
            {'code': code, 'reason': reason, 'source_loinc_version': 'synthetic',
             'selected_loinc_version': 'synthetic-new'}
            for code, reason in [('1234-5', 'axes_mismatch'), ('2345-6', 'code_absent'), ('3456-7', 'status_mismatch')]
        ])
        checked = self.check('--package', package)
        self.assertEqual(checked['catalog'], result['catalog'])
        self.assertIn('incompatible: property contradicts LOINC axis', checked['issues'])
        self.assertEqual(checked['proposed_additions'], {})


if __name__ == '__main__':
    unittest.main()
