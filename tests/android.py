import hashlib,sys,zipfile
from pathlib import Path
base=Path('android/penguru-squad')
reference=Path('android/reference/penguru-squad-debug.apk')
assert hashlib.sha256(reference.read_bytes()).hexdigest()=='65c5e3fa52eb9b44ead38d970936a3910a25a99d7830d11807670f5304453bf7'
with zipfile.ZipFile(reference) as original:
    assets={p.relative_to(base).as_posix() for p in (base/'assets').rglob('*') if p.is_file()}
    assert len(assets)==14
    assert assets=={p for p in original.namelist() if p.startswith('assets/')}
    for name in assets:
        assert original.read(name)==(base/name).read_bytes(),name
    for abi in ('arm64-v8a','x86_64'):
        name=abi+'/libwhisper-cli.so'
        assert original.read('lib/'+name)==(base/'jniLibs'/name).read_bytes()
    if len(sys.argv)>1:
        with zipfile.ZipFile(sys.argv[1]) as apk:
            assert apk.testzip() is None and len(apk.read('classes.dex'))>10000
            for name in assets|{n for n in original.namelist() if n.startswith('lib/')}:
                assert apk.read(name)==original.read(name),name
assert len(list((base/'src').rglob('*.java')))==11
print('Android reference, 14 assets, both native libraries and Java inventory PASS')
if len(sys.argv)>1:
    with zipfile.ZipFile(sys.argv[1]) as apk:
        worker=apk.read('lib/arm64-v8a/libpenguru-local.so')
        assert worker[:6]==b'\x7fELF\x02\x01' and int.from_bytes(worker[18:20],'little')==183
        assert apk.read('assets/extensions/llama-LICENSE')
        assert b'withGguf(' in apk.read('assets/extensions/local-engine.js')
        assert b'PenGuruGguf' in apk.read('classes.dex')
    print('Bundled ARM64 GGUF worker and Android bridge PASS')
