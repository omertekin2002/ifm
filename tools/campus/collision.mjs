// Invisible collision for the Roblox world, worked out from the drawn model -> FloorData/*.luau and WallData/*.luau.
//
//   cd web && npm run pack && node ../tools/campus/collision.mjs        (after web/build/convert.py; writes src/Server/WorldBuild)
//   node ../tools/campus/collision.mjs --out DIR                        writes somewhere else, for comparison
//
// Roblox can't use the drawn meshes themselves: it simplifies the collision shape of long meshes until people float or sink. Hand-made
// solids drift from what is drawn. So this walks a visitor over the drawn triangles (the same ones the web page collides with) and
// keeps two things: the floors that can be reached, as tilted tiles, and the outlines of whatever blocks the way, as thin upright boxes.
// Bare terrain needs no tiles: Roblox's own terrain carries people there.
import fs from 'node:fs';
import path from 'node:path';
import { loadWorld } from '../../web/build/world.mjs';
import { PLACES } from '../../web/src/places.js';

const ROOT = new URL('../../', import.meta.url).pathname, OUT = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : ROOT + 'src/Server/WorldBuild';
const STEP = 0.56, HEAD = 1.45, JUMP = 1.95, FLAT = 0.64;                  // metres: climbed without jumping, room for a Roblox character, jump height; slope of a floor
const X0 = -1000, Z0 = -800, NX = 4000, NZ = 3200, C = 0.5, EDGE = 975;    // floor cells
const SUB = 4, F = C / SUB, BLOCK = 64, B = BLOCK * SUB;                   // wall cells (12.5 cm), kept in blocks of 32 m
const t0 = performance.now(), log = (...a) => console.log(((performance.now() - t0) / 1000).toFixed(1) + ' s', ...a);
const solids = (await loadWorld()).solids.filter((s) => !s.name.includes('|garage'));       // that ceiling only exists on the web page
// how exact things are, by distance: the campus, the roads around it, the city beyond
const ZONES = [
  { tol: 0.2, fine: 0.42, least: 2, wide: 16, eps: 2.1, shortest: 2, thin: 0.2 },       // metres off a tile, overhang people step over, smallest tile (0.5 m cells), widest with overhang; walls: straightened by, shortest (12.5 cm cells), thinnest post (m)
  { tol: 0.3, fine: 0.55, least: 4, wide: 16, eps: 3, shortest: 5, thin: 0.2 },
  { tol: 0.42, fine: 0.7, least: 8, wide: 32, eps: 5, shortest: 8, thin: 1 },
];
const zone = (x, z) => ZONES[x > -530 && x < 505 && z > -170 && z < 185 ? 0 : x > -720 && x < 760 && Math.abs(z) < 420 ? 1 : 2];

// ---- 1. every surface over every floor cell
let cap = 1 << 22, n = 0, hc = new Int32Array(cap), hy = new Float32Array(cap), hu = new Uint8Array(cap);
const land = new Float32Array(NX * NZ).fill(-999), T = new Float64Array(9);
const read = (s, t) => { const { array: a, scale: k, offset: o, index } = s; for (let i = 0; i < 3; i++) { const p = index[t + i] * 3; T[i * 3] = a[p] * k[0] + o[0]; T[i * 3 + 1] = a[p + 1] * k[1] + o[1]; T[i * 3 + 2] = a[p + 2] * k[2] + o[2]; } };
function normal() {
  const ex = T[3] - T[0], ey = T[4] - T[1], ez = T[5] - T[2], fx = T[6] - T[0], fy = T[7] - T[1], fz = T[8] - T[2], x = ey * fz - ez * fy, y = ez * fx - ex * fz, z = ex * fy - ey * fx, l = Math.hypot(x, y, z);
  return l < 1e-7 ? null : [x / l, y / l, z / l];
}
for (const s of solids) {
  const ground = s.name.startsWith('Terrain|terrain');
  for (let t = 0; t < s.index.length; t += 3) {
    read(s, t);
    const m = normal();
    if (!m || Math.abs(m[1]) < FLAT) continue;
    const bx = T[3] - T[0], bz = T[5] - T[2], cx = T[6] - T[0], cz = T[8] - T[2], d = bx * cz - cx * bz;
    const i0 = Math.max(0, Math.ceil((Math.min(T[0], T[3], T[6]) - X0) / C - 0.5)), i1 = Math.min(NX - 1, Math.floor((Math.max(T[0], T[3], T[6]) - X0) / C - 0.5)), k0 = Math.max(0, Math.ceil((Math.min(T[2], T[5], T[8]) - Z0) / C - 0.5)), k1 = Math.min(NZ - 1, Math.floor((Math.max(T[2], T[5], T[8]) - Z0) / C - 0.5));
    for (let k = k0; k <= k1; k++) for (let i = i0; i <= i1; i++) {
      const px = X0 + (i + 0.5) * C - T[0], pz = Z0 + (k + 0.5) * C - T[2], u = (px * cz - cx * pz) / d, v = (bx * pz - px * bz) / d;
      if (u < -1e-5 || v < -1e-5 || u + v > 1.00001) continue;
      const y = T[1] + u * (T[4] - T[1]) + v * (T[7] - T[1]);
      if (ground) { land[k * NX + i] = y; continue; }
      if (n === cap) { cap *= 2; for (const [a, set] of [[hc, (q) => { hc = q; }], [hy, (q) => { hy = q; }], [hu, (q) => { hu = q; }]]) { const q = new a.constructor(cap); q.set(a); set(q); } }
      hc[n] = k * NX + i; hy[n] = y; hu[n++] = m[1] > 0 ? 1 : 0;
    }
  }
}
log(n, 'surface hits');

