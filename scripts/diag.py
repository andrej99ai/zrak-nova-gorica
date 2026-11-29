# Diagnostika 2: katere merilne točke PM2,5 imajo zgodovino (EEA potrjeni E1a in sprotni E2a)
import io, json, urllib.request
import pandas as pd
UA = {'User-Agent': 'Mozilla/5.0 (zrak-nova-gorica)'}
def get(u, body=None):
    h = dict(UA)
    if body: h['Content-Type'] = 'application/json'
    return urllib.request.urlopen(urllib.request.Request(u, data=body, headers=h), timeout=180).read()
seen = set()
for ds, a, b in [(ds, a, b) for ds in (2, 1) for a, b in [('2021-10-01', '2022-03-31'), ('2022-10-01', '2023-03-31'), ('2023-10-01', '2024-03-31'), ('2024-10-01', '2025-03-31'), ('2025-10-01', '2026-03-31'), ('2026-10-01', '2026-11-28')]]:
    print('---', ds, a, b)
    body = json.dumps({'countries': ['SI'], 'cities': [], 'pollutants': ['PM2.5'], 'dataset': ds, 'source': 'Api',
                       'dateTimeStart': a + 'T00:00:00Z', 'dateTimeEnd': b + 'T00:00:00Z', 'aggregationType': 'hour'}).encode()
    urls = [l.strip() for l in get('https://eeadmz1-downloads-api-appservice.azurewebsites.net/ParquetFile/urls', body).decode().splitlines()[1:] if l.strip().startswith('http')]
    print('dataset', ds, 'datotek', len(urls))
    for u in urls:
        name = u.rsplit('/', 2)[-2] + '/' + u.rsplit('/', 1)[-1]
        if '0034' not in u or u in seen:
            print('  ', name); continue
        seen.add(u)
        try:
            df = pd.read_parquet(io.BytesIO(get(u)))
            v = df[df['Validity'] > 0]
            print('  ', name, 'vrstic', len(df), 'veljavnih', len(v), 'od', df['Start'].min(), 'do', df['Start'].max(), 'AggType', list(df['AggType'].unique()))
        except Exception as e:
            print('  ', name, 'napaka', e)
