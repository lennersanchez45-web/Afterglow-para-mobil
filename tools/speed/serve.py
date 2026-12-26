#!/usr/bin/env python3
"""Serves the built game to a real browser and lets the page time itself. Nothing in the game is changed: one script is added on the way out.
serve.py [folder=dist] [port=8124]   results land in target/speed/log.jsonl"""
import http.server,sys,os,json,time
root=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else 'dist');port=int(sys.argv[2]) if len(sys.argv)>2 else 8124
here=os.path.dirname(os.path.abspath(__file__));log=os.path.join(here,'../../target/speed/log.jsonl')
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k):super().__init__(*a,directory=root,**k)
    def log_message(s,*a):pass
    def end_headers(s):s.send_header('Cache-Control','no-cache');super().end_headers()
    def send(s,b,t):s.send_response(200);s.send_header('Content-Type',t);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_GET(s):
        p=s.path.split('?')[0]
        if p=='/bench.js':return s.send(open(here+'/bench.js','rb').read(),'text/javascript')
        if p=='/done':return s.send(b'<title>Speed test done</title><body style="background:#222;color:#aaa;font:16px sans-serif">Speed test done. This tab can be closed.','text/html')
        if p in('/','/index.html') and 'plan=' in s.path:return s.send(open(root+'/index.html','rb').read().replace(b'<meta charset=utf-8>',b'<meta charset=utf-8><script src="/bench.js"></script>',1),'text/html')
        super().do_GET()
    def do_POST(s):
        r=json.loads(s.rfile.read(int(s.headers['Content-Length'])));r['at']=time.strftime('%H:%M:%S');open(log,'a').write(json.dumps(r)+'\n');s.send(b'ok','text/plain')
http.server.ThreadingHTTPServer(('127.0.0.1',port),H).serve_forever()