// ---- 2. floors: upward faces with room for the head above. A cell may have several (plaza, garage below, bridges)
let start = new Uint32Array(NX * NZ + 1);
for (let i = 0; i < n; i++) start[hc[i] + 1]++;
for (let i = 0; i < NX * NZ; i++) start[i + 1] += start[i];
let order = new Uint32Array(n), fill = start.slice(0, -1);
for (let i = 0; i < n; i++) order[fill[hc[i]]++] = i;
const first = new Uint32Array(NX * NZ + 1);
let fcap = NX * NZ * 1.6 | 0, floors = 0, fy = new Float32Array(fcap), fc = new Int32Array(fcap), bare = new Uint8Array(fcap), lid = new Uint8Array(NX * NZ);
for (let c = 0; c < NX * NZ; c++) {
  first[c] = floors;
  const H = [];
  for (let j = start[c]; j < start[c + 1]; j++) H.push([hy[order[j]], hu[order[j]], 0]);
  if (land[c] > -900) H.push([land[c], 1, 1]);
  H.sort((a, b) => a[0] - b[0]);
  for (let j = 0; j < H.length; j++) {
    if (!H[j][1]) continue;
    // a thin layer just above (paint, joints, carpets of paving) belongs to the same floor
    let q = j; while (q + 1 < H.length && H[q + 1][0] - H[j][0] < 0.12) q++;
    let top = j; for (let r = j; r <= q; r++) if (H[r][1]) top = r;
    if (q + 1 < H.length && H[q + 1][0] < H[top][0] + HEAD) { j = q; continue; }
    // terrain with the back of a floor above it lies buried under paving: not a place to be, even if a seam between two slabs leads there
    if (H[top][2] && q + 1 < H.length && H[q + 1][1] && H[q + 1][0] < H[top][0] + 12) { j = q; continue; }
    if (floors === fcap) { fcap = fcap * 1.3 | 0; let a = new Float32Array(fcap); a.set(fy); fy = a; a = new Int32Array(fcap); a.set(fc); fc = a; a = new Uint8Array(fcap); a.set(bare); bare = a; }
    // the hollow space under the plaza: what is overhead is the back of a floor, which isn't drawn from below.
    // (Elsewhere the ground lies buried 3 m under all paving, see terrain_cap.py: nobody gets there)
    if (H[top][0] < -2.5 && q + 1 < H.length && H[q + 1][1] && H[q + 1][0] < 2 && H[q + 1][0] > H[top][0] + 3.8) lid[c] |= 1 << Math.min(7, floors - first[c]);
    fy[floors] = H[top][0]; fc[floors] = c; bare[floors++] = H[top][2]; j = q;
  }
}
first[NX * NZ] = floors;
hc = hy = hu = start = order = fill = null;
log(floors, 'places to stand');

// closed: under a lid that goes on for at least 1.5 m around, so that kerbs and thin slabs don't count
const shutOff = new Uint8Array(floors);
for (let f = 0, count = 0; f < floors; f++) { const cell = fc[f], o = f - first[cell]; if (o > 7 || !(lid[cell] >> o & 1)) continue; let v = 0; for (const e of [3, -3, 3 * NX, -3 * NX]) if (lid[cell + e]) v++; if (v === 4) { shutOff[f] = 1; count++; } }
log(shutOff.reduce((a, b) => a + b, 0) / 4, 'm2 under the plaza closed');

// flood over floors; `pass` says whether the way from one floor to the next is free
const seeds = [];
for (const p of PLACES.filter((q) => q.walk)) { const [x, y, z] = p.walk, c = Math.floor((z - Z0) / C) * NX + Math.floor((x - X0) / C); let best = -1; for (let f = first[c]; f < first[c + 1]; f++) if (best < 0 || Math.abs(fy[f] - y) < Math.abs(fy[best] - y)) best = f; if (best >= 0) seeds.push(best); }
function flood(pass) {
  const seen = new Uint8Array(floors), queue = new Uint32Array(floors);
  let a = 0, b = 0;
  for (const s of seeds) if (!seen[s]) { seen[s] = 1; queue[b++] = s; }
  while (a < b) {
    const f = queue[a++], c = fc[f], i = c % NX, k = (c - i) / NX;
    for (let d = 0; d < 4; d++) {
      const i1 = i + (d === 0) - (d === 1), k1 = k + (d === 2) - (d === 3);
      if (Math.abs(X0 + (i1 + 0.5) * C) > EDGE || Math.abs(Z0 + (k1 + 0.5) * C) > EDGE - 200) continue;
      const c1 = k1 * NX + i1;
      // whoever steps over an edge lands on the highest floor below, or climbs one that a jump reaches
      let under = -1;
      for (let g = first[c1]; g < first[c1 + 1]; g++) { const dy = fy[g] - fy[f]; if (dy > JUMP) break; if (dy > STEP) { if (!seen[g] && !shutOff[g] && pass(f, g, i, k, d)) { seen[g] = 1; queue[b++] = g; } } else under = g; }
      if (under >= 0 && !seen[under] && !shutOff[under] && pass(f, under, i, k, d)) { seen[under] = 1; queue[b++] = under; }
    }
  }
  return seen;
}
const near = flood(() => true);
log(near.reduce((a, b) => a + b, 0), 'near enough to matter');

