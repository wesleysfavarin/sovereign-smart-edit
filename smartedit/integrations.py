"""Verified, offline-first adapters for the four independent upstream mirrors.

The registry is data, not vendored code. No adapter installs a dependency,
writes to an upstream, opens a browser, or calls a remote API. MCP probes talk
to a local stdio process only; CLI adapters run with explicit, bounded args.
"""
from __future__ import annotations

import json
import math
import os
import queue
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import __version__, core

MANIFEST = Path(__file__).with_name('upstreams.json')

SKILLS = {
    'speech-intelligence': {
        'local_tools': ['transcribe_local', 'review_speech'],
        'external': ['makemyclip', 'autocut'],
    },
    'smart-cut': {
        'local_tools': ['inspect_video', 'plan_cuts', 'render_video'],
        'external': ['makemyclip', 'silencecutter', 'autocut'],
    },
    'cinematic-engine': {
        'local_tools': ['render_video'],
        'external': ['weftcut', 'makemyclip'],
    },
    'audio-intelligence': {
        'local_tools': ['render_video'],
        'external': ['autocut', 'weftcut'],
    },
    'brand-identity': {
        'local_tools': ['render_video'],
        'external': [],
    },
    'subtitle-intelligence': {
        'local_tools': ['transcribe_local', 'remap_subtitles'],
        'external': ['makemyclip'],
    },
    'social-media-engine': {
        'local_tools': ['render_video'],
        'external': ['makemyclip'],
    },
    'export-quality': {
        'local_tools': ['render_video', 'inspect_video'],
        'external': ['makemyclip', 'silencecutter', 'autocut', 'weftcut'],
    },
}


def _load() -> list[dict]:
    doc = json.loads(MANIFEST.read_text(encoding='utf-8'))
    if doc.get('schema') != 1:
        raise RuntimeError('Unsupported integration manifest schema')
    upstreams = doc.get('upstreams') or []
    ids = [u['id'] for u in upstreams]
    if len(ids) != 4 or len(set(ids)) != 4:
        raise RuntimeError('Expected four independent upstreams')
    for u in upstreams:
        if len(u.get('commit', '')) != 40 or any(c not in '0123456789abcdef' for c in u['commit']):
            raise RuntimeError(f'Invalid pinned commit for {u["id"]}')
        if u.get('license') != 'MIT':
            raise RuntimeError(f'Only MIT upstreams are approved: {u["id"]}')
        if 'web-one' in (u.get('mirror') or '').lower():
            raise RuntimeError('Web One must never be part of this registry')
    return upstreams


def _provider(provider: str) -> dict:
    for item in _load():
        if item['id'] == provider:
            return item
    raise ValueError(f'Unknown integration: {provider}')


def _env_path(name: str) -> str | None:
    value = os.environ.get(name)
    return str(Path(value).expanduser()) if value else None


def _which(token: str) -> str | None:
    if os.path.sep in token or token.startswith('~'):
        p = Path(token).expanduser()
        return str(p) if p.is_file() and os.access(p, os.X_OK) else None
    return shutil.which(token)


def _split(value: str | None) -> list[str] | None:
    if not value:
        return None
    parts = shlex.split(value)
    return parts or None


def _command(up: dict) -> tuple[list[str] | None, dict[str, str], str]:
    """Return (argv, extra_env, mode) for a provider without running it."""
    if up['id'] == 'autocut' and (source := _env_path('SMARTEDIT_AUTOCUT_SRC')):
        source = Path(source); candidates = [source, source / 'src']
        for base in candidates:
            if (base / 'autocut' / 'cli.py').is_file():
                env = {'PYTHONPATH': str(base) + (os.pathsep + os.environ['PYTHONPATH'] if os.environ.get('PYTHONPATH') else '')}
                return [sys.executable, '-m', 'autocut.cli'], env, 'source'
    if custom := _split(os.environ.get(up.get('command_env', ''))):
        if _which(custom[0]):
            return custom, {}, 'environment'
    if up['interface'] == 'cli':
        if custom := _env_path(up.get('command_env', '')):
            if _which(custom):
                return [custom], {}, 'environment'
        token = up['command'][0]
        if found := _which(token):
            return [found], {}, 'path'
        return None, {}, 'missing'
    token = up['command'][0]
    if found := _which(token):
        return [found, *up['command'][1:]], {}, 'path'
    return None, {}, 'missing'


