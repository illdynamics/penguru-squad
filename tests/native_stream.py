"""Run CPU streaming and recovery against a verified SmolLM2 fixture."""
import ctypes as c
import hashlib
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, 'portable')
from models import MODELS

fixture = Path(sys.argv[1])
size, digest = MODELS['small']
assert fixture.stat().st_size == size
with fixture.open('rb') as f:
    assert hashlib.file_digest(f, 'sha256').hexdigest() == digest
engine = c.CDLL(str(Path('dist/native', 'libpenguru.dylib' if sys.platform == 'darwin'
                         else 'libpenguru.so').resolve()))
callback = c.CFUNCTYPE(None, c.c_void_p, c.c_int, c.c_void_p)
engine.pg_stream.argtypes = [c.c_char_p, c.c_char_p, c.c_int, c.c_char_p, c.c_int, callback, c.c_void_p]
engine.pg_cancel.restype = None

def generate(path, cancel=False):
    chunks = []
    @callback
    def update(address, size, _):
        chunks.append(c.string_at(address, size))
        if cancel:
            engine.pg_cancel()
    output = c.create_string_buffer(65536)
    n = engine.pg_stream(bytes(path), b'What is the capital of France?', 0, output, len(output), update, None)
    if cancel:
        assert n == -7 and len(chunks) == 1
    elif path == fixture:
        assert n > 0 and output.value.strip() and chunks[-1] == output.value
        assert all(b.startswith(a) for a,b in zip(chunks,chunks[1:]))
    else:
        assert n < 0 and not chunks

start = time.monotonic()
with tempfile.TemporaryDirectory() as tmp:
    bad = Path(tmp, 'invalid.gguf')
    bad.write_bytes(b'bad')
    for _ in range(int(sys.argv[2])):
        generate(fixture)
        generate(fixture, True)
        generate(bad)
    generate(fixture)
print(f'{sys.argv[2]} stream/cancel/reject cycles plus final recovery in {time.monotonic()-start:.3f}s')
