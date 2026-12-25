# recv.py: takes the measurements snd.js sends and saves them in target/engines
import http.server,os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../target/engines/'); os.makedirs(D,exist_ok=True)
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s):
        n=os.path.basename(s.path); d=s.rfile.read(int(s.headers['Content-Length'])); open(D+n+'.json','wb').write(d); s.send_response(200); s.send_header('Access-Control-Allow-Origin','*'); s.end_headers()
    def log_message(s,*a): pass
http.server.HTTPServer(('127.0.0.1',8178),H).serve_forever()
