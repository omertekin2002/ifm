// Behaviour checks of the built page: node build/test.mjs     Needs `npm run build` first; CHROMIUM as in shoot.mjs.
import { chromium, devices } from 'playwright';
import { preview } from 'vite';
const server = process.env.PAGE_URL ? null : await preview({ root: new URL('..', import.meta.url).pathname, preview: { host: '127.0.0.1', port: 0 }, logLevel: 'silent' });
const base = process.env.PAGE_URL ?? server.resolvedUrls.local[0];
const gpu = ['--use-angle=gl-egl', '--ignore-gpu-blocklist'];
let browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: gpu }), bad = 0;
const ok = (name, pass, note = '') => { if (!pass) bad++; console.log(pass ? 'ok  ' : 'FAIL', name, note); };
async function open(options = {}, before, hash = '') {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, ...options });
  page.errors = [];
  page.on('pageerror', (e) => page.errors.push(e.message));
  await before?.(page);
  await page.goto(`${base}?debug#${hash}`, { waitUntil: 'commit' });
  return page;
}
const ready = (p) => p.waitForSelector('html[data-ready=true]', { timeout: 60000 });
const state = (p) => p.evaluate(() => ({ ...ifm.state(), p: ifm.camera.position.toArray(), t: ifm.controls.target.toArray(), d: ifm.controls.getDistance(), frame: ifm.renderer.info.render.frame, ratio: ifm.renderer.getPixelRatio(), over: ifm.camera.position.y - ifm.ground(ifm.camera.position.x, ifm.camera.position.z) }));
const settle = async (p, max = 6000) => { const t = Date.now(); while (Date.now() - t < max) { const s = await state(p); if (s.sharp && !s.flight) return Date.now() - t; await p.waitForTimeout(60); } return Infinity; };
const jump = async (p, id) => { await p.evaluate((i) => ifm.show(i, true), id); await settle(p); };
const drag = async (p, x0, y0, x1, y1, button = 'left') => { await p.mouse.move(x0, y0); await p.mouse.down({ button }); await p.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, { steps: 5 }); await p.mouse.move(x1, y1, { steps: 5 }); await p.mouse.up({ button }); };

const page = await open(); await ready(page);
const places = await page.$$eval('#places button', (b) => b.map((q) => q.dataset.id));
for (const id of places) {
  await jump(page, id); const a = await state(page);
  await drag(page, 640, 560, 640, 60); const ms = await settle(page), b = await state(page); await page.waitForTimeout(400); const c = await state(page);
  ok('drag to the ground: ' + id, ms < 3500 && c.frame === b.frame && b.over > 1.4 && b.d > a.d * 0.8, `still after ${ms} ms, distance ${a.d.toFixed(0)} -> ${b.d.toFixed(0)}, ${b.over.toFixed(1)} m above ground`);
}
await jump(page, 'skyline'); await drag(page, 640, 360, 790, 380); { const ms = await settle(page); ok('sharp soon after a drag', ms < 2600, ms + ' ms'); }
for (let i = 0; i < 12; i++) await drag(page, 1100, 360, 100, 360, 'right');
await settle(page); { const s = await state(page); ok('panning stays within reach', Math.abs(s.t[0]) <= 901 && Math.abs(s.t[2]) <= 701, s.t.map(Math.round).join()); }
for (const [x, y, what] of [[640, 360, 'centre'], [560, 250, 'a tower'], [300, 600, 'the street'], [900, 150, 'the sky'], [420, 330, 'an office block']]) {
  await jump(page, 'skyline'); await page.mouse.move(x, y); for (let i = 0; i < 60; i++) { await page.mouse.wheel(0, -240); await page.waitForTimeout(16); } await settle(page);
  const s = await state(page), inside = await page.evaluate(() => { const p = ifm.camera.position; return [-6, 0, 6].every((a) => [-6, 0, 6].every((b) => ifm.roof(p.x + a, p.z + b) > p.y + 2)); });      // heights come in 4 m cells: only counts if everything around is higher
  ok('zoom in on ' + what, s.p.every(Number.isFinite) && s.over > 1.4 && !inside, `at ${s.p.map(Math.round)}, ${s.d.toFixed(0)} m from target`);
}
for (let i = 0; i < 60; i++) await page.mouse.wheel(0, 400); await settle(page); ok('zoom out has an end', (await state(page)).d < 1510);
// flights: never inside a building
let hits = [];
for (let i = 0; i < places.length; i++) { const from = places[i], to = places[(i + 4) % places.length]; await jump(page, from); await page.evaluate((t) => ifm.show(t), to);
  const n = await page.evaluate(() => new Promise((done) => { let n = 0; const f = () => { const p = ifm.camera.position; if (ifm.roof(p.x, p.z) > p.y + 1 && ifm.ground(p.x, p.z) < ifm.roof(p.x, p.z) - 12) n++; if (ifm.state().flight) requestAnimationFrame(f); else done(n); }; requestAnimationFrame(f); })); if (n) hits.push(`${from}>${to}:${n}`); }
