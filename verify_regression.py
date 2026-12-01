"""Read the original XLSM without executing macros; verify the practice bank.
Standard library only. Ordinary least squares with an intercept; classical
(non-robust) standard errors. All models use recorded sales dates only.
"""
import collections
import datetime as dt
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
import re

NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def read_tables(path):
    with zipfile.ZipFile(path) as z:
        strings = []
        if 'xl/sharedStrings.xml' in z.namelist():
            strings = [''.join(t.text or '' for t in s.findall('.//s:t', NS))
                       for s in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        book = ET.fromstring(z.read('xl/workbook.xml'))
        rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        links = {x.attrib['Id']: x.attrib['Target'] for x in rels}
        relationship = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
        result = {}
        for sheet in book.findall('s:sheets/s:sheet', NS):
            name = sheet.attrib['name']
            if name not in ('salesData', 'weatherData', 'gameData'):
                continue
            target = links[sheet.attrib[relationship]]
            target = target.lstrip('/') if target.startswith('/') else 'xl/' + target
            records = []
            for row in ET.fromstring(z.read(target)).findall('.//s:sheetData/s:row', NS):
                values = {}
                for c in row.findall('s:c', NS):
                    col = re.sub(r'\d+', '', c.attrib['r'])
                    v = c.find('s:v', NS)
                    if c.attrib.get('t') == 'inlineStr':
                        values[col] = ''.join(t.text or '' for t in c.findall('.//s:t', NS))
                    elif v is not None and v.text is not None:
                        values[col] = strings[int(v.text)] if c.attrib.get('t') == 's' else float(v.text)
                if values:
                    records.append(values)
            head, *body = records
            result[name] = [{label: row.get(col) for col, label in head.items()} for row in body]
        return result

def inverse(a):
    n = len(a)
    m = [list(row) + [float(i == j) for j in range(n)] for i, row in enumerate(a)]
    for i in range(n):
        k = max(range(i, n), key=lambda k: abs(m[k][i]))
        m[i], m[k] = m[k], m[i]
        pivot = m[i][i]
        if abs(pivot) < 1e-12:
            raise ValueError('Singular regression matrix')
        m[i] = [v / pivot for v in m[i]]
        for k in range(n):
            if k != i:
                factor = m[k][i]
                m[k] = [a - factor*b for a, b in zip(m[k], m[i])]
    return [row[n:] for row in m]

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def t_pvalue(t, df):
    # Integrate the Student t tail via x=sqrt(df)*tan(theta).
    # Simpson integration on a bounded interval avoids an external library.
    a = math.atan(abs(t)/math.sqrt(df)); b = math.pi/2
    n = 4096; h = (b-a)/n
    f = lambda theta: math.cos(theta)**(df-1)
    area = h/3*(f(a)+f(b)+sum((4 if k%2 else 2)*f(a+k*h) for k in range(1,n)))
    factor = math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(math.pi)
    return min(1.0, 2*factor*area)

def t_critical(df):
    lo, hi = 0., 10.
    for _ in range(35):
        mid = (lo+hi)/2
        if t_pvalue(mid,df) > 0.05: lo = mid
        else: hi = mid
    return (lo+hi)/2

def fit(x,y):
    X = [[1., *map(float,row)] for row in x]
    n, p = len(X), len(X[0]); df = n-p
    cols = list(zip(*X))
    inv = inverse([[dot(a,b) for b in cols] for a in cols])
    xy = [dot(c,y) for c in cols]
    beta = [dot(row,xy) for row in inv]
    rss = sum((v-dot(row,beta))**2 for row,v in zip(X,y))
    s2 = rss/df
    mean = sum(y)/n
    r2 = 1-rss/sum((v-mean)**2 for v in y)
    t = [b/math.sqrt(s2*inv[i][i]) for i,b in enumerate(beta)]
    return beta, r2, [t_pvalue(v,df) for v in t], s2, inv, df

def check(path):
    tables = read_tables(path)
    sales, weather, games = [tables[n] for n in ('salesData','weatherData','gameData')]
    d = collections.defaultdict(collections.Counter)
    for row in sales:
        for k in ('netTotal','netTotal_364','netTotal_7'):
            d[row['date']][k] += row[k]
    w = {r['date']:r for r in weather}; g = {r['date']:r['gameDay'] for r in games}
    dates = sorted(d)
    assert len(w)==len(weather) and len(g)==len(games), 'Non-unique date keys'
    y = [d[t]['netTotal'] for t in dates]
    gd = [g.get(t,0) for t in dates]
    lagdates = [t for t in dates if t-7 in d]
    xlag = [[d[t-7]['netTotal']] for t in lagdates]
    ylag = [d[t]['netTotal'] for t in lagdates]
    f = fit(xlag,ylag)
    target = [1.,d[dates[-1]]['netTotal']]
    forecast = dot(target,f[0])
    se = math.sqrt(f[3]*(1+dot(target,[dot(row,target) for row in f[4]])))
    half = t_critical(f[5])*se
    cutoff = (dt.date(2018,12,1)-dt.date(1899,12,30)).days
    ntrain = sum(t<cutoff for t in lagdates)
    hold = fit(xlag[:ntrain],ylag[:ntrain])
    # First forecast origin must not precede the end of training (Nov 30).
    start = sum(t < cutoff+6 for t in lagdates)
    mae = sum(abs(v-dot([1.,*x],hold[0])) for x,v in zip(xlag[start:],ylag[start:]))/(len(ylag)-start)
    base = sum(abs(v-x[0]) for x,v in zip(xlag[start:],ylag[start:]))/(len(ylag)-start)
    temp = fit([[w[t]['tmax']] for t in dates],y)
    game = fit([[v] for v in gd],y)
    interaction = fit([[d[t]['netTotal_364'],g.get(t,0),d[t]['netTotal_364']*g.get(t,0)] for t in dates],y)
    date = lambda t: (dt.date(1899,12,30)+dt.timedelta(days=t)).isoformat()
    return {
        'etl-01':len(sales), 'etl-02':len({r['LineItem'] for r in sales}),
        'etl-03':len(dates), 'etl-04':len(weather), 'etl-05':len(games),
        'etl-06':sum(y), 'etl-07':sum(t not in w for t in dates),
        'etl-08':sum(gd), 'etl-09':sum(d[t]['netTotal_7']!=d[t-7]['netTotal'] for t in lagdates),
        'fc-01':date(dates[-1]+7), 'fc-02':target[1], 'fc-03':len(lagdates),
        'fc-04':round(f[0][0],2), 'fc-05':round(f[0][1],4), 'fc-06':round(f[1],4),
        'fc-07':round(forecast,2), 'fc-08':round(forecast-half,2), 'fc-09':round(forecast+half,2),
        'fc-10':round(mae,2), 'fc-11':round(base,2),
        'temp-01':round(temp[0][1],2), 'temp-02':round(temp[1],4), 'temp-03':round(temp[2][1],4),
        'game-01':round(game[0][0],2), 'game-02':round(game[0][1],2), 'game-03':round(game[2][1],6),
        'int-01':round(interaction[0][1],4), 'int-02':round(interaction[0][3],4),
        'int-03':round(interaction[2][3],4), 'int-04':round(interaction[1],4),
        'int-05':round(interaction[0][1]+interaction[0][3],4),
    }

def main():
    path = Path(input('Paste the path to the Restaurant data.xlsm file: ').strip().strip('"'))
    if not path.is_file(): raise SystemExit('File not found. Copy the path of data.xlsm.')
    bank = json.loads(Path(__file__).with_name('regression_questions.json').read_text(encoding='utf-8'))
    expected = {q['id']:q['answer'] for q in bank if q['verified']}
    results = check(path)
    if results.keys()!=expected.keys(): raise ValueError('Question IDs do not match.')
    for k,v in results.items():
        if v != expected[k]: raise ValueError(f'{k}: expected {expected[k]}, got {v}')
        print(f'PASS | {k} | {v}')
    print(f'All {len(results)} regression data checks passed. {len(bank)-len(results)} conceptual questions are included.')
    print('No original files or question banks were changed.')

if __name__ == '__main__': main()
