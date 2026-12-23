// Drives cars through the campus without a browser: node build/car.test.mjs     Needs `npm run pack` first.
import { Car } from '../src/car.js';
import { Body } from '../src/body.js';
import { CARS } from '../src/cars.js';
import { PLACES } from '../src/places.js';
import { loadWorld } from './world.mjs';
const { world, info, solids } = await loadWorld(), DT = 1 / 60;
let bad = 0, seed = 11;
const ok = (name, pass, note = '') => { if (!pass) bad++; console.log(pass ? 'ok  ' : 'FAIL', name, note); }, random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
for (const s of solids) s.sort();
const run = (c, s, input, until) => { let t = 0; for (; t < s; t += DT) { c.move(DT, typeof input === 'function' ? input(t) : input); if (until?.(c)) break; } return t; };
const flat = Object.assign(world.probe(), { solids: [], gather() { this.count = 1; this.near.set([-1e4, 0, -1e4, -1e4, 0, 4e4, 4e4, 0, -1e4, 0, 1, 0, -1e4, 4e4, 0, 0, -1e4, 4e4]); this.stems.length = 0; }, probe() { return this; } });
for (const spec of CARS.filter((c) => info.cars[c.id])) {
  const make = (w) => new Car(w, spec, info.cars[spec.id]), at = (x, y, z, turn = 0) => { const c = make(world); c.place(x, world.under(x, z, y + 1.5), z, turn); return c; };
  { const c = make(flat); c.place(0, 0, 0, 0); c.y = 0; const t = run(c, 30, { throttle: 1 }, (q) => q.kmh > 100), v = c.kmh; const x = c.x; const s = run(c, 10, { throttle: -1 }, (q) => q.speed < 0.5); ok(spec.id + ': 0-100 km/h', t > 3 && t < 9 && v > 99, t.toFixed(1) + ' s'); ok('brakes from 100', c.x - x < 60 && c.x - x > 20, `${(c.x - x).toFixed(0)} m, ${s.toFixed(1)} s`); }
  { const c = make(flat); c.place(0, 0, 0, 0); run(c, 1.2, { throttle: 0.6 }); let lo = 1e9, hi = -1e9; run(c, 14, (t) => ({ throttle: c.kmh < 14 ? 0.4 : 0, steer: 1 }), (q) => { if (q.speed > 2) { lo = Math.min(lo, q.z); hi = Math.max(hi, q.z); } }); ok('turning circle', hi - lo > 7 && hi - lo < 16 && c.turn < -3, `${(hi - lo).toFixed(1)} m, to the right`); }
  { const c = make(flat); c.place(0, 0, 0, 0); run(c, 12, { throttle: 1 }); const v = c.kmh; run(c, 3, { throttle: 0.6, steer: 1 }); ok('full lock at speed does not spin it', Math.abs(c.vx * Math.sin(c.turn) + c.vz * Math.cos(c.turn)) < Math.abs(c.speed) * 0.4, `from ${v.toFixed(0)} km/h`); run(c, 1.2, { throttle: 0, steer: 1, handbrake: true }); ok('the handbrake slides', c.slip > 0.05 || Math.abs(c.spin) > 0.5, c.slip.toFixed(2)); }
  { const c = at(-318, -7.6, 164.5); ok('starts on the ring road', c.fits(), 'height ' + c.y.toFixed(2)); const x = c.x; run(c, 8, { throttle: 0.7 }); ok('drives along it', c.x - x > 60 && Math.abs(c.z - 164.5) < 6, `${(c.x - x).toFixed(0)} m at ${c.kmh.toFixed(0)} km/h`); run(c, 12, { throttle: 0, handbrake: true }); run(c, 6, {}); const p = [c.x, c.y, c.z]; run(c, 1, {}); ok('and stands still', Math.hypot(c.x - p[0], c.y - p[1], c.z - p[2]) < 0.01, `${c.kmh.toFixed(2)} km/h, spin ${c.spin.toFixed(3)}, moved ${Math.hypot(c.x - p[0], c.y - p[1], c.z - p[2]).toFixed(3)}`); }
  { const c = at(344, 0, -24, -0.14); run(c, 6, { throttle: 1 }); ok('the front of the mosque holds', c.x < 390 && c.y > -1.5, 'x ' + c.x.toFixed(1)); }
  { const c = at(-240, 0, 5, 0); c.vx = 60; run(c, 4, { throttle: 1, steer: 0.5 }); ok('walls hold at 216 km/h', !c.bumpers.some((b) => { const [x, z] = c.spot(b.at, 0); Object.assign(b, { x, z, y: c.level(b.at, 0) }); return b.push() > 0.1; }) && c.y > -20, `${c.x.toFixed(0)}, ${c.z.toFixed(0)}`); }
  { const c = at(-318, -7.6, 164.5), b = new Body(world); b.place(c.x - 6, c.y, c.z); for (let i = 0; i < 200; i++) { b.move(DT, { x: 1, z: 0 }); c.shove(b); } ok('people walk into the parked car, not through it', b.x < c.x - 2.2, (c.x - b.x).toFixed(1)); }
  { let found = [], t = 0; for (const p of PLACES.filter((q) => q.walk)) { const c = make(world), t0 = performance.now(), r = c.park(...p.walk, random() * 6); t = Math.max(t, performance.now() - t0); found.push(`${p.id} ${r ? Math.hypot(c.x - p.walk[0], c.z - p.walk[2]).toFixed(0) + ' m' : 'none'}`); } ok('finds room for a car near every place', !found.some((f) => f.endsWith('none')), found.join(', ') + `; at most ${t.toFixed(0)} ms`); }
  { let cars = 0, lost = 0, stuck = [], inside = 0, km = 0, steps = 0, slow = 0, spent = 0, big = 0; const t0 = performance.now();
    while (cars < 80 && performance.now() - t0 < 40000) {
      const x = (random() * 2 - 1) * (cars % 2 ? 480 : 900), z = (random() * 2 - 1) * (cars % 2 ? 170 : 700), y = world.under(x, z, 3); if (y < -100) continue;
      const c = make(world); if (!c.park(x, y, z, random() * 6)) continue; cars++;
      const px = c.x, pz = c.z; let far = 0, steer = 0, back = 0;
      for (let i = 0; i < 1500; i++) { if (i % 50 === 0) steer = (random() * 2 - 1) * (random() < 0.5 ? 1 : 0.2); if (c.kmh < 2 && i % 60 === 59) back = 70; back--; const ox = c.x, oz = c.z, oy = c.y, t = performance.now(); c.move(DT, { throttle: back > 0 ? -1 : 1, steer: back > 0 ? -steer : steer }); const d = performance.now() - t; spent += d; slow = Math.max(slow, d); steps++; const m = Math.hypot(c.x - ox, c.z - oz); if (m > 2.5) big++; km += m / 1000; far = Math.max(far, Math.hypot(c.x - px, c.z - pz)); { const u = world.under(c.x, c.z, c.y + 2); if (c.y < u - 1.3 && c.y > u - 1.9) inside++; } }
      if (c.y < -70) lost++; if (far < 6) stuck.push([px, y, pz].map(Math.round).join());
    }
    ok('nobody falls out of the world', !lost, `${km.toFixed(0)} km by ${cars} cars`); ok('nor through the ground', inside < 5, String(inside)); ok('hardly any jumps', big < 3, `${big} times put back on the road`); ok('few get stuck', stuck.length <= cars * 0.08, `${stuck.length} of ${cars} ${stuck.join('  ')}`); ok('fast enough', spent / steps < 0.6, `${((spent / steps) * 1000).toFixed(0)} µs per picture, ${slow.toFixed(1)} ms at worst`); }
}
console.log(bad ? bad + ' failed' : 'all passed'); process.exit(bad ? 1 : 0);