ok('flights keep clear of buildings', !hits.length, hits.join(' '));
await jump(page, 'skyline'); await page.mouse.dblclick(620, 420); await page.waitForTimeout(200); { const f = (await state(page)).flight; await settle(page); const s = await state(page); ok('double-click goes there', f && s.d < 400, s.d.toFixed(0) + ' m'); }
await page.focus('#view'); { const a = await state(page); await page.keyboard.press('ArrowRight'); await page.waitForTimeout(300); const b = await state(page); ok('arrow keys move', Math.hypot(a.t[0] - b.t[0], a.t[2] - b.t[2]) > 0.5); }
await page.click('#open-about'); ok('About opens at its heading', await page.evaluate(() => document.activeElement.id === 'about-title' && document.querySelector('#about').scrollTop === 0));
{ const b = await page.locator('#about').boundingBox(); await page.mouse.click(b.x + 8, b.y + 60); ok('its margin does not close it', await page.evaluate(() => about.open)); await page.mouse.click(b.x - 30, b.y + 60); ok('clicking beside it does', await page.evaluate(() => !about.open)); }
await page.evaluate(() => { window.x = ifm.renderer.getContext().getExtension('WEBGL_lose_context'); x.loseContext(); }); await page.waitForTimeout(500); await page.evaluate(() => x.restoreContext()); await page.waitForTimeout(1500); await settle(page);
ok('picture returns after a lost context', await page.evaluate(() => document.querySelector('#notice').hidden && ifm.renderer.info.render.triangles > 1e6)); ok('no script errors', !page.errors.length, page.errors.join('; ')); await page.close();

{ const p = await open({}, (q) => q.route('**/roads.glb*', (r) => r.abort())); await ready(p); ok('one missing file: the rest loads, with a message', await p.evaluate(() => !document.querySelector('#notice').hidden && ifm.scene.children.length > 5) && !p.errors.length, p.errors.join()); await p.click('#dismiss'); ok('message can be closed', await p.locator('#notice').isHidden()); await p.close(); }
{ let release; const held = new Promise((r) => { release = r; }), p = await open({}, async (q) => { await q.route('**/cover.webp*', async (r) => { await held; await r.continue(); }); await q.route('**/*ext-700*', (r) => r.abort()); }); await ready(p); await settle(p); await p.waitForTimeout(500); const a = (await state(p)).frame; release(); await p.waitForTimeout(2000); ok('late ground picture gets drawn', (await state(p)).frame > a && !p.errors.length, p.errors.join()); await p.close(); }
{ const p = await open({ ...devices['Pixel 7'], reducedMotion: 'reduce' }, null, 'mosque'); await ready(p); await settle(p); const c = await p.context().newCDPSession(p), tap = async (x0, y0, x1, y1) => { await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x0, y: y0 }] }); if (x1 !== x0) for (let i = 1; i < 5; i++) await c.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x0 + ((x1 - x0) * i) / 4, y: y0 + ((y1 - y0) * i) / 4 }] }); await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); };
  const a = await state(p); await tap(100, 400, 240, 400); await tap(100, 400, 240, 400); await settle(p); const b = await state(p); ok('two swipes are not a double-tap', Math.abs(a.d - b.d) < 3, `${a.d.toFixed(0)} -> ${b.d.toFixed(0)} m`);
  await tap(200, 500, 200, 500); await p.waitForTimeout(90); await tap(200, 500, 200, 500); await settle(p); const d = await state(p); ok('a double-tap is, once', d.d < b.d * 0.75 || Math.hypot(...d.t.map((v, i) => v - b.t[i])) > 1, `${b.d.toFixed(0)} -> ${d.d.toFixed(0)} m`); ok('labels fit on the phone', await p.evaluate(() => [...document.querySelectorAll('#labels span')].filter((e) => e.style.visibility === 'visible').every((e) => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }))); await p.close(); }
await browser.close();
browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ['--disable-gpu', '--disable-3d-apis'] });
{ const p = await browser.newPage(); await p.goto(base); await p.waitForTimeout(800); ok('no 3D graphics: message, and About works', await p.locator('#notice').isVisible() && await p.click('#open-about').then(() => p.locator('#about').isVisible())); }
await browser.close(); await server?.close();
console.log(bad ? bad + ' failed' : 'all passed'); process.exit(bad ? 1 : 0);
