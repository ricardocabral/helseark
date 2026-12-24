"""Draft context reconciliation against invented native FHIR inputs."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator

SKILL = Path(__file__).resolve().parents[1] / 'skills/helseark'
SCRIPT = SKILL / 'scripts/terminology.py'
DRAFT = SKILL / 'examples/terminology/drafts/bilingual-ldl'
SPEC = importlib.util.spec_from_file_location('terminology_context_helper', SCRIPT)
HELPER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HELPER)


class MappingContextTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name).resolve()
        self.observation_path = folder / 'observation.json'
        self.bundle_path = folder / 'bundle.json'
        self.proposal_path = folder / 'proposal.json'
        self.proposal = json.loads((DRAFT / 'mapping-proposal-1.json').read_bytes())
        self.bundle = json.loads((DRAFT / 'bundle.fhir.json').read_bytes())
        self.entry = self.bundle['entry'][1]
        self.observation = self.entry['resource']

    def check(self):
        self.observation_path.write_text(json.dumps(self.observation))
        self.proposal_path.write_text(json.dumps(self.proposal))
        return HELPER.check(None, self.observation_path, self.proposal_path)

    def check_bundle(self, *args, target=None, success=True):
        self.bundle_path.write_text(json.dumps(self.bundle).replace('103.0,', '103.00,'))
        self.proposal_path.write_text(json.dumps(self.proposal))
        paths = self.bundle_path, self.proposal_path
        before = tuple(path.read_bytes() for path in paths)
        wrapper = (
            "import runpy,socket,sys,urllib.request; "
            "socket.socket=lambda *a,**k: (_ for _ in ()).throw(AssertionError('network forbidden')); "
            "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
        )
        result = subprocess.run(
            [sys.executable, '-c', wrapper, str(SCRIPT), 'check',
             '--bundle', str(self.bundle_path), '--proposal', str(self.proposal_path),
             '--target', target if target is not None else self.entry['fullUrl'], *args],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        self.assertEqual(tuple(path.read_bytes() for path in paths), before)
        return json.loads(result.stdout) if success else result.stderr

    def assert_unresolved(self, result, field):
        self.assertEqual(result['decision'], 'human_review_required')
        self.assertTrue(any(field in issue for issue in result['issues']), result['issues'])
        self.assertEqual(result['proposed_additions'], {})

    def test_observation_context_cannot_be_overridden_with_cited_axes(self):
        self.assertEqual(self.check()['issues'], [])
        self.observation['method'] = {'text': 'Direct assay'}
        self.observation['specimen'] = {'display': 'Urine'}
        result = self.check()
        self.assert_unresolved(result, 'Observation.method')
        self.assert_unresolved(result, 'Observation.specimen')

    def test_uninterpreted_codings_and_unresolved_references_block_a_proposal(self):
        self.observation['method'] = {'coding': [{'system': 'urn:invented:method', 'code': 'assay'}]}
        self.observation['specimen']['reference'] = 'https://invented.invalid/Specimen/sample'
        result = self.check()
        self.assert_unresolved(result, 'Observation.method')
        self.assert_unresolved(result, 'specimen reference')

    def add_bundle_specimen(self):
        specimen = {'resourceType': 'Specimen', 'id': 'sample',
                    'type': {'text': 'Serum/plasma'}, 'subject': self.observation['subject']}
        self.bundle['entry'].append({'fullUrl': 'urn:uuid:invented-sample', 'resource': specimen})
        self.observation['specimen']['reference'] = 'Specimen/sample'
        return specimen

    def test_bundle_uses_referenced_specimen_type_alongside_display(self):
        specimen = self.add_bundle_specimen()
        target = 'Observation/' + self.observation['id']
        self.assertEqual(self.check_bundle(target=target)['issues'], [])
        specimen['type'] = {'text': 'Urine'}
        result = self.check_bundle(target=target)
        self.assert_unresolved(result, 'Specimen.type')
        self.assertNotIn('Urine', json.dumps(result))
        specimen['subject'] = {'reference': 'Patient/someone-else'}
        self.assert_unresolved(self.check_bundle(), 'specimen subject')

    def test_ambiguous_specimen_reference_does_not_pick_a_match(self):
        self.add_bundle_specimen()
        self.bundle['entry'].append(self.bundle['entry'][-1])
        self.assert_unresolved(self.check_bundle(), 'specimen reference')

    def test_bundle_specimen_requires_the_same_identifiable_patient(self):
        specimen = self.add_bundle_specimen()
        patient = self.bundle['entry'][0]['resource']
        specimen['subject'] = {'reference': 'Patient/' + patient['id']}
        self.assertEqual(self.check_bundle()['issues'], [])
        del specimen['subject']
        self.assert_unresolved(self.check_bundle(), 'specimen subject')
        for reference in (self.entry['fullUrl'], 'Patient/missing'):
            with self.subTest(reference=reference):
                self.observation['subject'] = specimen['subject'] = {'reference': reference}
                self.assert_unresolved(self.check_bundle(), 'specimen subject')

    def test_matching_text_does_not_hide_codings_without_displays(self):
        specimen = self.add_bundle_specimen()
        self.observation['method']['coding'] = [{'display': 'Calculated'}]
        specimen['type']['coding'] = [{'display': 'Serum/plasma'}]
        self.assertEqual(self.check_bundle()['issues'], [])
        for concept in (self.observation['method'], specimen['type']):
            concept['coding'].append({'system': 'urn:invented', 'code': 'unknown'})
        result = self.check_bundle()
        self.assert_unresolved(result, 'Observation.method')
        self.assert_unresolved(result, 'Specimen.type')

    def test_relative_specimen_reference_respects_base_and_version(self):
        specimen = self.add_bundle_specimen()
        specimen['meta'] = {'versionId': 'v2'}
        self.entry['fullUrl'] = 'https://first.invalid/fhir/Observation/' + self.observation['id']
        self.bundle['entry'][-1]['fullUrl'] = 'https://first.invalid/fhir/Specimen/sample'
        reference = self.observation['specimen']
        reference['reference'] = 'Specimen/sample/_history/v2'
        self.assertEqual(self.check_bundle()['issues'], [])
        reference['reference'] = 'Specimen/sample/_history/v1'
        self.assert_unresolved(self.check_bundle(), 'specimen reference')
        specimen_url = 'https://second.invalid/fhir/Specimen/sample'
        self.bundle['entry'][-1]['fullUrl'] = specimen_url
        reference['reference'] = 'Specimen/sample'
        self.assert_unresolved(self.check_bundle(), 'specimen reference')
        reference['reference'] = specimen_url
        self.observation['subject'] = specimen['subject'] = {'reference': 'Patient/example'}
        self.assert_unresolved(self.check_bundle(), 'specimen subject')

    def test_standalone_resolves_a_contained_specimen(self):
        specimen = self.add_bundle_specimen()
        self.observation['contained'] = [specimen]
        self.observation['specimen']['reference'] = '#sample'
        self.assertEqual(self.check()['issues'], [])
        specimen['type'] = {'coding': [{'display': 'Urine'}]}
        self.assert_unresolved(self.check(), 'Specimen.type')
        specimen['type'] = {'text': 'Serum/plasma'}
        del specimen['subject']
        self.assert_unresolved(self.check(), 'specimen subject')

    def test_observation_component_has_its_own_code_and_quantity(self):
        self.observation['component'] = [{
            'code': {'text': 'Invented component'},
            'valueQuantity': {'value': 103, 'unit': 'mg/dL'},
        }]
        self.observation['code']['coding'][0]['code'] = 'invented-panel'
        self.observation['valueQuantity']['unit'] = 'g/L'
        result = self.check_bundle('--component', '0')
        self.assertEqual(result['issues'], [])
        self.assertEqual(result['source_codings'], [])
        self.assertEqual(result['source_quantity_coding'], {})
        self.assertEqual(result['target'], {'observation': self.entry['fullUrl'], 'component': 0})
        self.assertEqual(result['proposed_additions']['valueQuantity']['code'], 'mg/dL')
        self.observation['method']['text'] = 'Direct assay'
        self.assert_unresolved(self.check_bundle('--component', '0'), 'Observation.method')
        self.assertIn('component', self.check_bundle('--component', '1', success=False))

    def test_bundle_target_must_resolve_to_one_observation(self):
        self.assertIn('target', self.check_bundle(target='Observation/missing', success=False))
        self.bundle['entry'].append(self.entry)
        self.assertIn('target', self.check_bundle(success=False))

    def test_schema_and_helper_agree_on_proposal_shape(self):
        schema = json.loads((SKILL / 'schemas/portable/mapping-proposal.schema.json').read_bytes())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        original = self.proposal
        for index in (1, 2):
            validator.validate(json.loads((DRAFT / f'mapping-proposal-{index}.json').read_bytes()))
        for change in ({'context': {}}, {'evidence': {'unit': ''}}):
            self.proposal = dict(original, **change)
            validator.validate(self.proposal)
            self.assertEqual(self.check()['proposed_additions'], {})
        for change in ({'loinc': None}, {'ucum': {}}, {'context': {'method': None}},
                       {'evidence': {'system': []}}, {'context': {'speciman': 'Serum/plasma'}}):
            self.proposal = dict(original, **change)
            self.assertFalse(validator.is_valid(self.proposal))
            with self.assertRaisesRegex(ValueError, 'proposal'):
                self.check()
        self.proposal = dict(original, rule={'conditions': []})
        self.assertFalse(validator.is_valid(self.proposal))
        self.assert_unresolved(self.check(), 'rule')