// ---- 3. what stands in the way: outlines of steep faces between step and head height, in 12.5 cm cells, one layer per floor of a cell
const layerOf = (f) => Math.min(3, f - first[fc[f]]), blocks = [], made = new Uint8Array(4 * 64 * 128);
// Walls are thin lines, so only the 2 m squares (16 x 16 cells) that hold one take memory: `square` finds them, `store` keeps them 1024 at a time.
// Per cell, in centimetres: top of the obstacle, floor it stands on, bottom and top of what hangs over it
const Q = 16, QX = (NX * SUB) / Q, QZ = (NZ * SUB) / Q, FRESH = 1024 * Q * Q * 4, square = new Int32Array(4 * QX * QZ).fill(-1), store = [];
let squares = 0;
function addSquare(at) {
  if (squares % 1024 === 0) { const a = new Int16Array(FRESH); for (let i = 0; i < FRESH; i += 4) { a[i] = a[i + 3] = -32000; a[i + 1] = a[i + 2] = 32000; } store.push(a); }
  return (square[at] = squares++);
}
// Top of an obstacle. One that something hangs over too closely to be jumped (the next panel of a wall) counts up to the top of that
const height = (q, i) => { if (q[i] === -32000) return -999; const t = q[i] / 100; return q[i + 2] / 100 < t + HEAD ? Math.max(t, q[i + 3] / 100) : t; };
function topAt(l, a, b) {
  if (a < 0 || b < 0 || a >= NX * SUB || b >= NZ * SUB) return -999;
  const n = square[(l * QZ + (b >> 4)) * QX + (a >> 4)];
  return n < 0 ? -999 : height(store[n >> 10], ((((n & 1023) << 4) | (b & 15)) << 4 | (a & 15)) << 2);
}
// Lowest and highest floor that matters in the 3 x 3 cells around a cell: most of a facade is far above both and is dismissed at once
const under = new Float32Array(NX * NZ).fill(1e9), above = new Float32Array(NX * NZ).fill(-1e9);
for (let f = 0; f < floors; f++) { if (!near[f]) continue; for (let k = -1; k <= 1; k++) for (let i = -1; i <= 1; i++) { const c = fc[f] + k * NX + i; if (fy[f] < under[c]) under[c] = fy[f]; if (fy[f] > above[c]) above[c] = fy[f]; } }
function mark(x, z, lo, hi) {
  const a = Math.floor((x - X0) / F), b = Math.floor((z - Z0) / F), ci = Math.floor(a / SUB), ck = Math.floor(b / SUB);
  if (ci < 2 || ck < 2 || ci >= NX - 2 || ck >= NZ - 2) return;
  const here = ck * NX + ci; if (lo > above[here] + JUMP + HEAD || hi < under[here] + STEP) return;
  for (let k = ck - 1; k <= ck + 1; k++) for (let i = ci - 1; i <= ci + 1; i++) { const c = k * NX + i; for (let f = first[c]; f < first[c + 1]; f++) {
    if (!near[f] || lo > fy[f] + JUMP + HEAD || hi < fy[f] + STEP) continue;
    const l = layerOf(f), key = (l * 64 + (b >> 8)) * 128 + (a >> 8), s = (l * QZ + (b >> 4)) * QX + (a >> 4);
    if (!made[key]) { made[key] = 1; blocks.push({ l, bi: a >> 8, bk: b >> 8 }); }
    let n = square[s]; if (n < 0) n = addSquare(s);
    const q = store[n >> 10], at = ((((n & 1023) << 4) | (b & 15)) << 4 | (a & 15)) << 2;
    if (lo > fy[f] + HEAD) { q[at + 2] = Math.min(q[at + 2], lo * 100); q[at + 3] = Math.max(q[at + 3], hi * 100); continue; }
    q[at + 1] = Math.min(q[at + 1], fy[f] * 100);
    q[at] = Math.max(q[at], hi * 100);
  } }
}
for (const s of solids) {
  if (s.name.startsWith('Terrain|terrain')) continue;
  for (let t = 0; t < s.index.length; t += 3) {
    read(s, t);
    const m = normal();
    if (!m || Math.abs(m[1]) >= FLAT) continue;
    // height bands of the face, so that a tall wall with a slope is followed at foot level
    const y0 = Math.min(T[1], T[4], T[7]), y1 = Math.max(T[1], T[4], T[7]), w = Math.max(Math.hypot(T[3] - T[0], T[5] - T[2]), Math.hypot(T[6] - T[3], T[8] - T[5]), Math.hypot(T[0] - T[6], T[2] - T[8]));
    const u = Math.max(1, Math.ceil(w / (F * 0.8))), v = Math.abs(m[1]) < 0.05 ? 1 : Math.max(1, Math.ceil((y1 - y0) / 0.5));
    if (v === 1) {
      // upright: samples along its three edges cover its line on the ground; the height range at each sample comes from the edges
      let p = 0; for (let i = 1; i < 3; i++) if (Math.hypot(T[(i * 3 + 3) % 9] - T[i * 3], T[(i * 3 + 5) % 9] - T[i * 3 + 2]) > Math.hypot(T[(p * 3 + 3) % 9] - T[p * 3], T[(p * 3 + 5) % 9] - T[p * 3 + 2])) p = i;
      const q = (p + 1) % 3, r = (p + 2) % 3, ax = T[p * 3], ay = T[p * 3 + 1], az = T[p * 3 + 2], dx = T[q * 3] - ax, dy = T[q * 3 + 1] - ay, dz = T[q * 3 + 2] - az, l = dx * dx + dz * dz, tr = l < 1e-9 ? 0 : ((T[r * 3] - ax) * dx + (T[r * 3 + 2] - az) * dz) / l, ry = T[r * 3 + 1];
      for (let i = 0; i <= u; i++) { const e = i / u, line = ay + dy * e, other = e <= tr ? (tr < 1e-6 ? ry : ay + (ry - ay) * (e / tr)) : tr > 1 - 1e-6 ? ry : ry + (ay + dy - ry) * ((e - tr) / (1 - tr)); mark(ax + dx * e, az + dz * e, Math.min(line, other), l < 1e-9 ? y1 : Math.max(line, other)); }
    } else for (let i = 0; i <= u; i++) for (let j = 0; j <= u - i; j++) { const a = i / u, b = j / u, g = 1 - a - b, y = T[1] * a + T[4] * b + T[7] * g; mark(T[0] * a + T[3] * b + T[6] * g, T[2] * a + T[5] * b + T[8] * g, y - 0.35, y + 0.35); }
  }
}
log(blocks.length, 'wall blocks,', squares, 'squares');