def _git_head(path: Path) -> str | None:
    for candidate in (path, path.parent, path.parent.parent):
        try:
            result = subprocess.run(
                ['git', '-C', str(candidate), 'rev-parse', 'HEAD'],
                capture_output=True, text=True, timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if result.returncode == 0:
            return result.stdout.strip()
    return None


def _version(up: dict, cmd: list[str], extra: dict[str, str] | None = None) -> str | None:
    args = up.get('version_args')
    if not args:
        return None
    # For an MCP command such as `clip mcp`, ask the executable for its version
    # instead of launching the server with an extra argument.
    base = cmd[:1] if up['interface'] == 'mcp' else cmd
    try:
        result = subprocess.run(
            [*base, *args], capture_output=True, text=True, timeout=5,
            env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', **(extra or {})},
        )
    except (OSError, subprocess.SubprocessError):
        return None
    text = (result.stdout or result.stderr).strip().splitlines()
    return text[0][:200] if text else None


def status() -> dict:
    """Report local availability and the exact mirrored commit for each provider."""
    providers = []
    for up in _load():
        cmd, extra, mode = _command(up)
        available = bool(cmd)
        local_commit = None
        if up['id'] == 'autocut' and mode == 'source':
            local_commit = _git_head(Path(os.environ['SMARTEDIT_AUTOCUT_SRC']).expanduser())
        elif cmd:
            local_commit = _git_head(Path(cmd[0]).resolve().parent)
        providers.append({
            'id': up['id'],
            'name': up['name'],
            'interface': up['interface'],
            'available': available,
            'mode': mode,
            'command': cmd[0] if cmd else None,
            'version': _version(up, cmd, extra) if cmd else None,
            'pinned_commit': up['commit'],
            'local_commit': local_commit,
            'pinned_match': local_commit == up['commit'] if local_commit else None,
            'mirror': up['mirror'],
            'license': up['license'],
            'execution': up['local_execution'],
            'skills': up['skills'],
        })
    return {
        'offline': True,
        'network_calls': False,
        'workspace': str(core.workspace()),
        'providers': providers,
        'verified_at': json.loads(MANIFEST.read_text(encoding='utf-8'))['verified_at'],
    }


def capabilities() -> dict:
    """Map the eight skills to local tools and the four verified providers."""
    providers = status()['providers']
    by_id = {p['id']: p for p in providers}
    skills = []
    for name, spec in SKILLS.items():
        external = []
        for provider in spec['external']:
            item = by_id[provider]
            external.append({
                'id': provider,
                'available': item['available'],
                'interface': item['interface'],
                'execution': item['execution'],
            })
        skills.append({
            'name': name,
            'local_tools': spec['local_tools'],
            'external': external,
        })
    return {
        'offline': True,
        'skills': skills,
        'providers': [
            {
                'id': p['id'],
                'name': p['name'],
                'available': p['available'],
                'interface': p['interface'],
                'execution': p['execution'],
                'pinned_commit': p['pinned_commit'],
            }
            for p in providers
        ],
        'unified_mcp': {
            'server': 'sovereign-smart-edit',
            'local_tools': [
                'doctor', 'inspect_video', 'plan_cuts', 'review_speech',
                'transcribe_local', 'render_video', 'remap_subtitles',
            ],
            'integration_tools': [
                'integration_status', 'integration_capabilities',
                'probe_integration', 'autocut_plan', 'silencecutter_plan',
            ],
        },
        'notes': 'Status never starts an MCP server. probe_integration starts only the configured local stdio process.',
    }


def _run_capture(args: list[str], *, timeout: float, env: dict[str, str] | None = None,
                 cwd: str | None = None) -> tuple[str, str]:
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout, cwd=cwd,
            env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', **(env or {})},
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f'Integration timed out after {timeout:.0f}s') from exc
    except OSError as exc:
        raise RuntimeError(f'Could not start integration: {exc}') from exc
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or 'Integration failed')[-2000:])
    return result.stdout, result.stderr


