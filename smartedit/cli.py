import argparse,json
from . import core

def main():
    p=argparse.ArgumentParser(description='SOVEREIGN Smart Edit — local video tools'); s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('doctor'); a=s.add_parser('inspect'); a.add_argument('source')
    a=s.add_parser('plan'); a.add_argument('source'); a.add_argument('--subtitle'); a.add_argument('--min-silence',type=float,default=.8)
    a=s.add_parser('transcribe'); a.add_argument('source'); a.add_argument('output'); a.add_argument('--model-dir',required=True); a.add_argument('--language',default='pt')
    a=s.add_parser('render'); a.add_argument('source'); a.add_argument('output'); a.add_argument('--keep-json',help='JSON array of approved kept ranges'); a.add_argument('--aspect',default='16:9'); a.add_argument('--resolution',type=int,default=720); a.add_argument('--title',default=''); a.add_argument('--github',default=''); a.add_argument('--github-at',type=float,default=30); a.add_argument('--outro'); a.add_argument('--denoise',action='store_true'); a.add_argument('--subtitle')
    a=s.add_parser('subtitles'); a.add_argument('subtitle'); a.add_argument('output'); a.add_argument('--keep-json',required=True)
    args=vars(p.parse_args()); cmd=args.pop('cmd'); raw=args.pop('keep_json',None)
    if raw is not None: args['keep']=json.loads(raw)
    print(json.dumps({'doctor':core.doctor,'inspect':core.inspect,'plan':core.plan,'transcribe':core.transcribe,'render':core.render,'subtitles':core.write_subtitles}[cmd](**args),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
