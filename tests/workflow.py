from pathlib import Path
import yaml,subprocess,re
doc=yaml.load(Path('.github/workflows/build.yml').read_text(),Loader=yaml.BaseLoader)
jobs=doc['jobs']
assert jobs['release']['needs'] == ['integrity','tag']
assert set(jobs['integrity']['needs']) == set(jobs) - {'release', 'integrity', 'tag'}
assert 'if' not in jobs['integrity']
assert jobs['tag']['needs'] == 'integrity'
assert "refs/heads/main" in jobs['tag']['if'] and "refs/tags/v" in jobs['release']['if']
assert "Publish verified v" + Path("VERSION").read_text().strip() in jobs['tag']['if']
assert "tag=v" + Path("VERSION").read_text().strip() in jobs['tag']['steps'][0]['run']
assert 'sha256sum -c SHA256SUMS' in jobs['release']['steps'][-1]['run']
assert 'gh release view' in jobs['release']['steps'][-1]['run']
assert 'DEPENDENCIES-v${version}.txt' in jobs['integrity']['steps'][-2]['run']
assert len(jobs['mac']['strategy']['matrix']['include'])==2
for name,job in jobs.items():
    for step in job['steps']:
        if 'uses' in step: assert re.fullmatch(r'actions/[a-z-]+@[0-9a-f]{40}',step['uses'])
        if 'run' in step and name!='windows':
            script=re.sub(r'\$\{\{[^}]*\}\}','test',step['run'])
            subprocess.run(['bash','-n'],input=script,text=True,check=True)
print('Workflow YAML, dependencies and shell syntax PASS')
mac = jobs['mac']
assert {m['arch']: m['runner'] for m in mac['strategy']['matrix']['include']} == {
    'arm64': 'macos-26', 'x86_64': 'macos-15-intel'}
assert any('bash ios/build.sh' in step.get('run','') and step.get('if')=="matrix.arch == 'arm64'" for step in mac['steps'])
assert any(step.get('with',{}).get('name')=='release-iphone' and step['with'].get('if-no-files-found')=='error' for step in mac['steps'])
startup = next(s['run'] for s in mac['steps'] if '--check' in s.get('run',''))
assert 'test "$(uname -m)" = "${{ matrix.arch }}"' in startup
assert 'Skipping' not in startup
assert jobs['release']['steps'][0]['uses'].startswith('actions/checkout@')
archive = next(s['run'] for s in jobs['verify']['steps'] if 'git archive' in s.get('run',''))
assert archive.index('mkdir -p dist') < archive.index('git archive')

# Exercise the exact publication selection with temporary files and no network.
import os, tempfile, zipfile
version = Path('VERSION').read_text().strip()
check = next(step['run'] for step in jobs['integrity']['steps'] if 'run' in step)
publish = jobs['release']['steps'][-1]['run'].split('test "$(gh api')[0]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / 'VERSION').write_text(version)
    (root/'docs').mkdir()
    inventory = Path('docs/DEPENDENCIES-v' + version + '.txt')
    (root/inventory).write_bytes(inventory.read_bytes())
    packages = root / 'packages'
    packages.mkdir()
    env = dict(os.environ, PATH='/sbin:/usr/sbin:' + os.environ.get('PATH',''), GITHUB_REF='refs/tags/v'+version, GITHUB_REF_NAME='v'+version, GITHUB_SHA='fixture',
               GITHUB_SERVER_URL='https://example.invalid', GITHUB_REPOSITORY='fixture', GITHUB_RUN_ID='1')
    def execute(script, expected):
        result = subprocess.run(['bash','-c',script],cwd=root,env=env,capture_output=True,timeout=10)
        assert (result.returncode == 0) == expected, result.stderr
    execute(check, False)
    names = re.findall(r'^  "(penguru-squad[^"]+)"',check,re.M)
    assert len(set(names)) == 9
    for name in names:
        with zipfile.ZipFile(packages / name.replace('${version}', version),'w') as archive:
            archive.writestr('fixture', b'test')
    execute(check, True)
    # A release that already exists is preserved; publication still checks
    # the exact downloaded checksums and eleven-asset surface.
    fake_bin = root / 'bin'
    fake_bin.mkdir()
    (fake_bin / 'gh').write_text("""#!/usr/bin/env bash
if [[ "$1" == "release" && "$2" == "view" ]]; then exit 0; fi
if [[ "$1" == "api" && "$*" == *"git/ref/tags"* ]]; then echo fixture; exit 0; fi
if [[ "$1" == "release" && "$2" == "download" ]]; then
  cp packages/SHA256SUMS packages/BUILD.txt "$4/"
  while IFS= read -r f; do cp "packages/$f" "$4/"; done < <(cut -c67- packages/SHA256SUMS)
  exit 0
fi
exit 1
""")
    (fake_bin / 'gh').chmod(0o755)
    env['PATH'] = str(fake_bin) + ':/sbin:/usr/sbin:' + env['PATH']
    execute(publish, True)
    env['PATH'] = '/sbin:/usr/sbin:' + os.environ.get('PATH','')
    env.update(GITHUB_REF_NAME='v9.9.9')
    execute(publish, False)
    env.update(GITHUB_REF='refs/heads/main', GITHUB_REF_NAME='main')
    execute(publish, True)
    (packages / names[0].replace('${version}', version)).write_bytes(b'changed')
    execute(publish, False)
print('Missing artifact, nine-file checksum and post-check mutation gates PASS')
