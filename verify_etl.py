import zipfile,xml.etree.ElementTree as E, pathlib, re, collections, csv, json
from decimal import Decimal
N={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def read_sheet(file,idx):
 with zipfile.ZipFile(file) as w:
  ss=[]
  if 'xl/sharedStrings.xml' in w.namelist(): ss=[''.join(t.text or '' for t in s.findall('.//s:t',N)) for s in E.fromstring(w.read('xl/sharedStrings.xml'))]
  out=[]
  for r in E.fromstring(w.read(f'xl/worksheets/sheet{idx}.xml')).findall('.//s:row',N):
   row={}
   for c in r:
    v=c.find('s:v',N); t=c.find('s:is',N)
    if v is not None and v.text is not None: row[re.sub(r'\d','',c.attrib['r'])]=ss[int(v.text)] if c.attrib.get('t')=='s' else v.text
    elif t is not None: row[re.sub(r'\d','',c.attrib['r'])]=''.join(x.text or '' for x in t.findall('.//s:t',N))
   if any(row.values()):out.append(row)
  return out

def check(root):
 def file(pattern):
  matches=list(root.rglob(pattern))
  if len(matches)!=1: raise ValueError(f'Expected exactly one {pattern}, found {len(matches)}')
  return matches[0]
 with file('*ETL_Case1.csv').open(newline='',encoding='utf-8-sig') as f:
  header,*raw=list(csv.reader(f))
 repaired=[]
 for r in raw:
  if len(r)==9 and r[0]=='AAPL' and r[1]=='Apple' and r[2].strip()=='Inc.':
   r=[r[0],r[1]+','+r[2],*r[3:]]
  if len(r)!=len(header): raise ValueError('Unexpected CSV structure')
  repaired.append(r)
 def cash(s):
  s=s.strip(); scale={'M':1000000,'K':1000}
  if s[-1] in scale:return int(Decimal(s[:-1].strip())*scale[s[-1]])
  return int(s.replace(',',''))
 out={'c1-01':len(raw),'c1-02':sum(len(r)!=len(header) for r in raw),'c1-03':len(repaired)-len(set(map(tuple,repaired))), 'c1-04':sum(not r[0].strip() for r in repaired),'c1-05':cash(next(r[3] for r in repaired if r[0]=='AAPL' and r[2]=='2016')), 'c1-06':int(next(r[7] for r in repaired if r[0]=='AAL' and r[2]=='2016').replace('(','-').replace(')','')),'c1-07':next(r[0].replace(' ','') for r in repaired if r[1]=='Amazon.com Inc.' and r[2]=='2017')}
 for i in [2,3]:
  rows=read_sheet(file(f'*ETL_Case{i}_Excel.xlsx'),1)[1:]
  codes=[re.fullmatch(r'([A-Za-z]+)(\d+)-(\d+)([A-Za-z]+)',r['A']).groups() for r in rows]
  loc,emp,plant,pay=codes[0]
  out.update({f'c{i}-01':len(rows),f'c{i}-02':loc,f'c{i}-03':int(emp),f'c{i}-04':int(plant),f'c{i}-05':loc+'-'+plant,f'c{i}-06':sum(c[3] in ('M','Mo') for c in codes)})
 f=file('*ETL_Case4_Excel.xlsx');j,b,a,pr,s=[read_sheet(f,i)[1:] for i in range(1,6)]
 keys={(r['B'],r['C']) for r in pr}
 out.update({'c4-01':len(j),'c4-02':len({r['A'] for r in j}),'c4-03':len({r['B'] for r in pr}),'c4-04':len(keys),'c4-05':sum((r['D'],r['C']) not in keys for r in j),'c4-06':sum(sum(r['D']==p['B'] for p in pr) for r in j),'c4-07':next(r['B'] for r in b if r['A']==j[0]['C']),'c4-08':next(r['A'] for r in a if r['B']==j[0]['B']),'c4-09':next(r['B'] for r in s if r['A']==j[0]['E'])})
 return out

def main():
 root=pathlib.Path(input('Paste the path to the ETL Assignment folder (or Assignment 2 folder): ').strip().strip('"'))
 if not root.is_dir(): raise SystemExit('Folder not found. Copy the path of the folder, not a file.')
 bank=json.loads(pathlib.Path(__file__).with_name('etl_questions.json').read_text(encoding='utf-8'))
 results=check(root)
 expected={q['id']:q['answer'] for q in bank if q['verified']}
 if results.keys()!=expected.keys(): raise ValueError('Verification question IDs do not match')
 for k,v in results.items():
  if v!=expected[k]: raise ValueError(f'{k}: expected {expected[k]!r}, got {v!r}')
  print(f'PASS | {k} | {v}')
 print(f'All {len(results)} ETL data checks passed. {len(bank)-len(results)} conceptual questions are based on the case text.')
 print('No original files or question banks were changed.')
if __name__=='__main__':main()
