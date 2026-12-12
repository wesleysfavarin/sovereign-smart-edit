import argparse,json
from . import core,integrations

def _protect(value):
    try:
        a,b=(float(x) for x in value.split(':'))
    except ValueError as exc: raise argparse.ArgumentTypeError('Use START:END seconds') from exc
    if a<0 or b<=a: raise argparse.ArgumentTypeError('Range must satisfy 0 <= start < end')
    return [a,b]

def main():
    p=argparse.ArgumentParser(description='SOVEREIGN Smart Edit — local video tools'); s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('doctor'); a=s.add_parser('inspect'); a.add_argument('source')
    a=s.add_parser('plan'); a.add_argument('source'); a.add_argument('--subtitle'); a.add_argument('--min-silence',type=float,default=.8)
    a=s.add_parser('transcribe'); a.add_argument('source'); a.add_argument('output'); a.add_argument('--model-dir',required=True); a.add_argument('--language',default='pt')
    a=s.add_parser('render'); a.add_argument('source'); a.add_argument('output'); a.add_argument('--keep-json',help='JSON array of approved kept ranges'); a.add_argument('--aspect',default='16:9'); a.add_argument('--resolution',type=int,default=720); a.add_argument('--title',default=''); a.add_argument('--github',default=''); a.add_argument('--github-at',type=float,default=30); a.add_argument('--outro'); a.add_argument('--denoise',action='store_true'); a.add_argument('--subtitle')
    a=s.add_parser('subtitles'); a.add_argument('subtitle'); a.add_argument('output'); a.add_argument('--keep-json',required=True)
    s.add_parser('integrations'); s.add_parser('capabilities')
    a=s.add_parser('probe'); a.add_argument('provider'); a.add_argument('--timeout',type=float,default=15)
    a=s.add_parser('autocut-plan'); a.add_argument('source'); a.add_argument('transcript'); a.add_argument('--preset',default='talk'); a.add_argument('--language',default='en'); a.add_argument('--protect',action='append',type=_protect,default=[])
    a=s.add_parser('silencecutter-plan'); a.add_argument('source'); a.add_argument('output'); a.add_argument('--preset',default='balanced'); a.add_argument('--threshold',default='auto'); a.add_argument('--min-silence',type=float,default=.6); a.add_argument('--min-speech',type=float,default=.25); a.add_argument('--pad-before',type=float,default=.15); a.add_argument('--pad-after',type=float,default=.25); a.add_argument('--wide-gamut',action='store_true')
    args=vars(p.parse_args()); cmd=args.pop('cmd'); raw=args.pop('keep_json',None)
    if raw is not None: args['keep']=json.loads(raw)
    functions={'doctor':core.doctor,'inspect':core.inspect,'plan':core.plan,'transcribe':core.transcribe,'render':core.render,'subtitles':core.write_subtitles,'integrations':integrations.status,'capabilities':integrations.capabilities,'probe':integrations.probe_integration,'autocut-plan':integrations.autocut_plan,'silencecutter-plan':integrations.silencecutter_plan}
    print(json.dumps(functions[cmd](**args),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
