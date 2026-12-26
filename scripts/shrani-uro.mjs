// Zažene se vsako uro (GitHub Actions). Shrani zadnjo urno meritev PM2,5
// in izračuna dnevna povprečja v data/sezona.js, ki ga bere stran.
import { readFileSync, writeFileSync } from 'node:fs';
import { preberiPostajo } from '../api/zrak.js';

const FILE = new URL('../data/sezona.js', import.meta.url);
const PREDPONA = 'window.SEZONA = ';

const src = readFileSync(FILE, 'utf8');
const data = JSON.parse(src.slice(src.indexOf(PREDPONA) + PREDPONA.length).replace(/;\s*$/, ''));
data.ure ||= {};
data.dnevi ||= {};

// ARSO se občasno ne odzove, zato poskusimo do petkrat z vedno daljšim premorom
const URL_ARSO = 'https://www.arso.gov.si/xml/zrak/ones_zrak_urni_podatki_zadnji.xml';
const POSKUSOV = 5;
async function preberiArso() {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(URL_ARSO, { signal: AbortSignal.timeout(30000) });
      if (!r.ok) throw new Error('ARSO ' + r.status);
      return await r.text();
    } catch (e) {
      console.log(`Poskus ${i}/${POSKUSOV} ni uspel:`, e.cause?.message || e.message);
      if (i === POSKUSOV) throw e;
      await new Promise((ok) => setTimeout(ok, i * 15000));
    }
  }
}
const xml = await preberiArso();
const p = preberiPostajo(xml);
if (!p || p.pm25 == null || !p.do) { console.log('Ni nove meritve PM2,5.'); process.exit(0); }

// ključ ure = konec intervala, npr. "2026-11-28 10:00"; ura 24:00 sodi v prejšnji dan
data.ure[p.do] = p.pm25;
const dan = (k) => {
  const [d, h] = k.split(' ');
  if (h === '00:00') { const t = new Date(d + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() - 1); return t.toISOString().slice(0, 10); }
  return d;
};

// dnevna povprečja: dan šteje, ko ima vsaj 18 urnih meritev (75 %)
const poDnevih = {};
for (const [k, v] of Object.entries(data.ure)) (poDnevih[dan(k)] ||= []).push(v);
for (const [d, vals] of Object.entries(poDnevih)) {
  if (vals.length >= 18) data.dnevi[d] = Math.round(vals.reduce((a, b) => a + b, 0) / vals.length);
}

// najvišja urna meritev dneva (dan je slab, če vsaj ena ura preseže mejo)
data.maks ||= {};
const dd = dan(p.do);
data.maks[dd] = Math.max(data.maks[dd] ?? 0, Math.round(p.pm25));

// urne podatke hranimo samo za zadnje 3 dni
const meja = new Date(Date.now() - 3 * 864e5).toISOString().slice(0, 10);
for (const k of Object.keys(data.ure)) if (dan(k) < meja) delete data.ure[k];

data.posodobljeno = p.do;
writeFileSync(FILE, '// Samodejno posodablja skripta scripts/shrani-uro.mjs. Ročno ne urejaj.\n' + PREDPONA + JSON.stringify(data, null, 0) + ';\n');
console.log('Shranjeno', p.do, p.pm25);
