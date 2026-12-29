from pathlib import Path
import yaml,subprocess,re
doc=yaml.load(Path('.github/workflows/build.yml').read_text(),Loader=yaml.BaseLoader)
jobs=doc['jobs']
assert set(jobs['release']['needs'])==set(jobs)-{'release'}
assert len(jobs['mac']['strategy']['matrix']['include'])==2
for name,job in jobs.items():
    for step in job['steps']:
        if 'run' in step and name!='windows':
            script=re.sub(r'\$\{\{[^}]*\}\}','test',step['run'])
            subprocess.run(['bash','-n'],input=script,text=True,check=True)
print('Workflow YAML, dependencies and shell syntax PASS')
mac = jobs['mac']
assert {m['arch']: m['runner'] for m in mac['strategy']['matrix']['include']} == {
    'arm64': 'macos-26', 'x86_64': 'macos-15-intel'}
startup = next(s['run'] for s in mac['steps'] if '--check' in s.get('run',''))
assert 'test "$(uname -m)" = "${{ matrix.arch }}"' in startup
assert 'Skipping' not in startup
assert jobs['release']['steps'][0]['uses'].startswith('actions/checkout@')
archive = next(s['run'] for s in jobs['verify']['steps'] if 'git archive' in s.get('run',''))
assert archive.index('mkdir -p dist') < archive.index('git archive')