def probe_integration(provider: str, timeout: float = 15) -> dict:
    """Run initialize + tools/list against a configured local MCP stdio server."""
    up = _provider(provider)
    if up['interface'] != 'mcp':
        raise ValueError(f'{provider} is a CLI integration; use its plan tool or status')
    if not 1 <= timeout <= 60:
        raise ValueError('Timeout must be between 1 and 60 seconds')
    cmd, extra, mode = _command(up)
    if not cmd:
        raise RuntimeError(
            f'{provider} is not installed. Set {up["command_env"]} to its local MCP command.'
        )
    payload = '\n'.join(json.dumps(message, ensure_ascii=False) for message in [
        {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
            'protocolVersion': '2025-06-18', 'capabilities': {},
            'clientInfo': {'name': 'sovereign-smart-edit', 'version': __version__},
        }},
        {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
        {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list', 'params': {}},
    ]) + '\n'
    proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', **extra},
    )
    streams: queue.Queue[str | None] = queue.Queue()
    errors: queue.Queue[str | None] = queue.Queue()

    def pump(stream, sink):
        try:
            for line in stream:
                sink.put(line)
        except (OSError, ValueError):
            pass
        finally:
            sink.put(None)

    for stream, sink in ((proc.stdout, streams), (proc.stderr, errors)):
        threading.Thread(target=pump, args=(stream, sink), daemon=True).start()

    initialized = None
    tools = None
    err_lines: list[str] = []
    timed_out = False
    try:
        try:
            proc.stdin.write(payload)
            proc.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        deadline = time.monotonic() + timeout
        while initialized is None or tools is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                break
            try:
                line = streams.get(timeout=min(remaining, .25))
            except queue.Empty:
                if proc.poll() is not None:
                    break
                continue
            if line is None:
                break
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(message, dict):
                continue
            if str(message.get('id')) == '1' and 'result' in message:
                initialized = message['result']
            if str(message.get('id')) == '2' and 'result' in message:
                tools = message['result'].get('tools')
        while True:
            try:
                line = errors.get_nowait()
            except queue.Empty:
                break
            if line:
                err_lines.append(line.rstrip())
    finally:
        try:
            proc.stdin.close()
        except (OSError, ValueError):
            pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        for stream in (proc.stdout, proc.stderr):
            try:
                stream.close()
            except (OSError, ValueError):
                pass
    if initialized is None or tools is None:
        detail = '\n'.join(err_lines).strip()[-1200:]
        reason = 'timed out' if timed_out else 'failed'
        raise RuntimeError(
            f'{provider} MCP handshake {reason} after {timeout:.0f}s'
            + (f': {detail}' if detail else '')
        )
    return {
        'provider': provider,
        'pinned_commit': up['commit'],
        'mode': mode,
        'protocol': initialized.get('protocolVersion'),
        'server': initialized.get('serverInfo'),
        'tools': [
            {
                'name': item.get('name'),
                'description': (item.get('description') or '')[:500],
            }
            for item in tools if isinstance(item, dict)
        ],
        'offline_transport': 'local stdio',
        'note': 'The upstream server runs locally; its own code and permissions are outside Smart Edit.',
    }


