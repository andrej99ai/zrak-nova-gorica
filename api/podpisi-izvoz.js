// Vercel strežniška funkcija: /api/podpisi-izvoz?kljuc=...
// Vrne vse podpise kot datoteko CSV (e-naslov, čas podpisa). Deluje samo s pravim ključem
// (spremenljivka IZVOZ_KLJUC v nastavitvah projekta na Vercelu).
const URL_ = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
const TOKEN = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  const k = process.env.IZVOZ_KLJUC;
  if (!k || !URL_ || req.query.kljuc !== k) return res.status(404).send('Ni najdeno');
  const r = await fetch(URL_ + '/hgetall/podpisi', { headers: { Authorization: 'Bearer ' + TOKEN } });
  const { result = [] } = await r.json();
  const vrst = [];
  for (let i = 0; i < result.length; i += 2) vrst.push([result[i + 1], result[i]]);
  vrst.sort((a, b) => a[0].localeCompare(b[0]));
  const csv = '﻿cas_podpisa;e_naslov\n' + vrst.map(([t, e]) => t + ';' + e).join('\n') + '\n';
  res.setHeader('Content-Type', 'text/csv; charset=utf-8');
  res.setHeader('Content-Disposition', 'attachment; filename="podpisi.csv"');
  return res.status(200).send(csv);
}
