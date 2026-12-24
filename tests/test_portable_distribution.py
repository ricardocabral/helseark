"""Exercise the files a skills installer can distribute without a checkout."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/helseark'
PERSON = '11111111-1111-4111-8111-111111111111'


class SkillDistributionTests(unittest.TestCase):
    def test_shared_assets_keep_archive_pins_and_notices(self):
        lock = json.loads((ROOT / 'definitions/lock.json').read_bytes())
        pins = {f['path']: f['sha256'] for item in lock['artifacts'] for f in item['files']}
        self.assertEqual((ROOT / 'LICENSE').read_bytes(), (SKILL / 'LICENSE').read_bytes())
        for path in ('definitions/fhir-r4-json-schema/fhir.schema.json',
                     'definitions/docs/r4/cc0-1.0.html', 'definitions/docs/r4/license.html',
                     'schemas/0.1.0/evidence.schema.json'):
            with self.subTest(path=path):
                for base in (ROOT, SKILL):
                    self.assertEqual(hashlib.sha256((base / path).read_bytes()).hexdigest(), pins[path])

    def test_installed_guides_are_local(self):
        for file in SKILL.rglob('*'):
            self.assertFalse(file.is_symlink(), file)
            if file.suffix != '.md':
                continue
            for link in re.findall(r'\]\(([^)]+)\)', file.read_text(encoding='utf-8')):
                if link.startswith(('https://', 'http://', '#', 'mailto:')):
                    continue
                with self.subTest(file=file.relative_to(SKILL), link=link):
                    target = (file.parent / link.partition('#')[0]).resolve()
                    self.assertTrue(target.is_relative_to(SKILL) and target.exists(), target)

    def test_installed_skill_works_without_checkout_or_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp).resolve()
            installed = project / '.agents/skills/helseark'
            shutil.copytree(SKILL, installed, ignore=shutil.ignore_patterns('__pycache__'))
            # Block attempts to read from the source tree or go online in the
            # child processes. Leave the Python environment available.
            (project / 'sitecustomize.py').write_text(
                "import sys\n"
                "def guard(event, args):\n"
                "    if event.startswith('socket.'):\n"
                "        raise RuntimeError('network access')\n"
                f"    if event == 'open' and str(args[0]).startswith({str(ROOT) + '/'!r})"
                " and not str(args[0]).startswith(sys.prefix + '/'):\n"
                "        raise RuntimeError('checkout access')\n"
                "sys.addaudithook(guard)\n")

            def run(script, *args):
                result = subprocess.run(
                    [sys.executable, '-B', installed / 'scripts' / script, *args],
                    cwd=project, env={**os.environ, 'PYTHONPATH': str(project)}, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return json.loads(result.stdout)

            example = installed / 'examples'
            checked = run('validate.py', example / 'drafts/first-import', '--person', PERSON)
            self.assertTrue(checked['valid'] and checked['humanReviewRequired'])
            terms = run('terminology.py', 'search', '--text', 'neutrófilos %')
            self.assertEqual([item['code'] for item in terms['candidates']], ['770-8'])
            private = project / 'private'
            private.mkdir()
            shutil.copyfile(example / 'profile.fhir.json', private / 'profile.fhir.json')
            run('import.py', example / 'sources/source.csv', '--person', PERSON,
                '--root', private, '--name', 'demo')
            draft = private / 'drafts/demo'
            self.assertIn('DRAFT_SCAFFOLD', run('validate.py', draft, '--person', PERSON)['warnings'])
            self.assertEqual(run('query.py', private / 'records', '--person', PERSON)['results'], [])
