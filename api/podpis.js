// Vercel strežniška funkcija: /api/podpis
// GET  -> vrne število podpisov {stevilo}
// POST -> shrani podpis {email, soglasje, web (past za robote), t (ms od prikaza obrazca)}
// Podatki so v bazi Upstash Redis (povezana prek Vercela). Ena e-pošta = en podpis.

const URL_ = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
const TOKEN = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
const KLJUC = 'podpisi';
const NA_URO = 30; // največ podpisov z enega naslova IP na uro

async function redis(...ukazi) {
  const r = await fetch(URL_ + '/pipeline', {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + TOKEN, 'Content-Type': 'application/json' },
    body: JSON.stringify(ukazi),
  });
  if (!r.ok) throw new Error('redis ' + r.status);
  const j = await r.json();
  return j.map((x) => x.result);
}

async function sha(s) {
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Buffer.from(b).toString('hex').slice(0, 24);
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (!URL_ || !TOKEN) return res.status(503).json({ napaka: 'baza ni povezana' });
  try {
    if (req.method === 'GET') {
      const [n] = await redis(['HLEN', KLJUC]);
      return res.status(200).json({ stevilo: n || 0 });
    }
    if (req.method !== 'POST') return res.status(405).json({ napaka: 'metoda' });

    let b = req.body || {};
    if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
    const email = String(b.email || '').trim().toLowerCase();

    // past za robote: skrito polje mora ostati prazno, obrazec ne sme biti oddan v 2 s
    if (b.web || Number(b.t) < 2000) {
      const [n] = await redis(['HLEN', KLJUC]);
      return res.status(200).json({ ok: true, stevilo: n || 0 });
    }
    if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email))
      return res.status(400).json({ napaka: 'email' });
    if (b.soglasje !== true) return res.status(400).json({ napaka: 'soglasje' });

    const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'x';
    const rk = 'omejitev:' + (await sha(ip + new Date().toISOString().slice(0, 13)));
    const [st] = await redis(['INCR', rk], ['EXPIRE', rk, 3600]);
    if (st > NA_URO) return res.status(429).json({ napaka: 'prevec' });

    const [nov, n] = await redis(['HSETNX', KLJUC, email, new Date().toISOString()], ['HLEN', KLJUC]);
    return res.status(200).json({ ok: true, ze: nov === 0, stevilo: n });
  } catch (e) {
    return res.status(500).json({ napaka: 'streznik' });
  }
}
