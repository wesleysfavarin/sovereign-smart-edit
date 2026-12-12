#!/usr/bin/env python3
"""Explicit, non-force publication of Smart Edit and independent upstream mirrors.
Default prints the plan. Run with --execute only on an authenticated machine.
"""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

OWNER = 'wesleysfavarin'
PROJECT = 'sovereign-smart-edit'
UPSTREAMS = {
    'smartedit-mirror-makemyclip': 'MakeMyClip/editor',
    'smartedit-mirror-silencecutter': 'Sankew/SilenceCutter',
    'smartedit-mirror-autocut': 'trsdn/autocut',
    'smartedit-mirror-weftcut': 'WeftCut/WeftCut',
}
ROOT = Path(__file__).resolve().parents[1]

def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True, env={**os.environ, 'GIT_TERMINAL_PROMPT':'0'}).strip()

def remote(name):
    if name not in (*UPSTREAMS, PROJECT):
        raise ValueError('Unapproved repository name')
    return f'https://github.com/{OWNER}/{name}.git'

def plan():
    return {'owner': OWNER, 'project': {'name':PROJECT,'visibility':'PUBLIC'},
            'mirrors':[{'source':f'https://github.com/{source}.git','target':remote(name),'visibility':'PRIVATE'} for name,source in UPSTREAMS.items()],
            'policy':'No force pushes, no upstream writes, disable Actions on new mirrors, verify licenses and exact refs, preserve local bundles.'}

def refs(repo):
    raw = run('git','for-each-ref','--format=%(objectname) %(refname)','refs/heads','refs/tags',cwd=repo)
    return dict((ref,sha) for sha,ref in (line.split() for line in raw.splitlines()))

def remote_refs(url):
    raw=run('git','ls-remote','--refs','--heads','--tags',url)
    return dict((ref,sha) for sha,ref in (line.split() for line in raw.splitlines()))

def ensure_destination(name, visibility, *, disable_actions=False):
    full=f'{OWNER}/{name}'
    # Fail closed for ambiguous view errors (not a confirmed absent repo).
    p=subprocess.run(['gh','api',f'repos/{full}'],capture_output=True,text=True)
    if p.returncode:
        if 'HTTP 404' not in p.stderr:
            raise RuntimeError(f'Cannot verify destination {full}: {p.stderr.strip()}')
        run('gh','repo','create',full,'--'+visibility.lower())
    info=json.loads(run('gh','api',f'repos/{full}'))
    if info['full_name'].lower()!=full.lower() or info['fork'] or info['visibility'].upper()!=visibility or not info.get('permissions',{}).get('push'):
        raise RuntimeError(f'Unexpected destination identity, visibility or permission: {full}')
    if disable_actions:
        run('gh','api','--method','PUT',f'repos/{full}/actions/permissions','-F','enabled=false')
        permissions=json.loads(run('gh','api',f'repos/{full}/actions/permissions'))
        if permissions.get('enabled') is not False:
            raise RuntimeError(f'Could not disable Actions for {full}')
    return remote(name)

def license_record(repo):
    head=run('git','rev-parse','HEAD',cwd=repo)
    for name in ('LICENSE','LICENSE.md','LICENSE.txt','COPYING'):
        try: body=subprocess.check_output(['git','show',f'{head}:{name}'],cwd=repo,stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError: continue
        if b'Permission is hereby granted' not in body or b'without restriction' not in body or b'copyright' not in body.lower():
            raise RuntimeError('License text does not match expected MIT license; review manually')
        return {'head':head,'license':'MIT (root text checked; nested assets need separate review)','license_path':name,'license_sha256':hashlib.sha256(body).hexdigest()}
    raise RuntimeError('No recognized root license; review manually')

def publish_mirror(name, source, backups):
    upstream=f'https://github.com/{source}.git'
    with tempfile.TemporaryDirectory(prefix='smartedit-mirror-') as tmp:
        repo=Path(tmp)/'mirror.git'
        run('git','clone','--bare',upstream,str(repo))
        record=license_record(repo)
        expected=refs(repo)
        if not expected: raise RuntimeError('Empty source')
        bundle=backups/f'{name}-{record["head"][:12]}.bundle'
        if not bundle.exists(): run('git','bundle','create',str(bundle),'--all',cwd=repo)
        run('git','bundle','verify',str(bundle),cwd=repo)
        if not expected.items() <= dict((ref,sha) for sha,ref in (line.split() for line in run('git','bundle','list-heads',str(bundle)).splitlines())).items():
            raise RuntimeError('Backup does not contain all expected refs')
        url=ensure_destination(name,'PRIVATE',disable_actions=True)
        existing=remote_refs(url)
        # Never overwrite existing independently modified branches/tags.
        if any(expected.get(ref)!=sha for ref,sha in existing.items()):
            raise RuntimeError(f'{name} already contains different refs; reconcile manually')
        run('git','push',url,'--all',cwd=repo)
        run('git','push',url,'--tags',cwd=repo)
        if remote_refs(url)!=expected: raise RuntimeError('Remote verification failed')
        return {**record,'source':upstream,'target':url,'refs':expected,'bundle':bundle.name,'verified':True}

def publish_project():
    if run('git','status','--porcelain',cwd=ROOT): raise RuntimeError('Commit or remove local changes before publishing')
    head=run('git','rev-parse','HEAD',cwd=ROOT)
    if run('git','branch','--show-current',cwd=ROOT)!='main': raise RuntimeError('Expected main branch')
    url=ensure_destination(PROJECT,'PUBLIC')
    # The supplied project is an independent repository. Never overwrite unrelated main.
    existing=remote_refs(url)
    if 'refs/heads/main' in existing:
        run('git','fetch',url,'refs/heads/main',cwd=ROOT)
        run('git','merge-base','--is-ancestor',existing['refs/heads/main'],head,cwd=ROOT)
    run('git','push',url,'HEAD:refs/heads/main',cwd=ROOT)
    if remote_refs(url).get('refs/heads/main')!=head: raise RuntimeError('Project push verification failed')
    return {'target':url,'head':head,'verified':True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--backups',type=Path,default=Path.home()/'SmartEditBackups')
    args=p.parse_args()
    if not args.execute:
        print(json.dumps(plan(),indent=2)); return
    if run('gh','api','user','--jq','.login').lower()!=OWNER.lower():
        raise RuntimeError('Wrong GitHub account')
    run('gh','auth','setup-git')
    args.backups=args.backups.expanduser().resolve(); args.backups.mkdir(parents=True,exist_ok=True)
    if args.backups==ROOT or ROOT in args.backups.parents: raise RuntimeError('Keep backups outside public project')
    report={'mirrors':[]}
    path=args.backups/'publication-report.json'
    try:
        report['project']=publish_project()
        for name,source in UPSTREAMS.items():
            report['mirrors'].append(publish_mirror(name,source,args.backups))
            path.write_text(json.dumps(report,indent=2)+'\n')
    finally:
        path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