// ---- 4. where people really get to
for (let f = 0; f < floors; f++) if (shutOff[f]) { const e = fc[f], i = e % NX, k = (e - i) / NX; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (let q = e + b * NX + a, g = first[q]; g < first[q + 1]; g++) if (!shutOff[g] && near[g] && Math.abs(fy[g] - fy[f]) < 1.2) for (let s = 0; s < SUB; s++) mark(X0 + (i + 0.5 + a * 0.3 + (b ? (s + 0.5) / SUB - 0.5 : 0)) * C, Z0 + (k + 0.5 + b * 0.3 + (a ? (s + 0.5) / SUB - 0.5 : 0)) * C, fy[g], fy[g] + 3); }
const SIDE = [[1, 0], [-1, 0], [0, 1], [0, -1]];
const reached = flood((f, g, i, k, d) => {
  const l = layerOf(f), m = layerOf(g), [sx, sz] = SIDE[d], a0 = i * SUB + 2, b0 = k * SUB + 2, hop = Math.max(fy[f], fy[g]) + JUMP;
  for (let s = 0; s <= SUB; s++) for (let w = -1; w <= 1; w++) { const a = a0 + sx * s + (sz ? w : 0), b = b0 + sz * s + (sx ? w : 0); if (topAt(s < 3 ? l : m, a, b) > hop) return false; }
  return true;
});
log(reached.reduce((a, b) => a + b, 0), 'reached on foot');
if (process.env.MAP) {                                                    // MAP=x0,x1,z0,z1,FILE.ppm: what was reached, for a look
  const [a, b, c, d, file] = process.env.MAP.split(','), i0 = (a - X0) / C, i1 = (b - X0) / C, k0 = (c - Z0) / C, k1 = (d - Z0) / C, w = (i1 - i0) * SUB, h = (k1 - k0) * SUB, px = Buffer.alloc(w * h * 3);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const c0 = (k0 + (y >> 2)) * NX + i0 + (x >> 2); let col = [40, 40, 46]; for (let f = first[c0]; f < first[c0 + 1]; f++) if (near[f]) col = reached[f] ? (bare[f] ? [70, 110, 60] : [120, 170, 130]) : shutOff[f] ? [90, 60, 110] : [150, 120, 60]; for (let l = 0; l < 4; l++) { const t = topAt(l, i0 * SUB + x, k0 * SUB + y); if (t > -900) col = [230, 60, 40]; } px.set(col, (y * w + x) * 3); }
  fs.writeFileSync(file, Buffer.concat([Buffer.from(`P6 ${w} ${h} 255\n`), px]));
  if (process.env.MAP_ONLY) process.exit(0);
}
// floors go on a little under walls and past edges, so that nobody finds a gap
const kept = reached.slice();
{
  // only floors that aren't reached themselves but have a reached cell within 5 cells need a search, and it ends at the first match
  const N = NX * NZ, on = new Uint8Array(N), row = new Uint8Array(N), close = new Uint8Array(N);
  for (let f = 0; f < floors; f++) if (reached[f]) on[fc[f]] = 1;
  for (let c = 0; c < N; c++) if (on[c]) for (let e = Math.max(0, c - 5); e <= c + 5 && e < N; e++) row[e] = 1;
  for (let c = 0; c < N; c++) if (row[c]) for (let k = -5; k <= 5; k++) { const e = c + k * NX; if (e >= 0 && e < N) close[e] = 1; }
  const beside = (g) => { for (let k = -5; k <= 5; k++) for (let i = -5; i <= 5; i++) { const e = fc[g] + k * NX + i; if (e < 0 || e >= N || !on[e]) continue; for (let f = first[e]; f < first[e + 1]; f++) if (reached[f] && Math.abs(fy[g] - fy[f]) < 0.6) return 1; } return 0; };
  for (let g = 0; g < floors; g++) if (!reached[g] && close[fc[g]]) kept[g] = beside(g);
}

