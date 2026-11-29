import re, urllib.request, os, hashlib
URL='https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,900;1,900&family=Source+Serif+4:ital,wght@0,400;0,600;1,400&family=Inter+Tight:wght@500;700;800&display=swap'
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'}
css=urllib.request.urlopen(urllib.request.Request(URL,headers=UA)).read().decode()
os.makedirs('fonts',exist_ok=True)
for f in os.listdir('fonts'): os.remove('fonts/'+f)
out=['/* Pisave gostujejo na tej strani (brez povezave na Google). Licenca: SIL Open Font License. */']
for sub,block in re.findall(r'/\* ([\w-]+) \*/\s*(@font-face\s*\{[^}]*\})',css):
    if sub not in ('latin','latin-ext'): continue
    fam=re.search(r"font-family: '([^']+)'",block).group(1).replace(' ','')
    w=re.search(r'font-weight: (\d+)',block).group(1); st=re.search(r'font-style: (\w+)',block).group(1)
    u=re.search(r'url\((https://[^)]+\.woff2)\)',block).group(1)
    name=f'{fam}-{st}-{sub}-'+hashlib.md5(u.encode()).hexdigest()[:6]+'.woff2'
    open('fonts/'+name,'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers=UA)).read())
    out.append(block.replace(u,name))
open('fonts/pisave.css','w').write('\n'.join(out)+'\n')
print(len(out)-1,'pisav')
