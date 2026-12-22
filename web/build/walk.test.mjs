// Walks a few hundred people through the campus without a browser: node build/walk.test.mjs     Needs `npm run pack` first.
import { PLACES } from '../src/places.js';
import { Body, HEIGHT, LIMIT } from '../src/body.js';
import { loadWorld } from './world.mjs';
const { world, solids } = await loadWorld(), DT = 1 / 60, still = { x: 0, z: 0 };
let bad = 0, seed = 7;
const ok = (name, pass, note = '') => { if (!pass) bad++; console.log(pass ? 'ok  ' : 'FAIL', name, note); }, random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const at = (x, y, z, fly) => { const b = new Body(world); b.place(x, fly ? y : world.drop(x, z, y + 2), z, fly); return b; }, run = (b, s, x, z, ...rest) => { for (let i = 0; i < s / DT; i++) b.move(DT, { x, z }, ...rest); return b; };
{ let worst = 0, all = 0, name; for (const s of solids) { const t = performance.now(); s.sort(); const d = performance.now() - t; all += d; if (d > worst) { worst = d; name = s.name; } } ok('sorting triangles is quick', worst < 120, `${all.toFixed(0)} ms for everything, at most ${worst.toFixed(0)} ms at once (${name})`); }
for (const p of PLACES.filter((q) => q.walk)) { const [x, y, z] = p.walk, b = at(x, y + 1, z); let room = 0; for (let a = 0; a < 8; a++) { const c = run(at(x, y + 1, z), 2, Math.cos(a * Math.PI / 4), Math.sin(a * Math.PI / 4)); if (Math.hypot(c.x - x, c.z - z) > 4) room++; } ok('starting spot: ' + p.id, b.free(b.x, b.y, b.z) && b.grounded && room >= 4, `height ${b.y.toFixed(1)}, free in ${room} of 8 directions`); }
{ const b = at(92, 0, 9); let top = b.y; const y = b.y; b.move(DT, still, 0, true); for (let i = 0; i < 90; i++) { b.move(DT, still); top = Math.max(top, b.y); } ok('a jump is about 1.2 m high and ends on the floor', top - y > 1.1 && top - y < 1.4 && b.grounded && Math.abs(b.y - y) < 0.01, (top - y).toFixed(2)); }
for (const [n, x, y, z, dx, dz, s, far] of [['the garden, end to end', 92, 0, -3, -1, 0, 58, 250], ['south-west road', 70, -6.8, 170, 1, 0, 12, 50], ['motorway bridge', -178, -6, 225, 0, 1, 12, 48], ['grass beside a road', 58, -30, -420, 1, 0, 6, 9], ['through the Ziraat gate', -79, -7, 169, 0, -1, 8, 12]]) { const b = at(x, y, z), y0 = b.y; run(b, s, dx, dz); const d = Math.hypot(b.x - x, b.z - z); ok('walk: ' + n, d > far && b.grounded, `${d.toFixed(0)} m, height ${y0.toFixed(1)} -> ${b.y.toFixed(1)}`); }
{ const b = run(at(344, 0, -24), 14, 0.99, 0.14); ok('the front of the mosque holds', b.x < 388 && b.y > -1, 'x ' + b.x.toFixed(1)); }
{ const b = run(at(392, 34, -8, true), 10, 0, 0, -1); ok('its dome can be landed on', !b.flying && b.y > 12, b.y.toFixed(1) + ' m'); }
{ const b = run(at(120, -6.8, -176), 6, 0, -1); ok('railings hold', b.y > -8, 'height ' + b.y.toFixed(1)); }
{ const b = run(at(72, -6.9, 178), 6, 0, 1); ok('verges carry', b.y > -8, 'height ' + b.y.toFixed(1)); }
{ const b = run(at(-150, 100, 60, true), 6, 1, 0, 0, false, true); ok('towers stop people who fly', b.x < -55, 'x ' + b.x.toFixed(0)); }
{ const b = run(at(0, 500, 0, true), 30, 1, 0, 0, false, true); ok('the world has an end', b.x <= LIMIT.x && Number.isFinite(b.y)); b.place(-3000, 2000, 9000, true); const x = b.x; b.move(DT, still); ok('and nobody can start outside', Math.abs(b.x - x) < 0.01 && b.y <= LIMIT.y); }
{ const b = run(at(92, 60, 9, true), 12, 0, 0, -1); ok('flying down to the ground lands', !b.flying && b.grounded, 'height ' + b.y.toFixed(2)); }
{ let people = 0, stuck = [], lost = 0, steps = 0, reach = 0, shaky = [], slow = 0; const t0 = performance.now(), starts = PLACES.filter((q) => q.walk).map((q) => q.walk);
  while (people < 240 && performance.now() - t0 < 45000) {
    // half from the starting spots, half from anywhere
    let x, y, z; if (people % 2) [x, y, z] = starts[Math.floor(random() * starts.length)]; else { x = (random() * 2 - 1) * 940; z = (random() * 2 - 1) * 740; y = world.drop(x, z, 400); if (y < -100) continue; }
    const b = at(x, y + 0.3, z, random() < 0.25); if (!b.flying && !b.free(b.x, b.y, b.z)) { if (people % 2 === 0) continue; } people++;
    let a = random() * 7, far = 0; const px = b.x, pz = b.z;
    for (let i = 0; i < 1500; i++) { if (i % 90 === 0) a += (random() - 0.5) * 3; const t = performance.now(); b.move(DT, { x: Math.cos(a), z: Math.sin(a) }, b.flying ? Math.sin(i / 90) : 0, random() < 0.01, people % 3 === 0); slow = Math.max(slow, performance.now() - t); steps++; far = Math.max(far, Math.hypot(b.x - px, b.z - pz)); }
    reach += far; if (far < 1.5) stuck.push([px, y, pz].map(Math.round).join()); if (b.y < -60) lost++;
    for (let i = 0; i < 90; i++) b.move(DT, still); const y1 = b.y, x1 = b.x, z1 = b.z; for (let i = 0; i < 30; i++) b.move(DT, still); if (!b.flying && Math.hypot(b.x - x1, b.y - y1, b.z - z1) > 0.02 && b.grounded) shaky.push([x1, y1, z1].map((q) => q.toFixed(1)).join());
  }
  ok('nobody falls out of the world', !lost, String(lost)); ok('few get stuck', stuck.length < people * 0.06, `${stuck.length} of ${people}, average reach ${(reach / people).toFixed(0)} m  ${stuck.slice(0, 5).join('  ')}`); ok('people stand still', shaky.length < 4, shaky.join('  '));
  ok('fast enough', (performance.now() - t0) / steps < 0.25, `${((performance.now() - t0) / steps * 1000).toFixed(0)} µs per step on average, ${slow.toFixed(1)} ms at worst`); }
console.log(bad ? bad + ' failed' : 'all passed'); process.exit(bad ? 1 : 0);