// ---- 5. walls: outlines of the blocked cells next to reached floor, straightened, as upright boxes
const walls = [], slits = [], pad = 6, S = B + pad * 2, DISC = [];
for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) if (x * x + y * y < 6) DISC.push(y * S + x);
// The reached floor in front of a wall: near the height the wall was marked from, or else on the same layer and lower than its top. (The
// ground inside a building may lie metres below the paving outside; a wall between the two stands on both.)
function openAt(foot, a, b, l, top) {
  const i = Math.floor(a / SUB), k = Math.floor(b / SUB), c = k * NX + i; if (i < 0 || k < 0 || i >= NX || k >= NZ) return null;
  let best = null, same = null;
  for (let f = first[c]; f < first[c + 1]; f++) { if (!reached[f]) continue; const d = Math.abs(fy[f] - foot); if (d < 1.3 && (best === null || d < Math.abs(fy[best] - foot))) best = f; if (layerOf(f) === l && top > fy[f] + STEP) same = f; }
  return best ?? same;
}
for (const q of blocks) {
  const m = new Uint8Array(S * S), tops = new Float32Array(S * S).fill(-999), feet = new Float32Array(S * S).fill(999), A = q.bi * B - pad, D = q.bk * B - pad;
  let any = false;
  for (let k = Math.max(0, D >> 4), k1 = Math.min(QZ - 1, (D + S - 1) >> 4); k <= k1; k++) for (let i = Math.max(0, A >> 4), i1 = Math.min(QX - 1, (A + S - 1) >> 4); i <= i1; i++) {
    const n = square[(q.l * QZ + k) * QX + i]; if (n < 0) continue;
    const cells = store[n >> 10], from = (n & 1023) << 10;
    for (let e = 0; e < Q * Q; e++) { const a = i * Q + (e & 15) - A, b = k * Q + (e >> 4) - D; if (a < 0 || b < 0 || a >= S || b >= S) continue; const h = height(cells, from + e * 4); if (h > -900) { m[b * S + a] = 1; tops[b * S + a] = h; feet[b * S + a] = cells[from + e * 4 + 1] / 100; any = true; } }
  }
  if (!any) continue;
  // close gaps nobody fits through (balusters, louvres): grow by 2 cells, shrink again
  const close = (m) => {
    const grown = new Uint8Array(S * S), shut = new Uint8Array(S * S);
    for (let b = 2; b < S - 2; b++) for (let a = 2; a < S - 2; a++) if (m[b * S + a]) for (const o of DISC) grown[b * S + a + o] = 1;
    for (let b = 4; b < S - 4; b++) for (let a = 4; a < S - 4; a++) { const at = b * S + a; if (m[at]) { shut[at] = 1; continue; } if (!grown[at]) continue; let v = 1; for (const o of DISC) if (!grown[at + o]) { v = 0; break; } shut[at] = v; }
    return shut;
  };
  const shut = close(m);
  // a slit between two low obstacles, too narrow for anybody: its floor comes up level with the lower of the two
  for (let k = 0; k < BLOCK; k++) for (let i = 0; i < BLOCK; i++) {
    let gap = 0, all = true, h = 999; for (let b = 0; b < SUB && all; b++) for (let a = 0; a < SUB; a++) { const at = (pad + k * SUB + b) * S + pad + i * SUB + a; if (!shut[at]) { all = false; break; } if (!m[at]) gap++; }
    if (!all || gap < 2) continue;
    for (let b = -3; b < SUB + 3; b++) for (let a = -3; a < SUB + 3; a++) { const t = tops[(pad + k * SUB + b) * S + pad + i * SUB + a]; if (t > -900) h = Math.min(h, t); }
    const c = (q.bk * BLOCK + k) * NX + q.bi * BLOCK + i; for (let f = first[c]; f < first[c + 1]; f++) if (layerOf(f) === q.l && reached[f] && h > fy[f] + STEP && h < fy[f] + JUMP) slits.push([f, h]);
  }
  follow(shut, null);
  // Something low that stands against something tall (a bench at a wall) is one shape with it, but people can climb it and must then meet the
  // tall part: the outline of the tall cells, as far as low ones hide it.
  const tall = new Uint8Array(S * S); let low = false, high = false;
  for (let at = 0; at < S * S; at++) if (m[at]) { if (tops[at] > feet[at] + JUMP) { tall[at] = 1; high = true; } else low = true; }
  if (low && high) follow(close(tall), shut);
  // directed edges with the blocked cell on their left; followed to loops, cut at the block border. behind: only edges facing these cells
  function follow(shut, behind) {
    const next = new Map(), W = S + 1, put = (p, r) => { if (!next.has(p)) next.set(p, []); next.get(p).push(r); }, free = (at) => !shut[at] && (!behind || behind[at]);
    for (let b = pad; b < S - pad; b++) for (let a = pad; a < S - pad; a++) { if (!shut[b * S + a]) continue; const at = b * W + a;
      if (free((b - 1) * S + a)) put(at + 1, at); if (free((b + 1) * S + a)) put(at + W, at + W + 1); if (free(b * S + a - 1)) put(at, at + W); if (free(b * S + a + 1)) put(at + W + 1, at + 1); }
    const starts = [...next.keys()], into = new Map(); for (const L of next.values()) for (const r of L) into.set(r, (into.get(r) ?? 0) + 1);
    starts.sort((p, r) => (into.get(p) ?? 0) - (into.get(r) ?? 0));            // open chains (cut by the border) from their beginning
    for (const s0 of starts) while (next.get(s0)?.length) {
      const L = [s0]; let p = s0, dir = 0;
      while (next.get(p)?.length) { const N = next.get(p); let j = 0; if (N.length > 1 && dir) j = Math.max(0, N.findIndex((r) => r - p !== dir)); const r = N.splice(j, 1)[0]; dir = r - p; p = r; L.push(p); if (p === s0) break; }
      if (behind && L.length < 5) continue;
      outline(L.map((v) => [v % W, Math.floor(v / W)]), feet, A, D, shut, tops, q.l);
    }
  }
}
function straighten(P, eps) {
  const keep = new Uint8Array(P.length); keep[0] = keep[P.length - 1] = 1; const todo = [[0, P.length - 1]];
  if (P.length > 4 && P[0][0] === P[P.length - 1][0] && P[0][1] === P[P.length - 1][1]) { let far = 0, at = 0; P.forEach((p, i) => { const d = Math.hypot(p[0] - P[0][0], p[1] - P[0][1]); if (d > far) { far = d; at = i; } }); keep[at] = 1; todo[0] = [0, at]; todo.push([at, P.length - 1]); }
  while (todo.length) { const [a, b] = todo.pop(), dx = P[b][0] - P[a][0], dz = P[b][1] - P[a][1], l = Math.hypot(dx, dz) || 1; let far = eps, at = -1; for (let i = a + 1; i < b; i++) { const d = Math.abs((P[i][0] - P[a][0]) * dz - (P[i][1] - P[a][1]) * dx) / l; if (d > far) { far = d; at = i; } } if (at >= 0) { keep[at] = 1; todo.push([a, at], [at, b]); } }
  return P.filter((_, i) => keep[i]);
}
function outline(P, feet, A, D, shut, tops, l) {
  const topNear = (x, z) => { let v = -999; for (let k = -2; k <= 2; k++) for (let i = -2; i <= 2; i++) v = Math.max(v, tops[(Math.floor(z) + k) * S + Math.floor(x) + i] ?? -999); return v; };
  const footAt = (x, z) => { let v = 999; for (let k = -2; k <= 2; k++) for (let i = -2; i <= 2; i++) v = Math.min(v, feet[(Math.floor(z) + k) * S + Math.floor(x) + i] ?? 999); return v; };
  // posts, bollards, bins, planters: one box around the whole thing
  if (P[0][0] === P[P.length - 1][0] && P[0][1] === P[P.length - 1][1]) {
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9, area = 0; P.forEach(([x, z], i) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); if (i) area += P[i - 1][0] * z - x * P[i - 1][1]; });
    if (Math.max(x1 - x0, z1 - z0) * F < zone(X0 + A * F, Z0 + D * F).thin) return;
    // (a hole, area > 0, is a spot with obstacles all around: it gets walls below if people can jump into it)
    if (area <= 0 && Math.max(x1 - x0, z1 - z0) * F < 2.4) {
      let best = null; for (let a = 0; a < 90; a += 7.5) { const ux = Math.cos(a * Math.PI / 180), uz = Math.sin(a * Math.PI / 180); let p0 = 1e9, p1 = -1e9, q0 = 1e9, q1 = -1e9; for (const [x, z] of P) { const p = x * ux + z * uz, q = z * ux - x * uz; p0 = Math.min(p0, p); p1 = Math.max(p1, p); q0 = Math.min(q0, q); q1 = Math.max(q1, q); } const size = (p1 - p0) * (q1 - q0); if (!best || size < best.size - 0.5) best = { size, ux, uz, p0, p1, q0, q1 }; }
      if (Math.abs(area) / 2 > best.size * 0.45 || best.size < 60) {
        let y0 = Infinity, top = -999; for (const [x, z] of P) { for (const [i, k] of SIDE) { const f = openAt(footAt(x, z), A + x + i * 3, D + z + k * 3, l, topNear(x, z)); if (f !== null) y0 = Math.min(y0, fy[f]); } }
        for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) top = Math.max(top, tops[z * S + x]);
        const { ux, uz, p0, p1, q0, q1 } = best, p = (p0 + p1) / 2, q = (q0 + q1) / 2;
        if (y0 < Infinity && top > y0 + STEP) walls.push({ x: X0 + (A + p * ux - q * uz) * F, z: Z0 + (D + p * uz + q * ux) * F, len: (p1 - p0) * F, thick: Math.max(0.12, (q1 - q0) * F), y0: y0 - 0.3, y1: Math.min(top, y0 + 14), ux, uz });
        return;
      }
    }
  }
  const { eps, shortest } = zone(X0 + (A + B / 2) * F, Z0 + (D + B / 2) * F), Q = straighten(P, eps);
  for (let j = 1; j < Q.length; j++) {
    const [ax, az] = Q[j - 1], [bx, bz] = Q[j], len = Math.hypot(bx - ax, bz - az); if (len < shortest) continue;
    const ux = (bx - ax) / len, uz = (bz - az) / len, nx = -uz, nz = ux;            // n points out of the blocked cells
    let open = 0, y0 = Infinity, floor = -Infinity; const H = [];
    for (let s = 0.5; s < len; s += 1) {
      const x = ax + ux * s, z = az + uz * s; let f = null; for (const o of [2, 4]) f ??= openAt(footAt(x - nx * 0.5, z - nz * 0.5), A + x + nx * o, D + z + nz * o, l, topNear(x - nx * 0.5, z - nz * 0.5));
      if (f !== null) { open++; y0 = Math.min(y0, fy[f]); floor = Math.max(floor, fy[f]); }
      let h = -999; for (let o = 0.5; o < 4; o++) h = Math.max(h, tops[Math.floor(z - nz * o) * S + Math.floor(x - nx * o)] ?? -999); if (h > -900) H.push(h);
    }
    if (!open || !H.length) continue;
    H.sort((a, b) => a - b); let top = H[Math.floor(H.length * 0.7)];
    if (top < y0 + STEP) continue;
    if (top > floor + 4) top = Math.min(top, floor + 14);                            // high enough to keep the camera out, too
    const thick = 0.24, m = ((ax + bx) / 2) * F, k = ((az + bz) / 2) * F;
    walls.push({ x: X0 + A * F + m - nx * (thick / 2), z: Z0 + D * F + k - nz * (thick / 2), len: len * F + 0.06, y0: y0 - 0.3, y1: top, ux, uz, thick });
  }
}
log(walls.length, 'wall boxes,', walls.filter((w) => w.y1 - w.y0 < 2.3).length, 'of them low');

