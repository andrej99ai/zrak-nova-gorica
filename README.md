# Dihamo, kar kurimo

Spletna stran kampanje za čistejši zimski zrak v Novi Gorici: https://zraknovagorica.si (rezervni naslov: https://zrak-nova-gorica.vercel.app)

## Kako merimo

- Vir: urne meritve PM2,5 na postaji ARSO NG Grčna (za pretekle mesece prek evropske baze EEA, točka SI0034A).
- Vrstica na vrhu: ČIST ali SLAB glede na najslabšo uro današnjega dne.
- Pregled sezone: dan je privzeto slab, če je vsaj ena urna meritev nad 15 µg/m³ (priporočilo SZO). Z gumbom se lahko preklopi na povprečje dneva, ki je uradno merilo SZO.
- Prikazane so sezone od 2025/26 naprej.

## Kaj je v mapi

| Datoteka | Kaj dela |
|---|---|
| `index.html` | Celotna stran (besedila, oblika, delovanje). |
| `data/sezona.js` | Meritve za pregled kurilne sezone (najslabša ura in povprečje vsakega dne). Posodablja se samodejno. |
| `api/zrak.js` | Na Vercelu prebere zadnjo meritev ARSO za vrstico na vrhu strani. |
| `scripts/shrani-uro.mjs` + `.github/workflows/zrak.yml` | Vsako uro shranita zadnjo meritev ARSO. |
| `scripts/dopolni.py` + `.github/workflows/dopolni.yml` | Vsak dan dopolnita manjkajoče dni (ARSO zadnjih 30 dni in EEA). Ročni zagon vse podatke zgradi na novo. |
| `data/arso-dnevi.json` | Dnevna povprečja ARSO za starejše dni. |
| `ikone/og.html` + `.github/workflows/ikone.yml` | Iz predloge izdelata sliko za deljenje (`og.jpg`) in ikone. |
| `favicon.*`, `icon-*.png`, `apple-touch-icon.png`, `site.webmanifest` | Ikone strani. |

## Kako stran deluje na spletu

1. Koda je shranjena na GitHubu.
2. Vercel ob vsaki spremembi na GitHubu sam postavi novo različico strani.
3. GitHub samodejno shranjuje meritve v `data/sezona.js`. Ker je to sprememba, Vercel stran posodobi.

Nič od tega ne potrebuje vklopljenega računalnika.

## Obisk strani
Število obiskov: Vercel → projekt zrak-nova-gorica → Analytics (brez piškotkov).
