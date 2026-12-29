"""Protect historical Android inputs independently of generated build products."""
import hashlib, json, os, re
from pathlib import Path
import xml.etree.ElementTree as ET
version = Path('VERSION').read_text().strip()
assert re.fullmatch(r'\d+\.\d{1,2}\.\d{1,2}', version)
assert json.loads(Path('package.json').read_text())['version'] == version
manifest = ET.parse('android/penguru-squad/AndroidManifest.xml').getroot()
ns = '{http://schemas.android.com/apk/res/android}'
a,b,c = map(int,version.split('.'))
assert manifest.get(ns+'versionName') == version
assert int(manifest.get(ns+'versionCode')) == 10000+a*10000+b*100+c
linux = Path('packaging/linux.sh').read_text()
assert linux.count('Version: ${version}') == 2
assert 'penguru-squad_${version}_amd64.deb' in linux
ios = Path('ios/build.sh').read_text()
assert 'CFBundleShortVersionString=version' in ios and 'CFBundleVersion=version' in ios
assert 'penguru-squad-${version}-iphone-arm64-unsigned.ipa' in ios
for script in (linux, ios):
    assert "version=$(tr -d '[:space:]' < VERSION)" in script
assert 'penguru-squad-v${version}.zip' in Path('.github/workflows/build.yml').read_text()
assert 'penguru-squad-${version}-android-debug.apk' in Path('.github/workflows/build.yml').read_text()
if os.getenv('GITHUB_REF_TYPE') == 'tag':
    assert os.environ['GITHUB_REF_NAME'] == 'v'+version
changed = set()
rows = Path('docs/recovered/android-blobs.tsv').read_text().splitlines()
assert len(rows)==32
for row in rows:
    mode,sha,path = row.split('\t')
    data = Path(path).read_bytes()
    if hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()!=sha:
        changed.add(path.split('penguru-squad/')[-1])
assert changed == {'README.md','AndroidManifest.xml','scripts/build-apk.sh','scripts/stage-web.sh'}, changed
print('Version and 28 unchanged Android blobs PASS')
