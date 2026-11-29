# Enkratni uvoz: urne meritve PM2,5 iz evropske baze EEA (vir podatkov je ARSO).
# Poišče postajo Nova Gorica tako, da primerja dnevna povprečja z data/sezona.js,
# nato v data/sezona.js zapiše najvišjo urno meritev vsakega dne ("maks").
import io, json, sys, urllib.request
import pandas as pd

API = 'https://eeadmz1-downloads-api-appservice.azurewebsites.net/ParquetFile/urls'
FILE = 'data/sezona.js'
PRE = 'window.SEZONA = '

src = open(FILE, encoding='utf8').read()
data = json.loads(src[src.index(PRE) + len(PRE):].strip().rstrip(';'))
dnevi = {k: v for k, v in data['dnevi'].items() if v is not None}

def urls(dataset, start, end):
    body = json.dumps({'countries': ['SI'], 'cities': [], 'pollutants': ['PM2.5'], 'dataset': dataset,
                       'source': 'Api', 'dateTimeStart': start, 'dateTimeEnd': end, 'aggregationType': 'hour'}).encode()
    req = urllib.request.Request(API, data=body, headers={'Content-Type': 'application/json'})
    txt = urllib.request.urlopen(req, timeout=120).read().decode()
    return [l.strip() for l in txt.splitlines()[1:] if l.strip().startswith('http')]

frames = []
for ds in (2, 1):  # 2 = potrjeni podatki (E1a), 1 = sprotni (E2a)
    for u in urls(ds, '2023-10-01T00:00:00Z', '2027-04-30T23:00:00Z'):
        try:
            df = pd.read_parquet(io.BytesIO(urllib.request.urlopen(u, timeout=120).read()))
        except Exception as e:
            print('napaka', u, e); continue
        df['ds'] = ds
        frames.append(df)
        print('prenos', ds, u.rsplit('/', 1)[-1], len(df))
if not frames: sys.exit('Ni podatkov iz EEA.')
df = pd.concat(frames, ignore_index=True)
print('stolpci:', list(df.columns))
df = df[(df['Validity'] > 0) & df['Value'].notna() & (df['Value'] >= 0)]
df['Start'] = pd.to_datetime(df['Start'])
df['dan'] = df['Start'].dt.strftime('%Y-%m-%d')
# potrjeni podatki imajo prednost pred sprotnimi
df = df.sort_values('ds', ascending=False).drop_duplicates(['Samplingpoint', 'Start'])

# katera merilna točka je NG Grčna: najmanjše odstopanje dnevnih povprečij
df['dan_end'] = (pd.to_datetime(df['End']) - pd.Timedelta(minutes=1)).dt.strftime('%Y-%m-%d')
res = []
for sp, g in df.groupby('Samplingpoint'):
    for col in ('dan', 'dan_end'):
        dm = g.groupby(col)['Value'].mean()
        common = [d for d in dnevi if d in dm.index]
        if len(common) < 30: continue
        a = pd.Series([dm[d] for d in common]); b = pd.Series([dnevi[d] for d in common])
        err = (a - b).abs().mean(); kor = a.corr(b); med = (a - b).abs().median()
        print(f'{sp} {col}: {len(common)} dni, odstopanje {err:.2f}, mediana {med:.2f}, korelacija {kor:.3f}')
        res.append((err, sp, col, kor))
res.sort()
best = (res[0][1], res[0][0], res[0][2]) if res else None
if not res or res[0][3] < 0.8 or (len(res) > 1 and res[0][0] > 0.7 * min(r[0] for r in res if r[1] != res[0][1])):
    sys.exit(f'Postaje ne najdem zanesljivo: {res[:3]}')
df['dan'] = df[best[2]]
g0 = df[df['Samplingpoint'] == best[0]]
for d in ('2024-12-18', '2024-01-14', '2024-11-15'):
    print('preverba', d, 'ARSO', data['dnevi'].get(d), 'EEA povpr.', round(g0[g0['dan'] == d]['Value'].mean(), 1), 'EEA maks', g0[g0['dan'] == d]['Value'].max())
print('IZBRANA:', best)

g = df[df['Samplingpoint'] == best[0]]
cnt = g.groupby('dan')['Value'].count()
mx = g.groupby('dan')['Value'].max()
maks = {d: int(round(v)) for d, v in mx.items() if cnt[d] >= 12 and int(d[5:7]) in (10, 11, 12, 1, 2, 3)}
data.setdefault('maks', {})
for d, v in maks.items():
    data['maks'][d] = max(v, data['maks'].get(d, 0))
data['maks'] = dict(sorted(data['maks'].items()))
data['vir_maks'] = 'EEA (podatki ARSO), merilna točka ' + best[0]
print('dni z maksimumom:', len(maks))
open(FILE, 'w', encoding='utf8').write('// Samodejno posodablja skripta scripts/shrani-uro.mjs. Ročno ne urejaj.\n' + PRE + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
