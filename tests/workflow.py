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
