import unittest, subprocess, sys, json
from smartedit.mcp_stdio import dispatch
class MCPTests(unittest.TestCase):
    def test_handshake_and_tools(self):
        reqs=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18'}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'doctor','arguments':{}}}]
        p=subprocess.run([sys.executable,'-c','from smartedit.mcp_stdio import fallback; fallback()'],input='\n'.join(map(json.dumps,reqs))+'\n',text=True,capture_output=True,check=True)
        r=[json.loads(x) for x in p.stdout.splitlines()]; tools={t['name'] for t in r[1]['result']['tools']}; self.assertEqual(len(r),3); self.assertEqual(r[0]['result']['protocolVersion'],'2025-06-18'); self.assertEqual(len(tools),12); self.assertTrue({'doctor','render_video','integration_status','probe_integration','autocut_plan','silencecutter_plan'}<=tools); self.assertIn('offline_render',json.loads(r[2]['result']['content'][0]['text']))
    def test_invalid_tool_args(self):
        r=dispatch({'id':1,'method':'tools/call','params':{'name':'render_video','arguments':{}}}); self.assertEqual(r['error']['code'],-32602)
