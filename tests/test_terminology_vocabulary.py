"""Check the shipped bilingual vocabulary against its public coverage contract."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
VOCABULARY = ROOT / 'vocabulary'


class ShippedVocabularyTest(unittest.TestCase):
    def test_count_markers_keep_shipped_absolute_and_relative_aliases_separate(self):
        script = ROOT / 'skills/helseark/scripts/terminology.py'
        for term, code, property_code in [('neutrophils#', '751-8', 'NCnc'), ('neut %', '770-8', 'NFr')]:
            with self.subTest(term=term):
                output = subprocess.check_output([sys.executable, str(script), 'search', '--text', term], text=True)
                result = json.loads(output)
                self.assertEqual([(row['code'], row['axes']['property']) for row in result['candidates']], [(code, property_code)])
                self.assertTrue(result['human_review_required'])

    def test_english_differential_counts_with_explicit_markers(self):
        script = ROOT / 'skills/helseark/scripts/terminology.py'
        for name, absolute, relative in (
            ('Basophils', '704-7', '706-2'), ('Eosinophils', '711-2', '713-8'),
            ('Lymphocytes', '731-0', '736-9'), ('Monocytes', '742-7', '5905-5'),
            ('Neutrophils', '751-8', '770-8'),
        ):
            for marker, expected in (('#', absolute), ('%', relative)):
                with self.subTest(name=name, marker=marker):
                    raw = subprocess.check_output([sys.executable, str(script), 'search',
                                                   '--text', name + marker])
                    self.assertEqual([row['code'] for row in json.loads(raw)['candidates']], [expected])

    def test_brazilian_label_retrieval_preserves_specimen_timing_and_count_ambiguity(self):
        script = ROOT / 'skills/helseark/scripts/terminology.py'
        cases = {
            'Hemácias': {'789-8'}, 'Hematócrito': {'4544-3'}, 'Plaquetas': {'777-3'},
            'Linfócitos': {'731-0', '736-9'}, 'Linfócitos %': {'736-9'},
            'Neutrófilos %': {'770-8'}, 'Glicemia média estimada': {'27353-2'},
            'Glicose': {'2345-7', '14749-6'}, 'Glicemia': {'2345-7', '1558-6'},
            'Sódio': {'2951-2'}, 'Potássio': {'2823-3'}, 'Ferritina': {'2276-4', '14723-1'},
            'Ureia': {'3091-6', '22664-7'}, 'Albumina': {'1751-7', '14957-5'},
            'Colesterol LDL calculado': {'13457-7', '39469-2'},
            'Cálcio': {'17861-6', '6874-2', '17862-4'},
            'Cálcio - urina 24 h': {'6874-2', '14637-3', '18488-7', '25362-5'},
        }
        for term, codes in cases.items():
            with self.subTest(term=term):
                raw = subprocess.check_output([sys.executable, str(script), 'search', '--text', term])
                response = json.loads(raw)
                found = response['candidates']
                self.assertTrue(codes <= {item['code'] for item in found})
                self.assertTrue(response['human_review_required'])
                if term.endswith('%'):
                    self.assertEqual({item['axes']['property'] for item in found}, {'NFr'})
                if term.endswith('24 h'):
                    self.assertEqual({(r['axes']['time'], r['axes']['system']) for r in found},
                                     {('24H', 'Urine')})

    def test_manifest_pins_every_shipped_definition_and_notice(self):
        self.assertTrue((VOCABULARY / 'manifest.json').is_file(), 'fresh checkout needs a usable vocabulary')
        manifest = json.loads((VOCABULARY / 'manifest.json').read_text())
        self.assertEqual(manifest['format'], 2)
        self.assertEqual(set(manifest['languages']), {'en', 'pt-BR'})
        for name, expected in manifest['artifacts'].items():
            self.assertEqual(hashlib.sha256((VOCABULARY / name).read_bytes()).hexdigest(), expected, name)
        self.assertTrue({'loinc.csv', 'pt-BR.csv', 'ucum.xml', 'aliases.json', 'mappings.json'}.issubset(manifest['artifacts']))
        self.assertTrue({'LICENSES/LOINC.txt', 'LICENSES/UCUM.txt', 'LICENSES/Janusmed.txt'}.issubset(manifest['artifacts']))

    def test_authorized_janusmed_aliases_cover_both_languages_without_clinical_approval(self):
        self.assertTrue((VOCABULARY / 'aliases.json').is_file(), 'Janusmed bilingual seed is missing')
        aliases = json.loads((VOCABULARY / 'aliases.json').read_text())['aliases']
        catalog = {row['LOINC_NUM'] for row in csv.DictReader(io.StringIO((VOCABULARY / 'loinc.csv').read_text()))}
        by_family = {}
        for alias in aliases:
            self.assertEqual(alias['review_status'], 'retrieval_only')
            self.assertTrue(alias['candidates'])
            self.assertTrue(set(alias['candidates']).issubset(catalog))
            if alias['source']['name'] == 'Janusmed':
                self.assertIsInstance(alias['source']['synonym_id'], int)
                by_family.setdefault(alias['source']['metric'], set()).add(alias['language'])
        for family in ['LDL', 'HDL', 'TOTAL_CHOLESTEROL', 'TRIGLYCERIDES', 'HB1AC', 'TSH', 'CREATININE', 'HEMOGLOBIN', 'CRP', 'WBC', 'NEUTROPHILS', 'NEUTROPHILS_ABS']:
            self.assertTrue({'en', 'pt-BR'}.issubset(by_family[family]), family)
        self.assertEqual(json.loads((VOCABULARY / 'mappings.json').read_text())['rules'], [])
        by_term = {a['term'].casefold(): a for a in aliases}
        self.assertIn('mau colesterol', by_term)
        self.assertIn('hemoglobina glicada', by_term)
        self.assertGreater(len(by_term['ldl']['candidates']), 1)
        definitions = {row['LOINC_NUM']: row for row in csv.DictReader(io.StringIO((VOCABULARY / 'loinc.csv').read_text()))}
        for alias in aliases:
            metric = alias['source']['metric']
            if metric in ('NEUTROPHILS', 'NEUTROPHILS_ABS'):
                expected = 'NFr' if metric == 'NEUTROPHILS' else 'NCnc'
                self.assertEqual({definitions[code]['PROPERTY'] for code in alias['candidates']}, {expected}, alias['id'])

    def test_official_definitions_retain_distinct_methods_and_count_properties(self):
        self.assertTrue((VOCABULARY / 'loinc.csv').is_file(), 'official starter definitions are missing')
        rows = {row['LOINC_NUM']: row for row in csv.DictReader(io.StringIO((VOCABULARY / 'loinc.csv').read_text()))}
        self.assertEqual(rows['13457-7']['METHOD_TYP'], 'Calculated')
        self.assertEqual(rows['18262-6']['METHOD_TYP'], 'Direct assay')
        self.assertEqual(rows['770-8']['PROPERTY'], 'NFr')
        self.assertEqual(rows['751-8']['PROPERTY'], 'NCnc')
        self.assertEqual(rows['4548-4']['PROPERTY'], 'MFr')
        self.assertEqual(rows['59261-8']['PROPERTY'], 'SFr')
        self.assertTrue(all(row['STATUS'] == 'ACTIVE' for row in rows.values()))
        translated = {row['LOINC_NUM']: row for row in csv.DictReader(io.StringIO((VOCABULARY / 'pt-BR.csv').read_text()))}
        self.assertTrue(set(translated).issubset(rows))
        self.assertIn('1988-5', translated)
        self.assertEqual(translated['1988-5']['COMPONENT'], 'Proteína C Reativa')


if __name__ == '__main__':
    unittest.main()
