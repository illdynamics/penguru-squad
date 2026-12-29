"""Local browser front end. Only a same-origin page may contact the two local workers."""
import http.client, http.server, json, secrets, sys, threading, time, webbrowser
from pathlib import Path
# Isolated Linux launcher uses -I. Import only the packaged sibling module.
if not getattr(sys, 'frozen', False):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import models

class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 10
    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass  # A browser may drop idle speculative connections.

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
        return self.headers.get_all('Host')==[self.server.host] and self.path==self.server.prefix+suffix
    def do_GET(self):
        if not self.allowed(''): return self.send_error(404)
        self.server.touched=time.monotonic()
        self.reply(200,self.server.page,'text/html; charset=utf-8')
    def do_POST(self):
        upload = next((k for k in models.MODELS if self.allowed('import/'+k)),None)
        if (not (self.allowed('generate') or self.allowed('cancel') or self.allowed('download') or upload) or self.headers.get_all('Origin')!=['http://'+self.server.host]
                or self.headers.get_content_type()!=('application/octet-stream' if upload else 'application/json')):
            return self.send_error(403)
        try:
            lengths = self.headers.get_all('Content-Length', [])
            if 'Transfer-Encoding' in self.headers or len(lengths) != 1 or not lengths[0].isdigit():
                raise ValueError()
            n=int(lengths[0])
            if upload:
                models.install(upload,n,self.rfile)
                return self.reply(200,b'{"ok":true}')
            if not 0<n<=65536:raise ValueError()
            raw = self.rfile.read(n)
            if len(raw) != n: raise ValueError()
            data=json.loads(raw)
            if not isinstance(data,dict): raise ValueError()
            ticket = data.get('ticket')
            if self.allowed('cancel'):
                if not isinstance(ticket,str) or not ticket: raise ValueError()
                models.cancel(ticket)
                return self.reply(200,b'{"ok":true}')
            if self.allowed('download'):
                models.download(data['slot'],data['revision'],data['accepted'],ticket)
                return self.reply(200,b'{"ok":true}')
            bird=data['bird']
            port={'ChatBird':8081,'CodeBird':8082}[bird]
            prompt=data['text']
            if not isinstance(prompt,str) or not 1<=len(prompt)<=8000:raise ValueError()
        except (ValueError,TypeError,KeyError,RecursionError):
            return self.send_error(400)
        self.server.touched=time.monotonic()
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=150)
        try:
            body=json.dumps(dict(messages=[dict(role='system',content='You are PenGuru, a local '+bird+' assistant. Never claim to execute actions.'),dict(role='user',content=prompt)],stream=False,max_tokens=768))
            conn.request('POST','/v1/chat/completions',body,{'Content-Type':'application/json'})
            response=conn.getresponse()
            if response.status!=200:raise ValueError()
            raw = response.read(2**20 + 1)
            if len(raw) > 2**20: raise ValueError()
            answer=json.loads(raw)['choices'][0]['message']['content']
            if not isinstance(answer,str) or not answer.strip():raise ValueError()
            self.reply(200,json.dumps(dict(answer=answer)).encode())
        except (OSError,http.client.HTTPException,ValueError,KeyError,IndexError,TypeError,RecursionError):
            self.reply(502,json.dumps(dict(error=f'Start llama-server on 127.0.0.1:{port} with the {bird} GGUF.')).encode())
        finally:conn.close()

class LocalServer(http.server.ThreadingHTTPServer):
    def __init__(self, *args):
        self.slots = threading.BoundedSemaphore(12)
        super().__init__(*args)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


def server(page):
    srv=LocalServer(('127.0.0.1',0),Handler)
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
            if getattr(sys,'frozen',False) or models.LIB.exists():
                import ctypes
                assert ctypes.CDLL(str(models.LIB)).pg_generate(None,None,0,None,0)==-1
            sys.exit(0)
        threading.Timer(.3,webbrowser.open,args=[url]).start()
        srv.timeout=2
        while time.monotonic()-srv.touched<3600:srv.handle_request()
