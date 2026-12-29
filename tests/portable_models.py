import hashlib,io,sys,tempfile
from pathlib import Path
sys.path.insert(0,'portable')
import models

java = Path('android/local/LocalGguf.java').read_text()
for size,digest in models.MODELS.values():
    assert digest in java and str(size)+'L' in java
with tempfile.TemporaryDirectory() as d:
    models.ROOT = Path(d)
    models.MODELS['test'] = (4,hashlib.sha256(b'GGUF').hexdigest())
    models.install('test',4,io.BytesIO(b'GGUF'))
    for body in [b'',b'1234',b'GGU']:
        try: models.install('test',4,io.BytesIO(body))
        except ValueError: pass
        else: raise AssertionError('bad upload accepted')
        assert models.path('test').read_bytes() == b'GGUF'
        assert len(list(models.ROOT.iterdir())) == 1
print('Android model parity and atomic portable imports PASS')
from unittest.mock import patch, MagicMock
import json
for role in ('ChatBird','CodeBird'):
    item = json.loads(Path('services/nuxel-penguru/manifests/'+role.lower()+'-gguf-q4km.json').read_text())
    assert item['source_url'] == 'https://huggingface.co/'+models.SOURCES[role]
    assert item['source_revision'] == models.SOURCES[role].split('/')[3]
with tempfile.TemporaryDirectory() as d, patch('urllib.request.build_opener') as opener:
    models.ROOT = Path(d)
    models.SOURCES['test'] = 'author/name/resolve/rev/file'
    for accepted,revision in [(1,'rev'),(False,'rev'),(True,'wrong')]:
        try: models.download('test',revision,accepted,'abc')
        except ValueError: pass
        else: raise AssertionError('missing consent accepted')
    opener.assert_not_called()
    opener.return_value.open.return_value = io.BytesIO(b'GGUF')
    models.download('test','rev',True,'abc')
    assert models.path('test').read_bytes() == b'GGUF'
    assert not models.transfers
    class Cancel(io.BytesIO):
        def read(self,n):
            models.stop_transfer('abc')
            return super().read(n)
    opener.return_value.open.return_value = Cancel(b'GGUF')
    try: models.download('test','rev',True,'abc')
    except ValueError: pass
    else: raise AssertionError('cancel ignored')
    assert not models.transfers and models.path('test').read_bytes() == b'GGUF'
print('Revision consent, download and cancellation PASS')

# Exercise the packaged HTTP boundary, including the browser file upload and consent paths.
import http.client, threading
from desktop import server
with tempfile.TemporaryDirectory() as d, server(Path('dist/portable.html')) as srv:
    models.ROOT = Path(d)
    thread = threading.Thread(target=srv.serve_forever,daemon=True)
    thread.start()
    def send(op, data, mime, valid=True):
        client = http.client.HTTPConnection(srv.host,timeout=4)
        client.request('POST',srv.prefix+op,data,{'Origin':'http://'+srv.host if valid else 'https://other.invalid','Content-Type':mime})
        response = client.getresponse()
        response.read()
        client.close()
        return response.status
    try:
        assert send('import/test',b'GGUF','application/octet-stream',False)==403
        assert send('import/test',b'GGUF','application/octet-stream')==200
        assert send('import/test',b'fake','application/octet-stream')==400
        assert send('import/unknown',b'GGUF','application/octet-stream')==403
        with patch('urllib.request.build_opener') as opener:
            opener.return_value.open.return_value = io.BytesIO(b'GGUF')
            for accepted,status in [(False,400),(True,200)]:
                body = json.dumps(dict(slot='test',accepted=accepted,ticket='abc',revision='rev'))
                assert send('download',body,'application/json')==status
            opener.assert_called_once()
    finally:
        srv.shutdown()
        thread.join(2)
print('Portable import and download HTTP boundaries PASS')
