// Checks the built page in Chromium: node build/shoot.mjs OUT_DIR [--phone] [place ...]   Needs `npm run build` first.
// node build/shoot.mjs --card FILE.jpg   writes the preview picture for shared links
import { chromium, devices } from 'playwright';
import { preview } from 'vite';
import fs from 'node:fs';
const args = process.argv.slice(2), card = args[0] === '--card', phone = args.includes('--phone'), [out, ...places] = args.filter((a) => !a.startsWith('--'));
if (!card) fs.mkdirSync(out, { recursive: true });
const url = process.env.PAGE_URL, server = url ? null : await preview({ root: new URL('..', import.meta.url).pathname, preview: { host: '127.0.0.1', port: 0 }, logLevel: 'silent' });
const base = url ?? server.resolvedUrls.local[0];
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ['--use-angle=gl-egl', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'] });
const page = await browser.newPage(phone ? { ...devices['Pixel 7'] } : { viewport: card ? { width: 1200, height: 630 } : { width: 1440, height: 900 } });
const said = new Set();
page.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !said.has(m.text())) { said.add(m.text()); console.log(m.type(), m.text().slice(0, 300)); } });
page.on('pageerror', (e) => console.log('PAGE ERROR', e.message));
page.on('requestfailed', (r) => console.log('request failed', r.url()));
const t = Date.now();
await page.goto(base + '?debug#' + (places[0] ?? ''));
await page.waitForSelector('html[data-ready=true]', { timeout: 90000 });
console.log('loaded in', Date.now() - t, 'ms;', await page.evaluate(() => { const g = ifm.renderer.getContext(), e = g.getExtension('WEBGL_debug_renderer_info'); return g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER); }));
if (card) {
  await page.addStyleTag({ content: 'header, #tools, #places, #labels, #loading { display: none !important; }' });
  await page.waitForTimeout(600);
  await page.screenshot({ path: out, quality: 84, type: 'jpeg' });
} else for (const id of places.length ? places : await page.$$eval('#places button', (b) => b.map((q) => q.dataset.id))) {
  await page.evaluate((i) => ifm.show(i, true), id);
  const r = await page.evaluate(async () => { const f = []; let last = performance.now(); for (let i = 0; i < 24; i++) { ifm.wake(); await new Promise(requestAnimationFrame); const n = performance.now(); f.push(n - last); last = n; } f.sort((a, b) => a - b); const i = ifm.renderer.info.render; return { ms: Math.round(f[12]), worst: Math.round(f[23]), calls: i.calls, triangles: i.triangles }; });
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${out}/${id}.jpg`, quality: 88, type: 'jpeg' });
  console.log(id.padEnd(14), JSON.stringify(r));
}
await browser.close();
await server?.close();
process.exit(0);
