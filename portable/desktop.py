"""Local browser front end. Only a same-origin page may contact the two local workers."""
import http.client, http.server, json, secrets, sys, threading, time, webbrowser
from pathlib import Path

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,code,body,mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def allowed(self,suffix):
        return self.headers.get('Host')==self.server.host and self.path==self.server.prefix+suffix
    def do_GET(self):
        if not self.allowed(''): return self.send_error(404)
        self.server.touched=time.monotonic()
        self.reply(200,self.server.page,'text/html; charset=utf-8')
    def do_POST(self):
        if (not self.allowed('generate') or self.headers.get('Origin')!='http://'+self.server.host
                or self.headers.get_content_type()!='application/json'):
            return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=65536:raise ValueError()
            data=json.loads(self.rfile.read(n))
            bird=data['bird']
            port={'ChatBird':8081,'CodeBird':8082}[bird]
            prompt=data['text']
            if not isinstance(prompt,str) or not 1<=len(prompt)<=8000:raise ValueError()
        except (ValueError,TypeError,KeyError):
            return self.send_error(400)
        self.server.touched=time.monotonic()
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=150)
        try:
            body=json.dumps(dict(messages=[dict(role='system',content='You are PenGuru, a local '+bird+' assistant. Never claim to execute actions.'),dict(role='user',content=prompt)],stream=False,max_tokens=768))
            conn.request('POST','/v1/chat/completions',body,{'Content-Type':'application/json'})
            response=conn.getresponse()
            if response.status!=200:raise ValueError()
            answer=json.loads(response.read(2**20))['choices'][0]['message']['content']
            if not isinstance(answer,str):raise ValueError()
            self.reply(200,json.dumps(dict(answer=answer)).encode())
        except (OSError,http.client.HTTPException,ValueError,KeyError,IndexError,TypeError):
            self.reply(502,json.dumps(dict(error=f'Start llama-server on 127.0.0.1:{port} with the {bird} GGUF.')).encode())
        finally:conn.close()

def server(page):
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
    srv.host='127.0.0.1:'+str(srv.server_port)
    srv.prefix='/'+secrets.token_urlsafe(24)+'/'
    srv.page=page.read_bytes()
    srv.touched=time.monotonic()
    return srv

if __name__=='__main__':
    folder=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
    page=folder/'portable.html'
    if not page.exists():page=folder.parent/'dist/portable.html'
    with server(page) as srv:
        url='http://'+srv.host+srv.prefix
        if '--check' in sys.argv:
            assert b'PenGuru Squad' in srv.page
            sys.exit(0)
        threading.Timer(.3,webbrowser.open,args=[url]).start()
        srv.timeout=2
        while time.monotonic()-srv.touched<3600:srv.handle_request()
