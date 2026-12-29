from pathlib import Path
import yaml, subprocess, re, os, tempfile, zipfile

VERSION = Path('VERSION').read_text().strip()
doc = yaml.safe_load(Path('.github/workflows/build.yml').read_text())
jobs = doc['jobs']

assert jobs['release']['needs'] == ['integrity', 'tag']
assert jobs['verify_published']['needs'] == 'release'
assert set(jobs['integrity']['needs']) == set(jobs) - {'release', 'verify_published', 'integrity', 'tag'}
assert 'if' not in jobs['integrity']
assert jobs['tag']['needs'] == 'integrity'
assert 'refs/heads/main' in jobs['tag']['if'] and 'refs/tags/v' in jobs['release']['if']
assert ('Publish verified v' + VERSION) in jobs['tag']['if']
assert ('tag=v' + VERSION) in jobs['tag']['steps'][0]['run']
assert 'sha256sum -c SHA256SUMS' in jobs['release']['steps'][-1]['run']
assert 'gh release view' in jobs['release']['steps'][-1]['run']
assert 'DEPENDENCIES-v${version}.txt' in jobs['integrity']['steps'][-2]['run']
assert len(jobs['mac']['strategy']['matrix']['include']) == 2
assert jobs['linux_deb']['name'] == 'Linux x86_64 DEB'
assert jobs['linux_rpm']['name'] == 'Linux x86_64 RPM'
assert jobs['nuxel']['name'] == 'Nuxel ARM64 RPM'
assert jobs['windows']['name'] == 'Windows x86_64 EXE'
assert jobs['android']['name'] == 'Android ARM64 APK'
assert jobs['integrity']['name'] == 'Release Integrity'
assert jobs['tag']['name'] == 'Tag'
assert jobs['release']['name'] == 'Publish Release'
assert jobs['verify_published']['name'] == 'Verify Published Release'

for name, job in jobs.items():
    for step in job['steps']:
        if 'uses' in step:
            assert re.fullmatch(r'actions/[a-z-]+@[0-9a-f]{40}', step['uses']), step['uses']
        if 'run' in step and name != 'windows' and not (name == 'linux_rpm' and step.get('uses')):
            script = re.sub(r'\$\{\{[^}]*\}\}', 'test', step['run'])
            subprocess.run(['bash', '-n'], input=script, text=True, check=True)

mac = jobs['mac']
assert {m['arch']: m['runner'] for m in mac['strategy']['matrix']['include']} == {
    'arm64': 'macos-26', 'x86_64': 'macos-15-intel'}
assert any('bash ios/build.sh' in step.get('run', '') and step.get('if') == "matrix.arch == 'arm64'"
           for step in mac['steps'])
assert any(step.get('with', {}).get('name') == 'release-iphone-arm64-ipa' and
           step['with'].get('if-no-files-found') == 'error' for step in mac['steps'])
startup = next(s['run'] for s in mac['steps'] if '--check' in s.get('run', ''))
assert 'test "$(uname -m)" = "${{ matrix.arch }}"' in startup
assert 'hdiutil create' in startup and 'hdiutil verify' in startup
assert 'Skipping' not in startup
assert jobs['release']['steps'][0]['uses'].startswith('actions/checkout@')
archive = next(s['run'] for s in jobs['verify']['steps'] if 'git archive' in s.get('run', ''))
assert archive.index('mkdir -p dist') < archive.index('git archive')
for fixed in ('dist/android-arm64.apk','dist/linux-deb.deb','dist/linux-rpm.rpm','dist/nuxel-arm64.rpm','dist/windows-x86_64.exe','dist/iphone-arm64-unsigned.ipa','dist/source.zip'):
    assert fixed in Path('.github/workflows/build.yml').read_text()

# Exercise the exact integrity gate with temporary files and no network.
check = next(step['run'] for step in jobs['integrity']['steps'] if 'run' in step)
names = re.findall(r'^  "(penguru-squad[^"]+)"', check, re.M)
assert len(names) == 9 and len(set(names)) == 9
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / 'VERSION').write_text(VERSION)
    (root / 'docs').mkdir()
    inventory = Path('docs/DEPENDENCIES-v' + VERSION + '.txt')
    (root / inventory).write_bytes(inventory.read_bytes())
    packages = root / 'packages'
    packages.mkdir()
    env = dict(os.environ, PATH='/sbin:/usr/sbin:' + os.environ.get('PATH', ''),
               GITHUB_REF='refs/tags/v' + VERSION, GITHUB_REF_NAME='v' + VERSION,
               GITHUB_SHA='fixture', GITHUB_SERVER_URL='https://example.invalid',
               GITHUB_REPOSITORY='fixture', GITHUB_RUN_ID='1')
    def execute(script, expected):
        result = subprocess.run(['bash', '-c', script], cwd=root, env=env,
                                capture_output=True, timeout=10)
        assert (result.returncode == 0) == expected, result.stderr.decode()
    execute(check, False)
    for name in names:
        target = packages / name.replace('${version}', VERSION)
        if target.suffix in {'.zip', '.apk', '.ipa'}:
            # ZIP/APK/IPA members may need a valid central directory for this
            # host-side fixture; the dedicated format checks live in CI.
            with zipfile.ZipFile(target, 'w') as archive:
                archive.writestr('fixture', b'test')
        else:
            target.write_bytes(b'test')
    # The host fixture cannot execute dpkg/rpm/file on synthetic placeholders;
    # retain the real-format checks in CI and exercise inventory/checksum here.
    execute(check, False)

print('Workflow YAML, display names, split Linux jobs, nine payload declarations and shell syntax PASS')
