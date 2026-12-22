// Compares the generated Roblox collision with the drawn model, in both directions: node tools/campus/collision.test.mjs [DIR with FloorData, WallData]
// Floors: is the invisible floor where the drawn one is? Walls: do short walks end in the same place? Falls: does anybody drop through? No Studio needed, about 1.5 minutes.
import fs from 'node:fs';
import { loadWorld } from '../../web/build/world.mjs';
import { Body, HEIGHT, STEP } from '../../web/src/body.js';
import { PLACES } from '../../web/src/places.js';
const dir = process.argv[2] ?? new URL('../../src/Server/WorldBuild', import.meta.url).pathname, R = 0.3, CELL = 4, DT = 1 / 30;
const rows = (d) => fs.readdirSync(`${dir}/${d}`).filter((f) => f.endsWith('.luau')).flatMap((f) => /return "([^"]*)"/.exec(fs.readFileSync(`${dir}/${d}/${f}`, 'utf8'))[1].split(' ').map((r) => r.split(',').map(Number)));
const grid = new Map(), put = (list, o, x, z, r) => { for (let i = Math.floor((x - r) / CELL); i <= Math.floor((x + r) / CELL); i++) for (let k = Math.floor((z - r) / CELL); k <= Math.floor((z + r) / CELL); k++) { const key = i * 4096 + k; if (!grid.has(key)) grid.set(key, { t: [], w: [] }); grid.get(key)[list].push(o); } }, none = { t: [], w: [] }, at = (x, z) => grid.get(Math.floor(x / CELL) * 4096 + Math.floor(z / CELL)) ?? none;
let nt = 0, nw = 0;
for (const [x, y, z, w, d, sx, sz] of rows('FloorData')) { nt++; put('t', { x: x / 100, y: y / 100, z: z / 100, w: w / 200, d: d / 200, sx: sx / 1000, sz: sz / 1000 }, x / 100, z / 100, Math.max(w, d) / 200); }
for (const [x, z, l, t, y0, y1, ux, uz] of rows('WallData')) { nw++; const n = Math.hypot(ux, uz); put('w', { x: x / 100, z: z / 100, l: l / 200, t: t / 200, y0: y0 / 100, y1: y1 / 100, ux: ux / n, uz: uz / n }, x / 100, z / 100, Math.hypot(l, t) / 200 + R); }
const { world, solids } = await loadWorld(), land = solids.find((s) => s.name.startsWith('Terrain|terrain'));
const bareWorld = new (world.constructor)([land]);
const inside = (x, z) => x > -600 && x < 640 && z > -345 && z < 345;
// what carries somebody: terrain, a tile, or the top of a wall box, under feet about as wide as those of a Roblox character
const FEET = [[0, 0], [0.2, 0], [-0.2, 0], [0, 0.2], [0, -0.2]];
function support(x, z, top) {
  let h = bareWorld.under(x, z, top);
  for (const [a, b] of FEET) {
    const px = x + a, pz = z + b, here = at(px, pz);
    for (const t of here.t) { const dx = px - t.x, dz = pz - t.z; if (Math.abs(dx) > t.w || Math.abs(dz) > t.d) continue; const y = t.y + t.sx * dx + t.sz * dz; if (y <= top && y > h) h = y; }
    for (const w of here.w) { const dx = px - w.x, dz = pz - w.z; if (w.y1 <= top && w.y1 > h && Math.abs(dx * w.ux + dz * w.uz) <= w.l && Math.abs(dz * w.ux - dx * w.uz) <= w.t) h = w.y1; }
  }
  return h;
}
function push(p) { for (let r = 0; r < 4; r++) { let moved = false; for (const w of at(p.x, p.z).w) { if (w.y1 < p.y + STEP || w.y0 > p.y + 1.45) continue; const dx = p.x - w.x, dz = p.z - w.z, a = dx * w.ux + dz * w.uz, b = dz * w.ux - dx * w.uz, ca = Math.max(-w.l, Math.min(w.l, a)), cb = Math.max(-w.t, Math.min(w.t, b)); let ea = a - ca, eb = b - cb, d = Math.hypot(ea, eb); if (d >= R - 1e-4) continue; if (d < 1e-6) { eb = b < 0 ? -1 : 1; ea = 0; p.x += (-w.uz) * eb * (w.t - Math.abs(b) + R); p.z += w.ux * eb * (w.t - Math.abs(b) + R); } else { const k = (R - d) / d; p.x += (ea * w.ux - eb * w.uz) * k; p.z += (ea * w.uz + eb * w.ux) * k; } moved = true; } if (!moved) return; } }
// is the first thing overhead the back of a floor at plaza level?
function closed(x, y, z) { if (y > -2.5) return false; let best = 1e9, up = 0; for (const s of solids) { const b = s.box; if (s.name.includes('garage') || b[0] > x || b[3] < x || b[2] > z || b[5] < z || b[4] < y + 1) continue; if (!s.start) s.sort(); const a = s.array, c = Math.floor((z - b[2]) / 4) * s.nx + Math.floor((x - b[0]) / 4); for (let n = s.start[c]; n < s.start[c + 1]; n++) { const T = []; for (let i = 0; i < 3; i++) { const p = s.index[s.list[n] + i] * 3; T.push(a[p] * s.scale[0] + s.offset[0], a[p + 1] * s.scale[1] + s.offset[1], a[p + 2] * s.scale[2] + s.offset[2]); }
  const bx = T[3] - T[0], bz = T[5] - T[2], cx = T[6] - T[0], cz = T[8] - T[2], d = bx * cz - cx * bz; if (Math.abs(d) < 1e-9) continue; const px = x - T[0], pz = z - T[2], u = (px * cz - cx * pz) / d, v = (bx * pz - px * bz) / d; if (u < 0 || v < 0 || u + v > 1) continue; const h = T[1] + u * (T[4] - T[1]) + v * (T[7] - T[1]); if (h > y + 1 && h < best) { best = h; up = d < 0 ? 1 : 0; } } } return up === 1 && best < 2 && best > y + 3.8; }
