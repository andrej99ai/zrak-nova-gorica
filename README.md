# Dihamo, kar kurimo

Spletna stran kampanje za čistejši zimski zrak v Novi Gorici.

## Kaj je v mapi

| Datoteka | Kaj dela |
|---|---|
| `index.html` | Celotna stran (besedila, oblika, delovanje). |
| `data/sezona.js` | Dnevne meritve PM2,5 za pregled kurilne sezone. Posodablja se samodejno. |
| `api/zrak.js` | Na Vercelu prebere zadnjo meritev ARSO za trenutno stanje na vrhu strani. |
| `scripts/shrani-uro.mjs` | Vsako uro shrani meritev ARSO in izračuna dnevno povprečje. |
| `.github/workflows/zrak.yml` | Na GitHubu vsako uro zažene zgornjo skripto. |
| `objave/` | Vzorec slike za Facebook in Instagram (druga faza). |
| `index-v1-umirjena.html` | Prva, umirjena različica strani (samo za primerjavo). |

## Kako stran deluje na spletu

1. Koda je shranjena na GitHubu.
2. Vercel ob vsaki spremembi na GitHubu sam postavi novo različico strani.
3. GitHub vsako uro prebere meritev ARSO in jo shrani v `data/sezona.js`. Ker je to sprememba, Vercel stran posodobi.

Nič od tega ne potrebuje vklopljenega računalnika.

## Lokalni predogled

Dvoklik na `index.html`. Vse deluje razen živega stanja zraka, ki potrebuje Vercel.
