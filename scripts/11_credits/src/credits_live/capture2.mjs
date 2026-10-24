// render frames of a page of web/ (env PAGE, default index.html) in headless Chrome:  node src/credits_live/capture2.mjs <outdir> <n> <cfg.json> [t0] [port]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [out, ns, cfgf, t0 = '121.8', port = '8795'] = process.argv.slice(2); const N = +ns;
fs.mkdirSync(out, { recursive: true });
const cfg = encodeURIComponent(fs.readFileSync(cfgf, 'utf8'));
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] });
const p = await b.newPage({ viewport: { width: 1920, height: 804 } });
p.on('console', m => { if (m.type() === 'error') console.error('PAGE', m.text().slice(0, 300)); }); p.on('pageerror', e => console.error('PAGEERR', e.message));
await p.goto(`http://127.0.0.1:${port}/${process.env.PAGE || "index.html"}?t0=${t0}&cfg=${cfg}&${process.env.QUERY || ""}`);
await p.waitForFunction('window.READY === true || window.BOOT_ERROR', null, { timeout: 300000 });
const err = await p.evaluate('window.BOOT_ERROR'); if (err) { console.error('BOOT', err); process.exit(1); }
const T = Date.now();
for (let i = 0; i < N; i++) {
  const f = `${out}/${String(i).padStart(4, '0')}.png`; if (fs.existsSync(f)) continue;
  const d = await p.evaluate(i => window.renderFrame(i), i); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64'));
  if (i % 48 === 0) console.log('frame', i, ((Date.now() - T) / 1000).toFixed(0) + 's');
}
await b.close(); console.log('DONE', N);
