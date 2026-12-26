# load.py DIST PORT MBIT   serves a build over a line of that speed (0: as fast as it goes), nothing kept by the browser; the page reports when Drive can be pressed
import sys,os,time,threading,json
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
root,port,mbit=os.path.abspath(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]); L=threading.Lock(); free=[0.0]; sent=[0]
JS=b"<script>addEventListener('load',()=>{const i=setInterval(()=>{if(!document.getElementById('go').disabled){clearInterval(i);fetch('/r',{method:'POST',body:JSON.stringify({ready:Math.round(performance.now()),lead:document.getElementById('lead').textContent.slice(0,40)})}).then(()=>location.replace('/done'))}},20);setTimeout(()=>fetch('/r',{method:'POST',body:JSON.stringify({stuck:document.getElementById('lead').textContent})}),45000)})</script>"
class S(SimpleHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def __init__(s,*a,**k): super().__init__(*a,directory=root,**k)
    def log_message(s,*a): pass
    def do_POST(s):
        d=s.rfile.read(int(s.headers['Content-Length'])); print(json.dumps({**json.loads(d),'MB':round(sent[0]/1e6,1),'who':'Chrome' if 'Chrome' in s.headers['User-Agent'] else 'Safari'}),flush=True); sent[0]=0; s.send_response(204); s.send_header('Content-Length','0'); s.end_headers()
    def do_GET(s):
        p=s.path.split('?')[0]
        if p=='/': p='/index.html'
        f=root+p; b=open(f,'rb').read() if os.path.isfile(f) else None
        if p=='/done': b=b'ok'
        if b is None: return s.send_error(404)
        if p=='/index.html': b=b.replace(b'<meta charset=utf-8>',b'<meta charset=utf-8>'+JS,1)
        s.send_response(200); s.send_header('Content-Type','text/html' if p=='/done' else s.guess_type(f)); s.send_header('Content-Length',str(len(b))); s.send_header('Cache-Control','no-store'); s.end_headers()
        for i in range(0,len(b),65536):
            c=b[i:i+65536]
            if mbit:
                with L: free[0]=max(free[0],time.time())+len(c)*8/mbit/1e6; t=free[0]
                time.sleep(max(0,t-time.time()))
            s.wfile.write(c); sent[0]+=len(c)
ThreadingHTTPServer(('127.0.0.1',port),S).serve_forever()
