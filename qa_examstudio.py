"""Read-only ExamStudio release checks. Python standard library only.
Run inside the project: python qa_examstudio.py
Optional local server checks: python qa_examstudio.py --http
"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from urllib.request import urlopen
import json, math, re, sys
from collections import Counter

ROOT = Path(__file__).resolve().parent
PAGES = ('index.html','excel-modules.html','excel.html','etl.html','payroll.html','regression.html','audit.html','mock.html')
BANKS = {'questions.json':17,'film_questions.json':20,'etl_questions.json':34,'payroll_questions.json':31,'regression_questions.json':35}
SCRIPTS = ('script.js','audit.js','audit-worker.js','mock.js')
PYTHON = ('verify_questions.py','extend_questions.py','extend_pcards.py','verify_film.py','verify_etl.py','verify_payroll.py','verify_regression.py','connect_navigation.py','connect_mock.py')
REQUIRED = (*PAGES,*BANKS,*SCRIPTS,*PYTHON,'style.css','vendor/sql-wasm.js','vendor/sql-wasm.wasm')
counts=Counter()

def check(ok,label,detail=''):
    status='PASS' if ok else 'FAIL'; counts[status]+=1
    print(f'{status} | {label}' + (f' | {detail}' if detail else ''))
    return ok

def read(name):
    return (ROOT/name).read_text(encoding='utf-8-sig')

class Page(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True); self.ids=[]; self.refs=[]; self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'): self.ids.append(a['id'])
        for k in ('href','src'):
            if a.get(k): self.refs.append(a[k])

print('ExamStudio final quality assurance (read-only)')
print('Project:',ROOT)
missing=[f for f in REQUIRED if not (ROOT/f).is_file() or (ROOT/f).stat().st_size==0]
check(not missing,'Required project files',', '.join(missing) if missing else f'{len(REQUIRED)} present')
all_banks={}
for name,expected in BANKS.items():
    try:
        rows=json.loads(read(name)); assert isinstance(rows,list),'expected a JSON array'
        errors=[]; ids=[]
        for q in rows:
            if not isinstance(q,dict): errors.append('not an object'); continue
            qid=q.get('id'); ids.append(qid)
            if not isinstance(qid,str) or not qid.strip(): errors.append('missing ID')
            for k in ('question','source','sql' if name=='questions.json' else 'method'):
                if not isinstance(q.get(k),str) or not q[k].strip(): errors.append(f'{qid}: missing {k}')
            kind=q.get('kind','number'); a=q.get('answer')
            if kind in ('number','percent'):
                if type(a) not in (int,float) or not math.isfinite(a): errors.append(f'{qid}: invalid numeric answer')
            elif kind in ('text','date'):
                if not isinstance(a,str) or not a.strip(): errors.append(f'{qid}: invalid text/date answer')
            else: errors.append(f'{qid}: unknown kind {kind}')
        if len(set(ids))!=len(ids): errors.append('duplicate IDs within this bank')
        if len(rows)!=expected: errors.append(f'expected {expected}, found {len(rows)}')
        if errors: raise ValueError('; '.join(errors))
        all_banks[name]=rows
        check(True,name,f'{len(rows)} questions; unique IDs and required fields')
    except (OSError,ValueError,TypeError,AssertionError) as e: check(False,name,str(e))
sql=all_banks.get('questions.json',[])
sections=Counter('SQL Part 1' if str(q.get('module','')).startswith('SQL Part 1') else 'SQL Part 2' if str(q.get('module','')).startswith('SQL Part 2') else 'unknown' for q in sql)
check(sections=={'SQL Part 1':11,'SQL Part 2':6},'SQL course section split',str(dict(sections)))
check(sum(map(len,all_banks.values()))==137,'Total practice questions',str(sum(map(len,all_banks.values()))))
for name in PAGES:
    try:
        text=read(name); page=Page(text); duplicates=[i for i,n in Counter(page.ids).items() if n>1]
        broken=[]
        for ref in page.refs:
            u=urlsplit(ref)
            if u.scheme or u.netloc or not u.path: continue
            path=ROOT/unquote(u.path.lstrip('/'))
            if not path.is_file(): broken.append(ref)
        errors=[*(f'duplicate id: {i}' for i in duplicates),*(f'missing link target: {i}' for i in broken)]
        if name=='index.html':
            for target in ('excel-modules.html','audit.html','mock.html'):
                if not re.search(r'window\.location\.href\s*=\s*[\'\"]'+re.escape(target)+r'[\'\"]',text) and target not in page.refs: errors.append('missing homepage route: '+target)
            if "startPractice('SQL Practice')" not in text: errors.append('missing SQL Practice button')
        elif name=='excel-modules.html':
            for target in ('excel.html','etl.html','payroll.html','regression.html'):
                if target not in page.refs: errors.append('missing module link: '+target)
        elif name in ('excel.html','etl.html','payroll.html','regression.html'):
            if 'excel-modules.html' not in page.refs: errors.append('missing All Excel modules link')
        if name!='index.html' and 'index.html' not in page.refs: errors.append('missing homepage return link')
        check(not errors,name+' navigation and IDs','; '.join(errors))
    except (OSError,ValueError) as e: check(False,name,str(e))
for name in PYTHON:
    try: compile(read(name),name,'exec'); check(True,name+' Python syntax')
    except (OSError,SyntaxError) as e: check(False,name+' Python syntax',str(e))
try:
    with (ROOT/'vendor/sql-wasm.wasm').open('rb') as f: magic=f.read(4)
    check(magic==b'\x00asm','WebAssembly file header')
except OSError as e: check(False,'WebAssembly file header',str(e))
# Flag common data or secret file types at the project root and within subfolders.
# This is a conservative screening, not a licence/privacy certification.
risky=[]
for path in ROOT.rglob('*'):
    if not path.is_file(): continue
    rel=path.relative_to(ROOT)
    if any(p in ('.git','vendor','__pycache__') for p in rel.parts): continue
    if path.suffix.lower() in {'.csv','.xlsx','.xlsm','.xls','.db','.sqlite','.sqlite3','.zip','.pem','.key','.docx'} or path.name.lower().startswith('.env'):
        risky.append(str(rel))
if risky:
    print('REVIEW | Possible private or course files: '+', '.join(risky))
else: print('INFO | No common raw-data/archive/secret file types detected outside vendor/.')
if '--http' in sys.argv:
    for name in (*PAGES,*BANKS,*SCRIPTS,'style.css','vendor/sql-wasm.js','vendor/sql-wasm.wasm'):
        try:
            with urlopen('http://127.0.0.1:8000/'+name,timeout=4) as response:
                served=response.read()
            check(served==(ROOT/name).read_bytes(),'HTTP '+name,'Matches the current local file' if served==(ROOT/name).read_bytes() else 'Server returned a different copy')
        except (OSError,ValueError) as e: check(False,'HTTP '+name,str(e))
print(f'\n{counts["PASS"]} checks passed; {counts["FAIL"]} checks failed.')
print('Manual browser tests and permission review are still required. No files changed.')
sys.exit(1 if counts['FAIL'] else 0)
