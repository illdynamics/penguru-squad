import http.client,json,sys,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'portable')
from desktop import server
with server(Path('dist/portable.html')) as srv:
    thread=threading.Thread(target=srv.serve_forever,daemon=True)
    thread.start()
    def request(method,path,origin='http://invalid',bird='CodeBird'):
        c=http.client.HTTPConnection(srv.host,timeout=3)
        c.request(method,path,None if method=='GET' else json.dumps(dict(bird=bird,text='test')),{'Origin':origin,'Content-Type':'application/json'})
        r=c.getresponse()
        body=r.read()
        c.close()
        return r.status,body
    assert request('GET','/')[0]==404
    assert request('GET',srv.prefix)==(200, srv.page)
    path=srv.prefix+'generate'
    assert request('POST',path)[0]==403
    assert request('POST',path,'http://'+srv.host,'other')[0]==400
    payload = json.dumps(dict(bird='CodeBird', text='test')).encode()
    for extra in [("Content-Length", str(len(payload))), ("Transfer-Encoding", "chunked")]:
        c=http.client.HTTPConnection(srv.host, timeout=3)
        c.putrequest("POST", path)
        c.putheader("Origin","http://"+srv.host)
        c.putheader("Content-Type","application/json")
        c.putheader("Content-Length",str(len(payload)))
        c.putheader(*extra)
        c.endheaders(payload)
        assert c.getresponse().status==400
        c.close()
    srv.shutdown()
print('Desktop loopback, session path and origin checks PASS')
