import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from smartedit import integrations

ENV_KEYS = (
    'SMARTEDIT_WORKSPACE', 'SMARTEDIT_AUTOCUT_SRC', 'SMARTEDIT_AUTOCUT_BIN',
    'SMARTEDIT_SILENCECUTTER_BIN', 'SMARTEDIT_MAKEMYCLIP_MCP',
    'SMARTEDIT_WEFTCUT_MCP',
)


@contextmanager
def isolated_env(**values):
    clean = {key: value for key, value in os.environ.items() if key not in ENV_KEYS}
    with patch.dict(os.environ, clean, clear=True):
        os.environ.update(values)
        yield


def write_script(root, name, body):
    path = Path(root) / name
    path.write_text('#!/usr/bin/env python3\n' + body, encoding='utf-8')
    path.chmod(0o755)
    return path


class ManifestTests(unittest.TestCase):
    def test_four_verified_mit_mirrors(self):
        items = integrations._load()
        self.assertEqual({item['id'] for item in items}, {'makemyclip', 'silencecutter', 'autocut', 'weftcut'})
        for item in items:
            self.assertEqual(item['license'], 'MIT')
            self.assertEqual(len(item['commit']), 40)
            self.assertTrue(item['mirror'].startswith('https://github.com/wesleysfavarin/'))
            self.assertNotIn('web-one', item['mirror'])
            self.assertNotEqual(item['source'].rstrip('/'), item['mirror'].rstrip('/'))
            self.assertEqual(len(item['license_sha256']), 64)

    def test_unknown_provider(self):
        with self.assertRaises(ValueError):
            integrations._provider('not-a-provider')


