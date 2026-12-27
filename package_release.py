"""Build the shareable source bundle from an explicit allowlist."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import re

files = ['.vscode/tasks.json','README.md','DEMO.md','package.json','package-lock.json','requirements.txt','tsconfig.json',
         'LICENSE','server.js','local.js','ai.js','ai-check.js','startup.js','flow.js',
         'demo-test.js','agent-test.js','smoke.js','test.js','playwright.config.js',
         'launch.py','sandbox_check.py','package_release.py','.env.example','.gitignore','compose.yaml','Dockerfile','.dockerignore','start.cmd','test.cmd','setup.cmd',
         'data/ndr_events.jsonl','data/sample_conversations.jsonl','data/docs.html','data/verified-pin.json']
for pattern in ['docs/*.md','ui/lab.*','rescue/*.py','tests/*.py','tests/*.js','public-demo/*.js','public-demo/*.css','public-demo/*.woff2',
                'public-demo/index.html','public-demo/LICENSE','public-demo/package.json','public-demo/.gitignore','public-demo/.openai/hosting.json',
                'public-demo/drizzle/*.sql','reports/*.json','reports/*.csv','reports/page-*.png','reports/mobile.png','reports/visual.png']:
    files.extend(p.as_posix() for p in Path('.').glob(pattern))
secrets=[]
for f in ['.tms-key','.tms-graph-key','.env']:
    if Path(f).is_file():
        for line in Path(f).read_text(encoding='utf-8-sig').splitlines():
            if f!='.env' or re.match(r'\w*(KEY|SECRET|TOKEN|PASSWORD)=',line):
                value=line.split('=',1)[-1].strip().strip('"')
                if len(value)>16:secrets.append(value.encode())
for name in files:
    content=Path(name).read_bytes()
    if any(key in content for key in secrets) or re.search(rb'sk-or-v1-[a-zA-Z0-9]{24,}',content):raise ValueError('Credential detected in '+name)
with ZipFile('Dellivery-NDR-Rescue.zip','w',ZIP_DEFLATED) as out:
    for name in sorted(set(files)):out.write(name,'Dellivery-NDR-Rescue/'+name)
with ZipFile('Dellivery-NDR-Rescue.zip') as bundle:
    assert bundle.testzip() is None
    print('Verified',len(bundle.namelist()),'files')