def autocut_plan(source: str, transcript: str, preset: str = 'talk',
                 language: str = 'en', protect: list[list[float]] | None = None) -> dict:
    """Build an autocut cut plan offline; never renders, never enables the LLM."""
    up = _provider('autocut')
    cmd, extra, mode = _command(up)
    if not cmd:
        raise RuntimeError(
            'autocut is not installed. Set SMARTEDIT_AUTOCUT_SRC to a pinned checkout '
            'or SMARTEDIT_AUTOCUT_BIN to the local executable.'
        )
    if preset not in ('talk', 'meeting', 'vlog'):
        raise ValueError('Preset must be talk, meeting or vlog')
    if language not in ('en', 'de'):
        raise ValueError('Language must be en or de')
    src = core.path(source)
    tx = core.path(transcript)
    if tx.suffix.lower() != '.json':
        raise ValueError('autocut requires a word-timings JSON transcript')
    ranges = []
    for pair in protect or []:
        if len(pair) != 2:
            raise ValueError('Protect ranges need two numbers')
        a, b = float(pair[0]), float(pair[1])
        if not all(map(math.isfinite, (a, b))) or a < 0 or b <= a:
            raise ValueError('Invalid protect range')
        ranges.append((a, b))
    ws = core.workspace()
    ws.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='smartedit-autocut-', dir=str(ws)) as tmp:
        root = Path(tmp)
        work = root / 'work'
        work.mkdir()
        args = [*cmd, str(src), '--dry-run', '--transcript', str(tx),
                '--root', str(root), '--workdir', str(work),
                '--preset', preset, '--language', language]
        for a, b in ranges:
            args += ['--protect', f'{a}:{b}']
        stdout, _ = _run_capture(args, timeout=600, env=extra, cwd=str(root))
        plan_path = work / 'cut_plan.json'
        if not plan_path.is_file():
            raise RuntimeError('autocut did not write cut_plan.json')
        plan = json.loads(plan_path.read_text(encoding='utf-8'))
    return {
        'provider': 'autocut',
        'pinned_commit': up['commit'],
        'local_commit': _git_head(Path(os.environ['SMARTEDIT_AUTOCUT_SRC']).expanduser()) if mode == 'source' else None,
        'mode': mode,
        'source': str(src),
        'transcript': str(tx),
        'plan': plan,
        'rendered': False,
        'llm': False,
        'offline': True,
        'log': stdout.strip().splitlines()[-8:],
    }


def silencecutter_plan(source: str, output: str, preset: str = 'balanced',
                       threshold: str = 'auto', min_silence: float = .6,
                       min_speech: float = .25, pad_before: float = .15,
                       pad_after: float = .25, wide_gamut: bool = False) -> dict:
    """Write a new FCPXML with cutcli; never opens Final Cut or downloads a model."""
    up = _provider('silencecutter')
    cmd, extra, mode = _command(up)
    if not cmd:
        raise RuntimeError(
            'cutcli is not installed. Set SMARTEDIT_SILENCECUTTER_BIN to a local cutcli build.'
        )
    if preset not in ('gentle', 'balanced', 'aggressive'):
        raise ValueError('Preset must be gentle, balanced or aggressive')
    if threshold != 'auto':
        try:
            value = float(threshold)
        except ValueError as exc:
            raise ValueError('Threshold must be auto or a number in dB') from exc
        if not -90 <= value <= -10:
            raise ValueError('Threshold must be auto or between -90 and -10 dB')
    if not .1 <= min_silence <= 20 or not .05 <= min_speech <= 20:
        raise ValueError('Invalid silence or speech duration')
    if not 0 <= pad_before <= 2 or not 0 <= pad_after <= 2:
        raise ValueError('Invalid padding')
    src = core.path(source)
    dst = core.path(output, output=True)
    if dst.suffix.lower() != '.fcpxml':
        raise ValueError('Output must be .fcpxml')
    args = [*cmd, str(src), '-o', str(dst), '--preset', preset,
            '--threshold', threshold, '--min-silence', f'{min_silence}',
            '--min-speech', f'{min_speech}', '--pad-before', f'{pad_before}',
            '--pad-after', f'{pad_after}']
    if wide_gamut:
        args.append('--wide-gamut')
    try:
        stdout, _ = _run_capture(args, timeout=900, env=extra)
        if not dst.is_file() or dst.stat().st_size == 0:
            raise RuntimeError('cutcli did not write the FCPXML')
        head = dst.read_text(encoding='utf-8')[:200]
        if 'fcpxml' not in head:
            raise RuntimeError('Generated file is not an FCPXML')
    except Exception:
        # The destination did not exist before this call; never leave a partial file
        # that would block an exclusive retry.
        dst.unlink(missing_ok=True)
        raise
    return {
        'provider': 'silencecutter',
        'pinned_commit': up['commit'],
        'local_commit': _git_head(Path(cmd[0]).resolve().parent) if mode != 'source' else None,
        'mode': mode,
        'source': str(src),
        'output': str(dst),
        'bytes': dst.stat().st_size,
        'preset': preset,
        'threshold': threshold,
        'transcribed': False,
        'opened_in_final_cut': False,
        'offline': True,
        'log': stdout.strip().splitlines()[-8:],
    }