class StatusTests(unittest.TestCase):
    def test_status_is_offline_and_lists_all(self):
        with isolated_env():
            result = integrations.status()
        self.assertTrue(result['offline'])
        self.assertFalse(result['network_calls'])
        self.assertEqual(len(result['providers']), 4)
        for provider in result['providers']:
            self.assertIn('pinned_commit', provider)
            self.assertIn('execution', provider)

    def test_capabilities_cover_eight_skills_and_tools(self):
        with isolated_env():
            result = integrations.capabilities()
        self.assertEqual(len(result['skills']), 8)
        self.assertEqual(len(result['providers']), 4)
        self.assertEqual(len(result['unified_mcp']['integration_tools']), 5)
        self.assertIn('integration_status', result['unified_mcp']['integration_tools'])

    def test_cli_detection_and_version(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = write_script(temp, 'cutcli', """
import sys
if '--help' in sys.argv or '--version' in sys.argv:
    print('usage: cutcli <clip.mp4> [options]')
    raise SystemExit(0)
print('fake cutcli')
""")
            with isolated_env(SMARTEDIT_SILENCECUTTER_BIN=str(fake)):
                result = integrations.status()
            provider = next(item for item in result['providers'] if item['id'] == 'silencecutter')
            self.assertTrue(provider['available'])
            self.assertEqual(provider['mode'], 'environment')
            self.assertIn('cutcli', provider['version'])


class MCPProbeTests(unittest.TestCase):
    def test_probe_local_stdio_server(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = write_script(temp, 'fake_mcp.py', """
import json, sys
if '--version' in sys.argv:
    print('fake-mcp 1.0')
    raise SystemExit(0)
for line in sys.stdin:
    message = json.loads(line)
    if message.get('method') == 'initialize':
        print(json.dumps({'jsonrpc':'2.0','id':message['id'],'result':{
            'protocolVersion':'2025-06-18','capabilities':{'tools':{}},
            'serverInfo':{'name':'fake','version':'1.0'}}}), flush=True)
    elif message.get('method') == 'tools/list':
        print(json.dumps({'jsonrpc':'2.0','id':message['id'],'result':{'tools':[
            {'name':'timeline_show','description':'read'}]}}), flush=True)
""")
            with isolated_env(SMARTEDIT_WEFTCUT_MCP=f'{sys.executable} {fake}'):
                result = integrations.probe_integration('weftcut', timeout=5)
            self.assertEqual(result['protocol'], '2025-06-18')
            self.assertEqual(result['server']['name'], 'fake')
            self.assertEqual(result['tools'][0]['name'], 'timeline_show')
            self.assertEqual(result['pinned_commit'], next(
                item['commit'] for item in integrations._load() if item['id'] == 'weftcut'))

    def test_probe_rejects_cli_provider(self):
        with self.assertRaises(ValueError):
            integrations.probe_integration('autocut')

    def test_probe_keeps_stdin_open_for_delayed_tools(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = write_script(temp, 'delayed_mcp.py', """
import json, sys, threading, time
def delayed(message):
    time.sleep(.3)
    print(json.dumps({'jsonrpc':'2.0','id':message['id'],'result':{'tools':[
        {'name':'weftcut_status','description':'status'},
        {'name':'launch_weftcut','description':'launch'}]}}), flush=True)
while True:
    line = sys.stdin.readline()
    if not line:
        break
    message = json.loads(line)
    if message.get('method') == 'initialize':
        print(json.dumps({'jsonrpc':'2.0','id':message['id'],'result':{
            'protocolVersion':'2025-06-18','capabilities':{'tools':{}},
            'serverInfo':{'name':'delayed','version':'1.0'}}}), flush=True)
    elif message.get('method') == 'tools/list':
        threading.Thread(target=delayed, args=(message,), daemon=True).start()
""")
            with isolated_env(SMARTEDIT_WEFTCUT_MCP=f'{sys.executable} {fake}'):
                result = integrations.probe_integration('weftcut', timeout=5)
            self.assertEqual(result['server']['name'], 'delayed')
            self.assertEqual([tool['name'] for tool in result['tools']],
                             ['weftcut_status', 'launch_weftcut'])

    def test_probe_reports_missing_command(self):
        with isolated_env():
            with self.assertRaises(RuntimeError):
                integrations.probe_integration('weftcut')


class SilenceCutterAdapterTests(unittest.TestCase):
    def test_stub_contract_writes_fcpxml_without_opening_editor(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp) / 'workspace'; workspace.mkdir()
            (workspace / 'input.mp4').write_bytes(b'stub')
            args_file = Path(temp) / 'args.txt'
            fake = write_script(temp, 'cutcli', f"""
import os, pathlib, sys
args = sys.argv[1:]
if '--help' in args or '--version' in args:
    print('usage: cutcli <clip.mp4> [options]')
    raise SystemExit(0)
pathlib.Path({str(args_file)!r}).write_text('\\n'.join(args))
out = pathlib.Path(args[args.index('-o') + 1])
out.write_text('<?xml version="1.0"?><fcpxml version="1.13"></fcpxml>')
print('fake cutcli')
""")
            with isolated_env(SMARTEDIT_WORKSPACE=str(workspace), SMARTEDIT_SILENCECUTTER_BIN=str(fake)):
                result = integrations.silencecutter_plan('input.mp4', 'cut.fcpxml')
            self.assertTrue(Path(result['output']).is_file())
            args = args_file.read_text()
            self.assertIn('-o', args)
            self.assertNotIn('--open', args)
            self.assertNotIn('--transcribe', args)
            self.assertFalse(result['opened_in_final_cut'])
            self.assertFalse(result['transcribed'])


class AutocutAdapterTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('SMARTEDIT_AUTOCUT_SRC'), 'set SMARTEDIT_AUTOCUT_SRC to a pinned autocut checkout')
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
    def test_real_offline_dry_run(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp) / 'workspace'; workspace.mkdir()
            video = workspace / 'input.mp4'
            subprocess.check_call([
                'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=320x180:rate=30:duration=5',
                '-f', 'lavfi', '-i', 'aevalsrc=if(between(t\\,0.5\\,1.5)+between(t\\,2.5\\,3.5)\\,0.25*sin(440*2*PI*t)\\,0):s=48000:d=5',
                '-c:v', 'libx264', '-c:a', 'aac', '-shortest', str(video),
            ])
            (workspace / 'words.json').write_text(json.dumps({
                'wordTimings': [
                    {'word': 'Olá', 'startTime': .55, 'endTime': .9},
                    {'word': 'pessoal', 'startTime': .95, 'endTime': 1.35},
                    {'word': 'hoje', 'startTime': 2.55, 'endTime': 2.9},
                    {'word': 'vamos', 'startTime': 2.95, 'endTime': 3.35},
                ],
                'text': 'Olá pessoal hoje vamos',
            }), encoding='utf-8')
            with isolated_env(
                SMARTEDIT_WORKSPACE=str(workspace),
                SMARTEDIT_AUTOCUT_SRC=os.environ['SMARTEDIT_AUTOCUT_SRC'],
            ):
                result = integrations.autocut_plan('input.mp4', 'words.json')
            self.assertEqual(result['provider'], 'autocut')
            self.assertFalse(result['rendered'])
            self.assertFalse(result['llm'])
            self.assertAlmostEqual(result['plan']['duration'], 5.0, places=1)
            self.assertTrue(result['plan']['removed'])
            self.assertEqual(result['pinned_commit'], next(
                item['commit'] for item in integrations._load() if item['id'] == 'autocut'))


if __name__ == '__main__':
    unittest.main()