for (const [f, h] of slits) fy[f] = h;
log(slits.length, 'cells of narrow slits filled');
// A cell counts as floor by its centre, so along slanting walls the floor would end short of the wall and people would drop through the
// slit. It therefore goes on for one more cell, unless that cell has floor of its own or lies past an open edge.
const more = new Map(), real = floors;
for (let f = 0; f < real; f++) { if (!kept[f] || bare[f]) continue; const c = fc[f], i = c % NX, k = (c - i) / NX, h = fy[f], l = layerOf(f);
  for (let z = -1; z <= 1; z++) for (let x = -1; x <= 1; x++) { const e = c + z * NX + x; if (e === c || i < 2 || i > NX - 3 || k < 2 || k > NZ - 3) continue;
    let own = false, deep = false; for (let g = first[e]; g < first[e + 1]; g++) { if (fy[g] > h - 0.6 && fy[g] < h + STEP && (kept[g] || bare[g])) own = true; else if (reached[g] && fy[g] <= h - 0.6) deep = true; }
    if (own || more.get(e)?.some((g) => fy[g] > h - 0.25 && fy[g] < h + 0.4)) continue;
    if (deep) { let wall = false; for (let b = 0; b < SUB && !wall; b++) for (let a = 0; a < SUB; a++) if (topAt(l, (i + x) * SUB + a, (k + z) * SUB + b) > h + STEP) { wall = true; break; } if (!wall) continue; }
    if (floors === fcap) { fcap = fcap * 1.2 | 0; let a = new Float32Array(fcap); a.set(fy); fy = a; a = new Int32Array(fcap); a.set(fc); fc = a; a = new Uint8Array(fcap); a.set(bare); bare = a; }
    fy[floors] = h; fc[floors] = e; bare[floors] = 0; if (!more.has(e)) more.set(e, []); more.get(e).push(floors++); } }
