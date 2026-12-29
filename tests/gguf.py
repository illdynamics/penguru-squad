"""Opt-in real inference test. Supply the verified fixture directory and built worker."""
import hashlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'services/nuxel-penguru'))
from common.runtime_api import RuntimeProfile, GenerationOptions
from runtime.llama_cpp.adapter import LlamaCppRuntime

# bartowski/SmolLM2-135M-Instruct-GGUF, revision 09816acd5d99df7be770d85ea30822623dab342c
root = Path(sys.argv[1]).resolve()
model, = root.glob('*.gguf')
with model.open('rb') as f:
    assert hashlib.file_digest(f, 'sha256').hexdigest() == '2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d'
runtime = LlamaCppRuntime(runner=False)
profile = RuntimeProfile('llama.cpp', 'GGUF', threads=3, context_limit=1024)
manifest = dict(model_id='smol', architecture='llama', files=[dict(size_bytes=model.stat().st_size)])
started = time.monotonic()
assert runtime.load(manifest, str(root), profile)['ok']
for i in range(int(sys.argv[2]) if len(sys.argv)>2 else 4):
    cancel = i % 3 == 1
    options = GenerationOptions(request_id=str(i), max_tokens=128 if cancel else 12)
    text, outcomes = [], []
    for ev in runtime.generate('What is the capital of France?', options):
        if ev.kind == 'loaded':
            assert ev.data['threads'] == 3 and ev.data['context'] == 1024
        elif ev.kind == 'token':
            text.append(ev.data['text'])
            if cancel and len(text) == 1:
                assert not runtime.cancel('unrelated')['ok']
                assert runtime.cancel(str(i))['ok']
        elif ev.kind in ('done','cancelled','oom','error'):
            outcomes.append(ev.kind)
    assert outcomes == ['cancelled' if cancel else 'done'], outcomes
    assert ''.join(text).strip() and runtime.health()['pid'] is None
    print(i, outcomes[0], len(text), 'tokens', flush=True)
runtime.unload('test')
print(f'Elapsed {time.monotonic()-started:.3f}s')
