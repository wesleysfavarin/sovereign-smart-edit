"""Minimal legacy MCP stdio transport, used when the optional SDK is absent.
Supports the 2025 request/response tool protocol; not a remote server.
"""
import json, sys
from . import __version__, core, integrations
S={'type':'string'}; N={'type':'number'}; B={'type':'boolean'}
K={'type':'array','items':{'type':'array','items':N,'minItems':2,'maxItems':2}}
P={'type':'string','enum':['makemyclip','weftcut']}
TOOLS={
'doctor':(core.doctor,'Check local dependencies and workspace.',{},[]),
'inspect_video':(core.inspect,'Inspect video metadata in the configured workspace.',{'source':S},['source']),
'plan_cuts':(core.plan,'Suggest silence cuts and review transcript; no edits are applied.',{'source':S,'subtitle':S,'threshold_db':N,'min_silence':N,'padding':N},['source']),
'review_speech':(core.speech_review,'Flag possible speech disfluencies for human review.',{'subtitle':S},['subtitle']),
'transcribe_local':(core.transcribe,'Transcribe locally using an installed model.',{'source':S,'output':S,'model_dir':S,'language':S},['source','output','model_dir']),
'render_video':(core.render,'Render approved kept intervals to a new MP4; never overwrite.',{'source':S,'output':S,'keep':K,'aspect':{'type':'string','enum':['16:9','9:16','1:1']},'resolution':{'type':'integer','enum':[720,1080]},'title':S,'github':S,'github_at':N,'outro':S,'denoise':B,'normalize':B,'subtitle':S},['source','output']),
'remap_subtitles':(core.write_subtitles,'Write retimed SRT for approved kept intervals.',{'subtitle':S,'output':S,'keep':K},['subtitle','output','keep']),
'integration_status':(integrations.status,'Report local availability and pinned commits for the four verified offline upstreams.',{},[]),
'integration_capabilities':(integrations.capabilities,'Map the eight skills to local tools and verified external providers.',{},[]),
'probe_integration':(integrations.probe_integration,'Probe a configured local MCP stdio server and list its tools.',{'provider':P,'timeout':N},['provider']),
'autocut_plan':(integrations.autocut_plan,'Build an autocut --dry-run plan from local word timings; never renders or calls an LLM.',{'source':S,'transcript':S,'preset':{'type':'string','enum':['talk','meeting','vlog']},'language':{'type':'string','enum':['en','de']},'protect':K},['source','transcript']),
'silencecutter_plan':(integrations.silencecutter_plan,'Write a new FCPXML with local cutcli; never opens Final Cut or downloads a model.',{'source':S,'output':S,'preset':{'type':'string','enum':['gentle','balanced','aggressive']},'threshold':S,'min_silence':N,'min_speech':N,'pad_before':N,'pad_after':N,'wide_gamut':B},['source','output'])}
VERSIONS={'2024-11-05','2025-03-26','2025-06-18','2025-11-25'}
def dispatch(msg):
    if not isinstance(msg,dict): return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in msg: return None
    base={'jsonrpc':'2.0','id':msg['id']}; method=msg.get('method'); params=msg.get('params',{})
    try:
        if method=='initialize':
            v=params.get('protocolVersion'); result={'protocolVersion':v if v in VERSIONS else '2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'sovereign-smart-edit','version':__version__}}
        elif method=='ping': result={}
        elif method=='tools/list':
            result={'tools':[{'name':n,'description':d,'inputSchema':{'type':'object','properties':p,'required':r,'additionalProperties':False},'annotations':{'readOnlyHint':n in {'doctor','inspect_video','plan_cuts','review_speech','integration_status','integration_capabilities','probe_integration','autocut_plan'},'destructiveHint':False,'openWorldHint':False}} for n,(_,d,p,r) in TOOLS.items()]}
        elif method=='tools/call':
            name=params['name']; args=params.get('arguments',{}); fn,_,props,required=TOOLS[name]
            if not isinstance(args,dict) or set(args)-set(props) or set(required)-set(args): raise ValueError('Invalid tool arguments')
            try: result={'content':[{'type':'text','text':json.dumps(fn(**args),ensure_ascii=False)}]}
            except Exception as e: result={'content':[{'type':'text','text':str(e)}],'isError':True}
        else: return {**base,'error':{'code':-32601,'message':'Method not found'}}
        return {**base,'result':result}
    except (TypeError,ValueError,KeyError,AttributeError) as e: return {**base,'error':{'code':-32602,'message':str(e)}}
def fallback():
    for line in sys.stdin:
        try: reply=dispatch(json.loads(line))
        except (ValueError,TypeError): reply={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
        if reply is not None: print(json.dumps(reply,ensure_ascii=False),flush=True)
def main():
    try: import mcp
    except ImportError: fallback(); return
    from .mcp_server import main as sdk_main
    sdk_main()
if __name__=='__main__': main()