log(floors - real, 'cells added under walls');

// ---- 6. floor tiles: large where the ground is flat, small where it bends
const tiles = [];
function tile(l, i0, k0, size, Z) {
  const { tol, fine, least, wide } = Z;
  const P = [];
  let min = size, max = -1, zmin = size, zmax = -1;
  for (let k = 0; k < size; k++) for (let i = 0; i < size; i++) { const v = grid[l][(k0 + k) * G + i0 + i]; if (v > -900) { P.push([i + 0.5, k + 0.5, v]); min = Math.min(min, i); max = Math.max(max, i); zmin = Math.min(zmin, k); zmax = Math.max(zmax, k); } }
  if (!P.length) return;
  let sx = 0, sz = 0, h = 0;
  if (P.length > 2) { let a = 0, b = 0, c = 0, d = 0, e = 0, mx = 0, mz = 0, my = 0; for (const [x, z, y] of P) { mx += x; mz += z; my += y; } mx /= P.length; mz /= P.length; my /= P.length; for (const [x, z, y] of P) { const u = x - mx, v = z - mz, w = y - my; a += u * u; b += u * v; c += v * v; d += u * w; e += v * w; } const q = a * c - b * b; if (q > 1e-6) { sx = (d * c - e * b) / q; sz = (e * a - d * b) / q; } else if (a > 1e-6) sx = d / a; else if (c > 1e-6) sz = e / c; h = my - sx * mx - sz * mz; }
  else h = P.reduce((q, p) => q + p[2], 0) / P.length;
  let worst = 0; for (const [x, z, y] of P) worst = Math.max(worst, Math.abs(h + sx * x + sz * z - y));
  // a tile may stick out over lower ground by a height that people step over without noticing, but not over a drop
  let over = 0, drop = 0;
  if (P.length < (max - min + 1) * (zmax - zmin + 1)) for (let k = zmin; k <= zmax; k++) for (let i = min; i <= max; i++) { const at = (k0 + k) * G + i0 + i; if (grid[l][at] > -900) continue; const gap = h + sx * (i + 0.5) + sz * (k + 0.5) - low[at]; if (gap > 0.2) over++; if (gap > fine) drop++; }
  if (size > 1 && (worst > (size > least ? tol : tol * 2) || drop > (size > least ? 0 : size * size * 0.3) || over && size > wide || over > size * size * 0.5 || Math.max(Math.abs(sx), Math.abs(sz)) > 0.45)) { const q = size / 2; for (const [a, b] of [[0, 0], [q, 0], [0, q], [q, q]]) tile(l, i0 + a, k0 + b, q, Z); return; }
  if (Math.max(Math.abs(sx), Math.abs(sz)) > 0.45) { sx = sz = 0; h = Math.max(...P.map((p) => p[2])); }
  const cx = (min + max + 1) / 2, cz = (zmin + zmax + 1) / 2;
  tiles.push([X0 + (gi + i0 + cx) * C, h + sx * cx + sz * cz, Z0 + (gk + k0 + cz) * C, (max - min + 1) * C + 0.08, (zmax - zmin + 1) * C + 0.08, sx / C, sz / C]);
}
const G = 64;
let grid, low, gi, gk;
for (gk = 0; gk < NZ; gk += G) for (gi = 0; gi < NX; gi += G) {
  const skip = ZONES.indexOf(zone(X0 + (gi + 32) * C, Z0 + (gk + 32) * C)) === 2 ? 0.3 : -99;         // far streets lying on the terrain need no tiles
  // split the floors of this square into sheets that hang together, so that a kerb or a flower bed doesn't cut a lawn into strips
  const list = []; for (let k = 0; k < G; k++) for (let i = 0; i < G; i++) { const c = (gk + k) * NX + gi + i; for (let f = first[c]; f < first[c + 1]; f++) if (kept[f] && !bare[f] && fy[f] - land[c] > skip) list.push(f); for (const f of more.get(c) ?? []) if (fy[f] - land[c] > skip) list.push(f); }
  if (!list.length) continue;
  low = new Float32Array(G * G).fill(999); for (let k = 0; k < G; k++) for (let i = 0; i < G; i++) { const c = (gk + k) * NX + gi + i; for (let f = first[c]; f < first[c + 1]; f++) if (reached[f]) { low[k * G + i] = fy[f]; break; } }
  const left = new Set(list), Z = zone(X0 + (gi + 32) * C, Z0 + (gk + 32) * C);
  while (left.size) {
    const sheet = new Float32Array(G * G).fill(-999), f0 = left.values().next().value, todo = [f0]; left.delete(f0);
    const spot = (f) => { const c = fc[f], i = c % NX; return ((c - i) / NX - gk) * G + i - gi; }; sheet[spot(f0)] = fy[f0];
    while (todo.length) { const f = todo.pop(), at = spot(f), i = at % G, k = (at - i) / G; for (const [x, z] of SIDE) { const i1 = i + x, k1 = k + z; if (i1 < 0 || k1 < 0 || i1 >= G || k1 >= G || sheet[k1 * G + i1] > -900) continue; const c = (gk + k1) * NX + gi + i1; const take = (g) => { if (!left.has(g) || Math.abs(fy[g] - fy[f]) >= 0.4) return false; left.delete(g); sheet[k1 * G + i1] = fy[g]; todo.push(g); return true; }; let done = false; for (let g = first[c]; g < first[c + 1] && !done; g++) done = take(g); if (!done) more.get(c)?.some(take); } }
    grid = [sheet];
    tile(0, 0, 0, G, Z);
  }
}
// tiles of one height that share a whole edge become one
function join(axis) {
  const [p, w] = axis ? [2, 4] : [0, 3], [o, v] = axis ? [0, 3] : [2, 4], key = (t) => [t[o].toFixed(2), t[v].toFixed(2), t[1].toFixed(2)].join(), groups = new Map(), out = [];
  for (const t of tiles) { if (t[5] || t[6]) { out.push(t); continue; } const q = key(t); if (!groups.has(q)) groups.set(q, []); groups.get(q).push(t); }
  for (const g of groups.values()) { g.sort((a, b) => a[p] - b[p]); let a = g[0]; for (const b of g.slice(1)) { if (Math.abs(a[p] + a[w] / 2 - 0.08 - (b[p] - b[w] / 2)) < 0.02) { const l = a[p] - a[w] / 2, r = b[p] + b[w] / 2; a = [...a]; a[p] = (l + r) / 2; a[w] = r - l; } else { out.push(a); a = b; } } out.push(a); }
  tiles.length = 0; for (const t of out) tiles.push(t);
}
const before = tiles.length; for (let i = 0; i < 2; i++) { join(0); join(1); }
log(before, 'floor tiles, joined to', tiles.length);

