import importlib.util
import unittest
import tempfile
import subprocess
import contextlib
import io
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('publish',Path(__file__).resolve().parents[1]/'scripts/publish.py')
publish=importlib.util.module_from_spec(spec); spec.loader.exec_module(publish)

class PublishTests(unittest.TestCase):
    def test_plan_is_independent(self):
        p=publish.plan()
        self.assertEqual(len(p['mirrors']),4)
        self.assertEqual(p['project']['visibility'],'PUBLIC')
        for m in p['mirrors']:
            self.assertNotEqual(m['source'],m['target'])
            self.assertTrue(m['target'].startswith('https://github.com/wesleysfavarin/'))
            self.assertEqual(m['visibility'],'PRIVATE')
            self.assertNotIn('web-one',m['target'])
    def test_unapproved_destination(self):
        with self.assertRaises(ValueError): publish.remote('sovereign-web-one')
    def test_wrong_account_fails_before_write(self):
        with patch.object(publish,'run',return_value='other-user') as run, patch('sys.argv',['publish.py','--execute']):
            with self.assertRaisesRegex(RuntimeError,'Wrong GitHub account'): publish.main()
            run.assert_called_once_with('gh','api','user','--jq','.login')
    def test_plan_no_network(self):
        with patch.object(publish,'run',side_effect=AssertionError('network')), patch('sys.argv',['publish.py']):
            with contextlib.redirect_stdout(io.StringIO()): publish.main()

    def test_local_history_and_license_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'repo'; root.mkdir()
            def git(*args): return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL,text=True).strip()
            git('init','-b','main'); git('config','user.email','test@example.invalid'); git('config','user.name','Test')
            (root/'LICENSE').write_text((publish.ROOT/'LICENSE').read_text())
            git('add','LICENSE'); git('commit','-m','test'); git('tag','v1')
            git('branch','other')
            result=publish.license_record(root)
            self.assertEqual(result['head'],git('rev-parse','HEAD'))
            expected=publish.refs(root)
            self.assertEqual(len(expected),3)
            bundle=Path(tmp)/'backup.bundle'; git('bundle','create',str(bundle),'--all'); git('bundle','verify',str(bundle))
            self.assertEqual(publish.remote_refs(str(root)),expected)
            (root/'LICENSE').write_text('All rights reserved'); git('commit','-am','change license')
            with self.assertRaisesRegex(RuntimeError,'License text'): publish.license_record(root)
