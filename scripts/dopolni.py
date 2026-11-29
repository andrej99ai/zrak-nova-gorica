# Dopolni data/sezona.js ("maks" = najvišja urna meritev PM2,5 v dnevu, NG Grčna).
# Viri: 1) ARSO tabela zadnjih 30 dni (urni podatki), 2) EEA sprotni (E2a) in potrjeni (E1a) urni podatki.
# Dan = ura, ki se konča v tem dnevu (meritev ob 00:00 šteje k prejšnjemu dnevu), kot na strani.
import io, json, re, sys, urllib.request
from datetime import date, datetime, timedelta, timezone

FILE = 'data/sezona.js'
PRE = 'window.SEZONA = '
ARSO = 'https://www.arso.gov.si/zrak/kakovost%20zraka/podatki/amp/e04_t_30.html'
# najprej sprotni (E2a), nato potrjeni (E1a), da potrjena povprečja prepišejo sprotna
EEA = ['https://eeadmz1batchservice02.blob.core.windows.net/airquality-p/SI/SPO-SI0034A_06001_101.parquet',
       'https://eeadmz1batchservice02.blob.core.windows.net/airquality-p-e1a/SI/SPO-SI0034A_06001_101.parquet']
# SI0034A = NG Grčna (preverjeno: urne vrednosti EEA in ARSO se ujemajo, korelacija 0,999)
MESECI = (10, 11, 12, 1, 2, 3)

src = open(FILE, encoding='utf8').read()
data = json.loads(src[src.index(PRE) + len(PRE):].strip().rstrip(';'))
data.setdefault('maks', {})
data.setdefault('dnevi', {})
import os
if os.environ.get('PONASTAVI'):  # ročni zagon: vse zgradi na novo iz virov
    data['maks'] = {}; data['dnevi'] = {}
    print('PONASTAVLJENO: maks in dnevi se zgradita na novo')
danes = (datetime.now(timezone.utc) + timedelta(hours=1)).date().isoformat()

def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (zrak-nova-gorica)'}), timeout=120).read()

def dan_iz(d, ura):  # d 'YYYY-MM-DD', ura 'HH:MM' konec urnega intervala
    if ura.startswith('00:'):
        return (date.fromisoformat(d) - timedelta(days=1)).isoformat()
    return d

def povprecja(avg, cnt, vir):  # dnevno povprečje (merilo SZO), dan šteje z vsaj 18 urnimi meritvami
    n = 0
    for d, v in avg.items():
        if cnt[d] < 18 or d >= danes or int(d[5:7]) not in MESECI: continue
        data['dnevi'][d] = int(round(v)); n += 1
    print(vir, ': dnevnih povprečij', n)

def zapisi(mx, cnt, vir):
    n = 0
    for d, v in sorted(mx.items()):
        if cnt[d] < 12 or d >= danes or int(d[5:7]) not in MESECI: continue
        nova = int(round(v))  # kasnejši vir (potrjeni EEA) ima prednost
        if data['maks'].get(d) != nova: n += 1
        data['maks'][d] = nova
    print(vir, ': dni', len(mx), 'od', min(mx) if mx else '-', 'do', max(mx) if mx else '-', '| novih/spremenjenih', n)

# 1) ARSO 30 dni
try:
    html = get(ARSO).decode('utf8', 'replace')
    html = html[html.index('class="podatki"'):]
    cols = [re.sub(r'<[^>]+>|\s+', ' ', c).strip() for c in re.findall(r'<th[^>]*>(.*?)</th>', html[:html.index('</thead>')], re.S)]
    ip = next(i for i, c in enumerate(cols) if 'PM2,5' in c)
    print('ARSO stolpci', cols, '-> PM2,5 je stolpec', ip)
    mx, cnt, vs = {}, {}, {}
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
        cells = [re.sub(r'<[^>]+>|&nbsp;', ' ', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
        if len(cells) <= ip: continue
        m = re.match(r'(\d{4}-\d\d-\d\d)\s+(\d\d:\d\d)', cells[0])
        if not m: continue
        try: v = float(cells[ip].replace(',', '.'))
        except ValueError: continue
        d = dan_iz(m.group(1), m.group(2))
        mx[d] = max(mx.get(d, 0), v); cnt[d] = cnt.get(d, 0) + 1; vs[d] = vs.get(d, 0) + v
    zapisi(mx, cnt, 'ARSO 30 dni')
    povprecja({d: vs[d] / cnt[d] for d in cnt}, cnt, 'ARSO 30 dni')
except Exception as e:
    print('ARSO napaka:', e)

# 2) EEA
try:
    import pandas as pd
    for u in EEA:
        try:
            df = pd.read_parquet(io.BytesIO(get(u)))
        except Exception as e:
            print('EEA napaka', u, e); continue
        print('EEA', u.split('/')[-2], 'vrstic', len(df), 'Start', df['Start'].min(), '..', df['Start'].max(),
              'Validity', df['Validity'].value_counts().to_dict())
        df = df[(df['Validity'] > 0) & df['Value'].notna()].copy()
        df['Value'] = df['Value'].astype(float)
        df = df[df['Value'] >= 0]
        end = pd.to_datetime(df['End'])
        df['dan'] = (end - pd.Timedelta(minutes=1)).dt.strftime('%Y-%m-%d')
        povprecja(df.groupby('dan')['Value'].mean().to_dict(), df.groupby('dan')['Value'].count().to_dict(), 'EEA ' + u.split('/')[-2])
        zapisi(df.groupby('dan')['Value'].max().to_dict(), df.groupby('dan')['Value'].count().to_dict(), 'EEA ' + u.split('/')[-2])
except ImportError:
    print('pandas ni nameščen, EEA preskočen')

# uradna dnevna povprečja ARSO (iz PDF), kjer urnih podatkov ni
try:
    for d, v in json.load(open('data/arso-dnevi.json', encoding='utf8')).items():
        data['dnevi'].setdefault(d, v)
except FileNotFoundError:
    pass
data['maks'] = dict(sorted(data['maks'].items()))
data['dnevi'] = dict(sorted(data['dnevi'].items()))
data['vir_maks'] = 'ARSO NG Grčna: urne meritve (zadnjih 30 dni z ARSO, starejše prek evropske baze EEA, točka SI0034A)'
print('2026 dni:', sorted(k for k in data['maks'] if k >= '2026'))
open(FILE, 'w', encoding='utf8').write('// Samodejno posodablja skripta scripts/shrani-uro.mjs. Ročno ne urejaj.\n' + PRE + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