// ---- 7. files: numbers in centimetres (slopes and directions in thousandths), one string per module, below Roblox's 200,000 characters
function write(dir, note, rows) {
  const d = path.join(OUT, dir); fs.mkdirSync(d, { recursive: true });
  for (const f of fs.readdirSync(d)) if (/^Part\d+\.luau$/.test(f)) fs.rmSync(path.join(d, f));
  let text = '', part = 1; const flush = () => { if (text) fs.writeFileSync(path.join(d, `Part${part++}.luau`), `-- Generated by tools/campus/collision.mjs. Do not edit by hand.\n-- ${note}\nreturn "${text.trim()}"\n`); text = ''; };
  for (const r of rows) { const s = r.join(',') + ' '; if (text.length + s.length > 185000) flush(); text += s; }
  flush(); return part - 1;
}
for (const w of walls) w.thick ??= 0.24;
const c = (v) => Math.round(v * 100), k = (v) => Math.round(v * 1000);
const a = write('FloorData', 'x, y, z, width, depth in centimetres, slopes along X and Z in thousandths; tiles separated by spaces', tiles.map((t) => [c(t[0]), c(t[1]), c(t[2]), c(t[3]), c(t[4]), k(t[5]), k(t[6])]));
const b = write('WallData', 'x, z, length, thickness, bottom, top in centimetres, direction in thousandths; boxes separated by spaces', walls.map((w) => [c(w.x), c(w.z), c(w.len), c(w.thick), c(w.y0), c(w.y1), k(w.ux), k(w.uz)]));
log('wrote', a, '+', b, 'modules;', Math.round(process.memoryUsage().rss / 1e6), 'MB');
