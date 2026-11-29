# Diagnostika: katera EEA merilna točka PM2,5 ustreza kateri ARSO postaji (urne meritve, zadnjih 30 dni).
import io, json, re, urllib.request
import pandas as pd
UA = {'User-Agent': 'Mozilla/5.0 (zrak-nova-gorica)'}
def get(u, body=None):
    h = dict(UA)
    if body: h['Content-Type'] = 'application/json'
    return urllib.request.urlopen(urllib.request.Request(u, data=body, headers=h), timeout=120).read()

# ARSO tabele
arso = {}
for i in range(0, 40):
    u = f'https://www.arso.gov.si/zrak/kakovost%20zraka/podatki/amp/e{i:02d}_t_30.html'
    try: html = get(u).decode('utf8', 'replace')
    except Exception: continue
    m = re.search(r'<h1>(.*?)</h1>', html); name = m.group(1) if m else u
    if 'class="podatki"' not in html: continue
    html = html[html.index('class="podatki"'):]
    cols = [re.sub(r'<[^>]+>|\s+', ' ', c).strip() for c in re.findall(r'<th[^>]*>(.*?)</th>', html[:html.index('</thead>')], re.S)]
    ip = next((k for k, c in enumerate(cols) if 'PM2,5' in c), None)
    if ip is None: continue
    s = {}
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
        cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
        if len(cells) <= ip: continue
        try: s[pd.Timestamp(cells[0])] = float(cells[ip])
        except Exception: pass
    arso[f'e{i:02d} {name}'] = pd.Series(s).sort_index()
    print('ARSO', i, name, len(s))

body = json.dumps({'countries': ['SI'], 'cities': [], 'pollutants': ['PM2.5'], 'dataset': 1, 'source': 'Api',
                   'dateTimeStart': '2026-10-25T00:00:00Z', 'dateTimeEnd': '2026-11-30T00:00:00Z', 'aggregationType': 'hour'}).encode()
urls = [l.strip() for l in get('https://eeadmz1-downloads-api-appservice.azurewebsites.net/ParquetFile/urls', body).decode().splitlines()[1:] if l.strip().startswith('http')]
print('EEA točk:', len(urls))
for u in urls:
    try: df = pd.read_parquet(io.BytesIO(get(u)))
    except Exception as e: print('napaka', u, e); continue
    sp = u.rsplit('/', 1)[-1]
    print('\nEEA', sp, 'Start primer:', df['Start'].iloc[-1], 'End:', df['End'].iloc[-1], 'AggType', df['AggType'].unique()[:3])
    df = df[(df['Validity'] > 0) & df['Value'].notna()]
    end = pd.to_datetime(df['End'])
    if getattr(end.dt, 'tz', None) is not None: end = end.dt.tz_convert('Etc/GMT-1').dt.tz_localize(None)
    e = pd.Series(df['Value'].astype(float).values, index=end).sort_index()
    e = e[~e.index.duplicated()]
    e = e[e.index >= pd.Timestamp('2026-10-30')]
    if len(e) < 100: print('  premalo podatkov', len(e)); continue
    res = []
    for name, a in arso.items():
        for off in (-1, 0, 1):
            ee = e.copy(); ee.index = ee.index + pd.Timedelta(hours=off)
            j = pd.concat([ee, a], axis=1, join='inner').dropna()
            if len(j) < 100: continue
            res.append((round(j.iloc[:, 0].corr(j.iloc[:, 1]), 3), name, off, len(j), round((j.iloc[:, 0] - j.iloc[:, 1]).abs().mean(), 1), round(j.iloc[:, 0].mean(), 1), round(j.iloc[:, 1].mean(), 1)))
    res.sort(reverse=True)
    for r in res[:3]: print('  korel', r[0], '|', r[1], '| zamik', r[2], 'h | ur', r[3], '| odst', r[4], '| povp EEA', r[5], 'ARSO', r[6])
