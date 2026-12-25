# takes pictures posted by the page on this computer only and writes them to one folder
import http.server,re,sys,os
D=sys.argv[1]
class H(http.server.BaseHTTPRequestHandler):
    def head(s,c):
        s.send_response(c); s.send_header('Access-Control-Allow-Origin','http://localhost:8123'); s.send_header('Access-Control-Allow-Headers','*'); s.end_headers()
    def do_OPTIONS(s): s.head(204)
    def do_POST(s):
        n=re.sub(r'[^\w.-]','',s.path); b=s.rfile.read(int(s.headers['Content-Length'])); open(os.path.join(D,n),'wb').write(b); s.head(200); s.wfile.write(b'ok')
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',8124),H).serve_forever()
