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
