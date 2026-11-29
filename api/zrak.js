// Vercel strežniška funkcija: /api/zrak
// Prebere zadnje urne meritve ARSO in vrne podatke za postajo NG Grčna (E421).
const ARSO_URL = 'https://www.arso.gov.si/xml/zrak/ones_zrak_urni_podatki_zadnji.xml';
const POSTAJA = 'E421';

function num(v) {
  if (v == null) return null;
  v = v.trim();
  if (v === '') return null;
  if (v.startsWith('<')) return 0; // pod mejo zaznavnosti, npr. "<1"
  const n = Number(v.replace(',', '.'));
  return Number.isFinite(n) ? n : null;
}

export function preberiPostajo(xml, sifra = POSTAJA) {
  const re = new RegExp('<postaja[^>]*sifra="' + sifra + '"[^>]*>([\\s\\S]*?)</postaja>');
  const m = xml.match(re);
  if (!m) return null;
  const blok = m[1];
  const tag = (t) => {
    const r = blok.match(new RegExp('<' + t.replace('.', '\\.') + '>([^<]*(?:<\\d+)?)</' + t.replace('.', '\\.') + '>'));
    return r ? r[1].replace(/&lt;/g, '<') : null;
  };
  return {
    postaja: tag('merilno_mesto'),
    od: tag('datum_od'),
    do: tag('datum_do'),
    pm25: num(tag('pm2.5')),
    pm10: num(tag('pm10')),
  };
}

export default async function handler(req, res) {
  try {
    const r = await fetch(ARSO_URL, { headers: { 'User-Agent': 'dihamo-kar-kurimo' } });
    if (!r.ok) throw new Error('ARSO ' + r.status);
    const xml = await r.text();
    const p = preberiPostajo(xml);
    if (!p) throw new Error('Postaja ni v podatkih');
    res.setHeader('Cache-Control', 's-maxage=900, stale-while-revalidate=3600');
    res.status(200).json({ ok: true, vir: 'ARSO', ...p });
  } catch (e) {
    res.setHeader('Cache-Control', 's-maxage=60');
    res.status(502).json({ ok: false, napaka: String(e.message || e) });
  }
}