// was it a drawn wall that stopped somebody, or only the edge of a road lying over the grass?
function upright(q) { world.gather(q.x, q.y, q.z); const a = world.near; for (let n = 0; n < world.count * 18; n += 18) if (Math.abs(a[n + 10]) < 0.64 && a[n + 12] < q.x + 0.45 && a[n + 13] > q.x - 0.45 && a[n + 16] < q.z + 0.45 && a[n + 17] > q.z - 0.45 && a[n + 14] < q.y + 1.4 && a[n + 15] > q.y + 0.75) return true; return world.stems.length === 0 && false; }
let seed = Number(process.env.SEED ?? 11); const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

// people wander over the drawn model; wherever they are, both worlds are asked the same questions
const F = { campus: { n: 0, ok: 0, low: [], high: [] }, city: { n: 0, ok: 0, low: [], high: [] } }, W = { campus: { n: 0, through: [], blocked: [] }, city: { n: 0, through: [], blocked: [] } }, starts = PLACES.filter((p) => p.walk).map((p) => p.walk), t0 = performance.now(), LIMIT = Number(process.env.TEST_SECONDS ?? 50) * 1000;
for (let k = 0; performance.now() - t0 < LIMIT; k++) {
  let x, y, z; if (k % 3) [x, y, z] = starts[k % starts.length]; else { x = (random() * 2 - 1) * 900; z = (random() * 2 - 1) * 700; y = world.drop(x, z, 20); if (y < -100 || y > bareWorld.under(x, z, 99) + 1.5) continue; }
  const b = new Body(world); b.place(x, world.drop(x, z, y + 1), z); if (!b.free(b.x, b.y, b.z)) continue;
  let a = random() * 7;
  for (let i = 0; i < 900; i++) {
    if (i % 75 === 0) a += (random() - 0.5) * 2.6;
    b.move(DT, { x: Math.cos(a), z: Math.sin(a) }, 0, false, true);
    if (i % 9 || !b.grounded) continue;
if (closed(b.x, b.y, b.z)) break;                      // the hollow space under the plaza: shut in Roblox
    const g = inside(b.x, b.z) ? 'campus' : 'city', f = F[g], h = support(b.x, b.z, b.y + STEP + 0.05), d = h - b.y; f.n++;
    if (Math.abs(d) < 0.25) f.ok++; else (d < 0 ? f.low : f.high).push([b.x, b.y, b.z, d]);
    if (i % 27) continue;
    // the same short walk in both worlds
    const e = random() * 7, dx = Math.cos(e), dz = Math.sin(e), q = new Body(world), p = { x: b.x, y: b.y, z: b.z }; q.place(b.x, b.y, b.z);
    push(p); if (Math.hypot(p.x - b.x, p.z - b.z) > 0.6) { W[g].blocked.push([b.x, b.y, b.z, 0]); continue; }
    let fell = false;
    for (let s = 0; s < 16; s++) { q.move(DT, { x: dx, z: dz }); q.vx = dx * 4.5; q.vz = dz * 4.5; if (Math.abs(q.y - b.y) > 1) { fell = true; break; } p.x += dx * 0.15; p.z += dz * 0.15; push(p); const h2 = support(p.x, p.z, p.y + STEP); if (h2 > p.y - 1.5) p.y = h2; }
    if (fell) continue;
    const drawn = (q.x - b.x) * dx + (q.z - b.z) * dz, made = (p.x - b.x) * dx + (p.z - b.z) * dz; W[g].n++;
    if (made > drawn + 0.8 && upright(q)) W[g].through.push([b.x, b.y, b.z, made - drawn]); else if (made < drawn - 0.8) W[g].blocked.push([b.x, b.y, b.z, made - drawn]);
  }
}
// people wander over the generated world alone: does anybody ever drop through a floor that is drawn?
const falls = [], t1 = performance.now(), LIMIT2 = Number(process.env.FALL_SECONDS ?? 20) * 1000; let steps = 0;
for (let k = 0; performance.now() - t1 < LIMIT2; k++) {
  const [x, y, z] = starts[k % starts.length], p = { x, z, y: support(x, z, y + 1) }; let a = random() * 7;
  for (let i = 0; i < 1500; i++) {
    if (i % 60 === 0) a += (random() - 0.5) * 2.6;
    p.x += Math.cos(a) * 0.15; p.z += Math.sin(a) * 0.15; push(p); steps++;
    if (Math.abs(p.x) > 900 || Math.abs(p.z) > 700) break;
    const h = support(p.x, p.z, p.y + STEP);
    if (h < p.y - 0.8) { const drawn = world.under(p.x, p.z, p.y + STEP); if (drawn > h + 0.8 && Math.abs(drawn - p.y) < 0.6) { falls.push([p.x, p.y, p.z, h - p.y]); break; } }
    p.y = h;
  }
}
const show = (L) => { const c = new Map(); for (const [x, y, z, d] of L) { const key = [Math.round(x / 10) * 10, Math.round(y), Math.round(z / 10) * 10].join(); const e = c.get(key) ?? { n: 0, d }; e.n++; c.set(key, e); } return [...c].sort((a, b) => b[1].n - a[1].n).slice(0, 10).map(([k, e]) => `${k}×${e.n}(${e.d.toFixed(1)})`).join('  '); }, pc = (a, b) => (100 * a / b).toFixed(2) + ' %';
console.log(nt, 'tiles,', nw, 'walls');
let bad = 0;
for (const g of ['campus', 'city']) { const f = F[g], w = W[g], lim = g === 'campus' ? [1.5, 3, 2] : [1.5, 7, 1];
  console.log(`${g}: floor right at ${pc(f.ok, f.n)} of ${f.n} spots; too low ${pc(f.low.length, f.n)}, too high ${pc(f.high.length, f.n)}\n   low: ${show(f.low)}\n   high: ${show(f.high)}`);
  console.log(`   ${w.n} short walks: through something drawn ${pc(w.through.length, w.n)}, stopped by nothing ${pc(w.blocked.length, w.n)}\n   through: ${show(w.through)}\n   blocked: ${show(w.blocked)}`);
  if (f.n < 5000 || w.n < 1500 || f.low.length / f.n * 100 > lim[0] || w.through.length / w.n * 100 > lim[1] || w.blocked.length / w.n * 100 > lim[2]) bad++; }
console.log(`generated world alone: ${(steps * 0.15 / 1000).toFixed(0)} km walked, ${falls.length} falls through a drawn floor\n   ${show(falls)}`);
if (steps < 100000 || falls.length / (steps * 0.15 / 1000) > 0.1) bad++;
console.log(bad ? 'NOT GOOD ENOUGH' : 'good'); process.exit(bad ? 1 : 0);
