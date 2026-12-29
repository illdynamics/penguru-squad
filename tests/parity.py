from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[1]
js=(root/'android/assets/public/pwa/nuxel-apps/penguru/local-engine.js').read_text()
revs=dict(re.findall(r"const (\w+)_REV = '([0-9a-f]{40})';",js))
for file,key in [('chatbird-gguf-q4km','CHATBIRD'),('codebird-gguf-q4km','CODEBIRD'),
                 ('sonarbird-onnx-int8-arm64','MINILM'),('sonarbird-speech-whisper-tiny-en','WHISPER')]:
    manifest=json.loads((root/'services/nuxel-penguru/manifests'/(file+'.json')).read_text())
    assert manifest['source_revision']==revs[key],key
print('Core model revision parity PASS')
