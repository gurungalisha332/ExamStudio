"""Recalculate IntegrateCo practice answers from the original pipe-delimited files.
No external packages; original files and question bank remain unchanged.
"""
import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

D = Decimal

def rounded(value):
    return float(value.quantize(D('0.01'), rounding=ROUND_HALF_UP))

def read(folder, suffix):
    files = list(folder.rglob('*IntegrateCo_' + suffix + '.csv'))
    if len(files) != 1:
        raise ValueError(f'Expected one {suffix} CSV, found {len(files)}')
    with files[0].open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='|'))
    if any(None in r or None in r.values() for r in rows):
        raise ValueError(f'Malformed row in {files[0].name}')
    return rows

def calculate(folder):
    a,b,j,l = [read(folder,s) for s in ('2015payroll','2016payroll','jobcodes','locations')]
    codes = {r['Job_Code']:r['Job_Description'] for r in j}
    loc = {r['Employee_Name']:r['Location'] for r in l}
    if len(loc) != len(l) or len(codes) != len(j):
        raise ValueError('Non-unique reference key')
    def code(s):
        m = re.match(r'^\d{2}[HS]?(\d{3})', s)
        if not m: raise ValueError(f'Unrecognised code: {s}')
        return m.group(1)
    def total(r, cols): return sum((D(r[c]) for c in cols),D(0))
    def normalize(rows, year):
        out=[]
        for r in rows:
            old=year==2015
            out.append(dict(code=code(r['Job' if old else 'Project']), emp=r['Emp_No' if old else 'Employee_Number'], name=(r['First_Name']+' '+r['Last_Name']) if old else r['Employee_Name'], hours=total(r,['Reg_Hrs','OT_Hrs'] if old else ['Hours','OT_Hours']), gross=total(r,['Reg_Pay','OT_Pay'] if old else ['Gross_Wages']), reg=D(r['Reg_Hrs' if old else 'Hours']), ot=D(r['OT_Hrs' if old else 'OT_Hours']), cost=total(r,['Reg_Pay','OT_Pay','Futa','Suta','Fica_Medc','Work_Comp'] if old else ['Gross_Wages','FUTA','SUTA','SocSec_Medicare','Work_Comp']), date=r.get('Pay_Date'), otpay=D(r['OT_Pay']) if old else None))
        return out
    x,y=normalize(a,2015),normalize(b,2016)
    def sm(rows,k): return sum((r[k] for r in rows),D(0))
    def agg(rows, keys, fields):
        out=defaultdict(lambda:defaultdict(Decimal))
        for r in rows:
            key=tuple(r[k] for k in keys)
            for f in fields: out[key][f]+=r[f]
        return out
    gx,gy=(agg(rows,['code'],['hours','gross','otpay'] if rows is x else ['hours','gross']) for rows in (x,y))
    common=[k for k in gx.keys() & gy.keys() if all(g[k]['hours']>0 and g[k]['gross']>0 for g in (gx,gy))]
    ranked=sorted((k for k in common if gy[k]['gross']>gx[k]['gross']),key=lambda k:gy[k]['gross']-gx[k]['gross'],reverse=True)
    ex,ey=(agg(rows,['code','emp'],['hours','gross']) for rows in (x,y))
    comparable=[k for k in ex.keys() & ey.keys() if k[1] and all(g[k]['hours']>0 and g[k]['gross']>0 for g in (ex,ey))]
    phantom=[r for r in y if not r['emp'].strip()]
    overtime=agg(x,['emp'],['ot','otpay'])
    top=max((k for k in overtime if overtime[k]['ot']>0),key=lambda k:overtime[k]['otpay'])
    by_period=agg(x,['emp','date'],['reg','ot'])
    exceptions=[k for k,v in by_period.items() if v['reg']<40 and v['ot']>0]
    def location(rows, key):
        return [r for r in rows if r['emp'] and loc.get(r['name'])==key]
    monthly=defaultdict(Decimal)
    for r in x: monthly[datetime.strptime(r['date'],'%m/%d/%Y').month]+=r['gross']
    avg=sm(x,'gross')/6
    k=('005',)
    k1=('001',)
    result={'p1-01':len(a),'p1-02':len(b),'p1-03':len(j),'p2-01':len([r for r in x if r['code'] not in codes]),'p2-02':next(r['code'] for r in x if r['code'] not in codes),'p3-01':rounded(sm(x,'gross')),'p3-02':rounded(sm(y,'gross')),'p3-03':rounded(sm(y,'gross')-sm(x,'gross')),'p3-04':rounded(gx[k]['hours']),'p3-05':rounded(gy[k]['gross']),'p3-06':rounded(gy[k]['gross']/gy[k]['hours']),'p3-07':len(comparable),'p3-08':ranked[0][0],'p3-09':rounded(gy[ranked[0]]['gross']-gx[ranked[0]]['gross']),'p4-01':rounded(overtime[top]['otpay']),'p4-02':max((k for k in gx if k[0] in codes),key=lambda k:gx[k]['otpay'])[0],'p4-03':len(phantom),'p4-04':rounded(sm(phantom,'gross')),'p4-05':len(exceptions),'p4-06':rounded(sm(y,'cost')),'p4-07':rounded(sm(location(x,'1'),'hours')),'p4-08':rounded(sm(location(y,'2'),'gross')/sm(location(y,'2'),'hours')),'p4-09':rounded(monthly[1]-avg),'p4-10':rounded(monthly[6]/sm(x,'gross')*sm(y,'gross')),'p4-11':rounded(ey[('006','19')]['gross']/sm([r for r in y if r['emp']=='19'],'gross')*100),'p4-12':rounded(gy[k1]['gross']*gy[k1]['gross']/gx[k1]['gross'])}
    return result

def main():
    folder=Path(input('Paste the path to the IntegrateCo Assignment folder: ').strip().strip('"')).expanduser()
    if not folder.is_dir(): raise SystemExit('Folder not found. Copy the folder path and try again.')
    bank=json.loads(Path(__file__).with_name('payroll_questions.json').read_text(encoding='utf-8'))
    calculated=calculate(folder)
    expected={q['id']:q['answer'] for q in bank if q['verified']}
    if calculated.keys()!=expected.keys(): raise ValueError('Question IDs do not match verifier')
    for qid, value in calculated.items():
        if value!=expected[qid]: raise ValueError(f'{qid}: expected {expected[qid]}, got {value}')
        print(f'PASS | {qid} | {value}')
    print(f'All {len(calculated)} payroll data checks passed. {len(bank)-len(calculated)} conceptual questions are based on the case text.')
    print('No original files or question banks were changed.')

if __name__=='__main__': main()
