// The visitor's body: gravity, floors, steps and walls, tested against the very triangles that are drawn, so that nothing
// invisible is in the way and nothing visible can be walked through. No three.js in here: build/walk.test.mjs runs it in Node.
export const HEIGHT = 1.78, EYE = 1.64, RADIUS = 0.3, STEP = 0.56;
const CELL = 4, GRAVITY = 24, JUMP = 7.8, REACH = 1.6, BELOW = 5, ABOVE = 5;
const FLAT = 0.64;                                        // faces less steep than 50 degrees are floors
export const SPEED = { walk: 4.6, run: 9.5, fly: 14, rush: 48 };
export const LIMIT = { x: 985, z: 785, y: 950 };

// One drawn mesh: raw vertex numbers (position = raw * scale + offset), triangles, and which triangles touch which 4 m square.
// The squares are only worked out once somebody comes near.
export class Solid {
  constructor({ array, stride, first, scale, offset, index, box }) { Object.assign(this, { array, stride, first, scale, offset, index, box, start: null, list: null }); }

  sort() {
    const { array: a, stride: s, first: f, scale: k, offset: o, index, box } = this, nx = (this.nx = Math.floor((box[3] - box[0]) / CELL) + 1), nz = (this.nz = Math.floor((box[5] - box[2]) / CELL) + 1), count = new Uint32Array(nx * nz + 1);
    const each = (use) => {
      for (let t = 0; t < index.length; t += 3) {
        const p = index[t] * s + f, q = index[t + 1] * s + f, r = index[t + 2] * s + f;
        const ax = a[p] * k[0] + o[0] - box[0], az = a[p + 2] * k[2] + o[2] - box[2], bx = a[q] * k[0] + o[0] - box[0], bz = a[q + 2] * k[2] + o[2] - box[2], cx = a[r] * k[0] + o[0] - box[0], cz = a[r + 2] * k[2] + o[2] - box[2];
        const i0 = Math.max(0, Math.floor(Math.min(ax, bx, cx) / CELL)), i1 = Math.min(nx - 1, Math.floor(Math.max(ax, bx, cx) / CELL)), j0 = Math.max(0, Math.floor(Math.min(az, bz, cz) / CELL)), j1 = Math.min(nz - 1, Math.floor(Math.max(az, bz, cz) / CELL));
        const big = i1 > i0 && j1 > j0;
        for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) if (!big || (side(ax, az, bx, bz, cx, cz, i, j) && side(bx, bz, cx, cz, ax, az, i, j) && side(cx, cz, ax, az, bx, bz, i, j))) use(j * nx + i, t);
      }
    };
    each((c) => count[c + 1]++);
    for (let i = 0; i < nx * nz; i++) count[i + 1] += count[i];
    this.start = count;
    this.list = new Uint32Array(count[nx * nz]);
    const at = count.slice();
    each((c, t) => { this.list[at[c]++] = t; });
  }
}
// Is square i, j at least partly on the inner side of the line a-b (the side of c)?
function side(ax, az, bx, bz, cx, cz, i, j) {
  let nx = az - bz, nz = bx - ax;
  if (nx * (cx - ax) + nz * (cz - az) < 0) { nx = -nx; nz = -nz; }
  return nx * ((nx > 0 ? i + 1 : i) * CELL - ax) + nz * ((nz > 0 ? j + 1 : j) * CELL - az) >= -1e-6;
}

const N = 18;                                             // numbers per nearby triangle: corners, normal, bounds
export class World {
  constructor(solids, trees = {}) {
    this.solids = solids;
    this.trunks = new Map();
    for (const list of Object.values(trees)) for (let i = 0; i < list.length; i += 5) {
      const t = { x: list[i], z: list[i + 2], r: 0.13 * list[i + 3], y0: list[i + 1] - 1, y1: list[i + 1] + 2.2 * list[i + 3] }, key = Math.floor(t.x / 8) * 4096 + Math.floor(t.z / 8);
      if (!this.trunks.has(key)) this.trunks.set(key, []);
      this.trunks.get(key).push(t);
    }
    this.near = new Float32Array(N * 4096);
    this.reach = REACH;                                   // how far around a point triangles are collected,
    this.slack = 0.65;                                    // and how much of that is always kept
    this.count = 0;
    this.at = null;
    this.stems = [];
  }

  // The same world with a memory of its own, for something else that moves
  probe(reach = REACH, slack = 0.65) { return Object.assign(Object.create(World.prototype), { solids: this.solids, trunks: this.trunks, near: new Float32Array(N * 1024), count: 0, at: null, stems: [], reach, slack }); }

  // Collects the triangles around a point
  gather(x, y, z) {
    const h = this.at;
    if (h && Math.abs(h[0] - x) < this.reach - this.slack && Math.abs(h[2] - z) < this.reach - this.slack && y - h[1] > -2.5 && y - h[1] < 2.5) return;
    this.at = [x, y, z];
    this.count = 0;
    const x0 = x - this.reach, x1 = x + this.reach, z0 = z - this.reach, z1 = z + this.reach, y0 = y - BELOW, y1 = y + ABOVE;
    for (const s of this.solids) {
      const b = s.box;
      if (b[0] > x1 || b[3] < x0 || b[1] > y1 || b[4] < y0 || b[2] > z1 || b[5] < z0) continue;
      if (!s.start) s.sort();
      const { array: a, stride: st, first: f, scale: k, offset: o, index } = s;
      const i0 = Math.max(0, Math.floor((x0 - b[0]) / CELL)), i1 = Math.min(s.nx - 1, Math.floor((x1 - b[0]) / CELL)), j0 = Math.max(0, Math.floor((z0 - b[2]) / CELL)), j1 = Math.min(s.nz - 1, Math.floor((z1 - b[2]) / CELL));
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) for (let n = s.start[j * s.nx + i], e = s.start[j * s.nx + i + 1]; n < e; n++) {
        const t = s.list[n], p = index[t] * st + f, q = index[t + 1] * st + f, r = index[t + 2] * st + f;
        const ay = a[p + 1] * k[1] + o[1], by = a[q + 1] * k[1] + o[1], cy = a[r + 1] * k[1] + o[1], lo = Math.min(ay, by, cy), hi = Math.max(ay, by, cy);
        if (lo > y1 || hi < y0) continue;
        const ax = a[p] * k[0] + o[0], bx = a[q] * k[0] + o[0], cx = a[r] * k[0] + o[0], l = Math.min(ax, bx, cx), g = Math.max(ax, bx, cx);
        if (l > x1 || g < x0) continue;
        const az = a[p + 2] * k[2] + o[2], bz = a[q + 2] * k[2] + o[2], cz = a[r + 2] * k[2] + o[2], u = Math.min(az, bz, cz), v = Math.max(az, bz, cz);
        if (u > z1 || v < z0) continue;
        const ex = bx - ax, ey = by - ay, ez = bz - az, fx = cx - ax, fy = cy - ay, fz = cz - az, nx = ey * fz - ez * fy, ny = ez * fx - ex * fz, nz = ex * fy - ey * fx, len = Math.hypot(nx, ny, nz);
        if (len < 1e-7) continue;
        if ((this.count + 1) * N > this.near.length) { const more = new Float32Array(this.near.length * 2); more.set(this.near); this.near = more; }
        this.near.set([ax, ay, az, bx, by, bz, cx, cy, cz, nx / len, ny / len, nz / len, l, g, lo, hi, u, v], this.count++ * N);
      }
    }
    this.stems.length = 0;
    for (let i = Math.floor(x0 / 8); i <= Math.floor(x1 / 8); i++) for (let k = Math.floor(z0 / 8); k <= Math.floor(z1 / 8); k++) this.stems.push(...(this.trunks.get(i * 4096 + k) ?? []));
  }

  // Highest floor under the feet that isn't above `top`, any distance down. For choosing where to stand, not for every frame
  drop(x, z, top) { return Math.max(...FEET.map(([i, k]) => this.under(x + i, z + k, top))); }

  under(x, z, top) {
    let best = -Infinity;
    for (const s of this.solids) {
      const b = s.box;
      if (b[0] > x || b[3] < x || b[2] > z || b[5] < z || b[1] > top || b[4] < best) continue;
      if (!s.start) s.sort();
      const { array: a, stride: st, first: f, scale: k, offset: o, index } = s, c = Math.floor((z - b[2]) / CELL) * s.nx + Math.floor((x - b[0]) / CELL);
      for (let n = s.start[c]; n < s.start[c + 1]; n++) {
        const t = s.list[n], T = [];
        for (let i = 0; i < 3; i++) { const p = index[t + i] * st + f; T.push(a[p] * k[0] + o[0], a[p + 1] * k[1] + o[1], a[p + 2] * k[2] + o[2]); }
        const h = level(T, 0, x, z), ny = (T[5] - T[2]) * (T[6] - T[0]) - (T[3] - T[0]) * (T[8] - T[2]);
        if (h !== null && ny > 0 && h <= top && h > best) best = h;
      }
    }
    return best;
  }
}

// Height of triangle n at x, z, or null beside it
function level(a, n, x, z) {
  const bx = a[n + 3] - a[n], bz = a[n + 5] - a[n + 2], cx = a[n + 6] - a[n], cz = a[n + 8] - a[n + 2], d = bx * cz - cx * bz;
  if (Math.abs(d) < 1e-9) return null;
  const px = x - a[n], pz = z - a[n + 2], u = (px * cz - cx * pz) / d, v = (bx * pz - px * bz) / d;
  return u < -1e-4 || v < -1e-4 || u + v > 1.0001 ? null : a[n + 1] + u * (a[n + 4] - a[n + 1]) + v * (a[n + 7] - a[n + 1]);
}

// Part of a triangle between two heights, seen from above: up to five corners in P, returns how many
const P = new Float64Array(16), Q = new Float64Array(24), R = new Float64Array(24);
function slice(a, n, lo, hi) {
  let m = 3;
  for (let i = 0; i < 9; i++) Q[i] = a[n + i];
  for (const [y, up] of [[lo, 1], [hi, -1]]) {
    let k = 0;
    for (let i = 0, j = m - 1; i < m; j = i++) {
      const di = (Q[i * 3 + 1] - y) * up, dj = (Q[j * 3 + 1] - y) * up;
      if (di >= 0 !== dj >= 0) { const t = dj / (dj - di); for (let c = 0; c < 3; c++) R[k * 3 + c] = Q[j * 3 + c] + (Q[i * 3 + c] - Q[j * 3 + c]) * t; k++; }
      if (di >= 0) { for (let c = 0; c < 3; c++) R[k * 3 + c] = Q[i * 3 + c]; k++; }
    }
    m = k;
    for (let i = 0; i < m * 3; i++) Q[i] = R[i];
    if (!m) return 0;
  }
  for (let i = 0; i < m; i++) { P[i * 2] = Q[i * 3]; P[i * 2 + 1] = Q[i * 3 + 2]; }
  return m;
}

// Highest floor at a point among the triangles collected last
export function floor(w, x, z, top) {
  const { near: a, count } = w;
  let h = -Infinity;
  for (let n = 0; n < count * N; n += N) {
    if (a[n + 10] < FLAT || a[n + 14] > top || a[n + 15] <= h || a[n + 12] > x + 0.17 || a[n + 13] < x - 0.17 || a[n + 16] > z + 0.17 || a[n + 17] < z - 0.17) continue;
    for (const [i, k] of FEET) { const l = level(a, n, x + i, z + k); if (l !== null && l <= top && l > h) h = l; }
  }
  return h;
}

const FEET = [[0, 0], [0.17, 0], [-0.17, 0], [0, 0.17], [0, -0.17]];
export class Body {
  constructor(world) {
    this.world = world;
    Object.assign(this, { x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, flying: false, grounded: false, safe: null, radius: RADIUS, low: STEP, high: HEIGHT });       // low, high: walls count between these heights
  }

  // Highest floor under the feet that isn't above `top`
  support(x, y, z, top) {
    this.world.gather(x, y, z);
    return floor(this.world, x, z, top);
  }

  // Lowest floor or ceiling that cuts through the space between two heights
  between(x, y, z, lo, hi) {
    this.world.gather(x, y, z);
    const { near: a, count } = this.world;
    let h = Infinity;
    for (let n = 0; n < count * N; n += N) {
      if (Math.abs(a[n + 10]) < FLAT || a[n + 14] > hi || a[n + 15] < lo || a[n + 12] > x || a[n + 13] < x || a[n + 16] > z || a[n + 17] < z) continue;
      const l = level(a, n, x, z);
      if (l !== null && l >= lo && l <= hi && l < h) h = l;
    }
    return h;
  }

  // Pushes the body out of walls and trunks; returns how deep it was still inside something at the end
  push() {
    const w = this.world, RADIUS = this.radius;
    let deep = 0;
    for (let round = 0; round < 6; round++) {
      deep = 0;
      w.gather(this.x, this.y, this.z);
      const a = w.near, lo = this.y + this.low, hi = this.y + this.high;
      for (let n = 0; n < w.count * N; n += N) {
        const x = this.x, z = this.z;
        if (Math.abs(a[n + 10]) >= FLAT || a[n + 14] >= hi || a[n + 15] <= lo || a[n + 12] > x + RADIUS || a[n + 13] < x - RADIUS || a[n + 16] > z + RADIUS || a[n + 17] < z - RADIUS) continue;
        const l = Math.hypot(a[n + 9], a[n + 11]), nx = a[n + 9] / l, nz = a[n + 11] / l, m = slice(a, n, lo, hi);
        if (!m) continue;
        // closest point of the outline
        let d = Infinity, qx = 0, qz = 0, end = false;
        for (let i = 0, j = m - 1; i < m; j = i++) {
          const ax = P[j * 2], az = P[j * 2 + 1], ux = P[i * 2] - ax, uz = P[i * 2 + 1] - az, s = ux * ux + uz * uz, t = s ? Math.min(1, Math.max(0, ((x - ax) * ux + (z - az) * uz) / s)) : 0, px = ax + ux * t, pz = az + uz * t, e = Math.hypot(x - px, z - pz);
          if (e < d) { d = e; qx = px; qz = pz; end = t === 0 || t === 1; }
        }
        const front = (x - qx) * nx + (z - qz) * nz;
        // only the drawn side of a face holds people back; just behind it they are helped through to the front
        if (d >= RADIUS || front < (end ? 0 : -0.1)) continue;
        if (front < 0.02 || d < 0.02) { if (end && front < 0.02) continue; const k = RADIUS - front; this.x += nx * k; this.z += nz * k; deep = Math.max(deep, k); continue; }
        const k = RADIUS / d;
        deep = Math.max(deep, RADIUS - d);
        this.x = qx + (x - qx) * k;
        this.z = qz + (z - qz) * k;
      }
      for (const t of w.stems) {
        const dx = this.x - t.x, dz = this.z - t.z, d = Math.hypot(dx, dz), r = t.r + RADIUS;
        if (d >= r || t.y1 <= this.y || t.y0 >= this.y + this.high) continue;
        const k = d < 1e-5 ? 0 : r / d;
        deep = Math.max(deep, r - d);
        this.x = t.x + (k ? dx * k : r);
        this.z = t.z + dz * k;
      }
      if (deep < 0.002) break;
    }
    return deep;
  }

  // Is there room to stand here?
  free(x, y, z) {
    const b = new Body(this.world);
    Object.assign(b, { x, y, z });
    b.push();
    return Math.hypot(b.x - x, b.z - z) < 0.12 && this.between(x, y, z, y + STEP, y + HEIGHT) === Infinity;
  }

  place(x, y, z, flying = false) {
    x = Math.min(LIMIT.x, Math.max(-LIMIT.x, x));
    z = Math.min(LIMIT.z, Math.max(-LIMIT.z, z));
    Object.assign(this, { x, y: Math.min(y, LIMIT.y), z, vx: 0, vy: 0, vz: 0, flying, grounded: false, safe: null });
    if (!flying) { const h = this.support(x, y, z, y + STEP); if (h > y - 1.5) { this.y = h; this.grounded = true; } }
  }

  // want: { x, z } direction in the plan (length up to 1), up: -1..1 while flying, jump, fast
  move(dt, want, up = 0, jump = false, fast = false) {
    const top = this.flying ? (fast ? SPEED.rush : SPEED.fly) : fast ? SPEED.run : SPEED.walk;
    const grip = 1 - Math.exp(-dt * (this.flying ? 5 : this.grounded ? 14 : 3));
    this.vx += (want.x * top - this.vx) * grip;
    this.vz += (want.z * top - this.vz) * grip;
    if (this.flying) this.vy += (up * top * 0.7 - this.vy) * (1 - Math.exp(-dt * 7));
    else {
      if (jump && this.grounded) { this.vy = JUMP; this.grounded = false; }
      if (!this.grounded) this.vy = Math.max(this.vy - GRAVITY * dt, -55);
    }
    for (const a of ['vx', 'vy', 'vz']) if (Math.abs(this[a]) < 0.01) this[a] = 0;
    const n = Math.max(1, Math.ceil((Math.hypot(this.vx, this.vy, this.vz) * dt) / 0.2));
    for (let i = 0; i < n; i++) this.advance(dt / n);
    // a hole nobody has thought of: back to where the last solid ground was
    if (this.y < -120 || !Number.isFinite(this.x + this.y + this.z)) { const s = this.safe ?? [92, 0, 9]; this.place(...s); }
  }

  blocked() { const h = Math.max(this.y, this.support(this.x, this.y, this.z, this.y + STEP)); return this.between(this.x, this.y, this.z, h + STEP + 0.02, h + HEIGHT) !== Infinity; }

  advance(dt) {
    const x0 = this.x, y0 = this.y, z0 = this.z;
    if (this.vx || this.vz) {
      const was = this.blocked(), x = Math.min(LIMIT.x, Math.max(-LIMIT.x, x0 + this.vx * dt)), z = Math.min(LIMIT.z, Math.max(-LIMIT.z, z0 + this.vz * dt));
      // straight on, or else sliding along one axis; whoever is stuck already may go anywhere
      const go = (a, b) => { this.x = a; this.z = b; return this.push() < 0.05 && (was || !this.blocked()); };
      if (!go(x, z) && !go(x, z0) && !go(x0, z)) { this.x = x0; this.z = z0; this.vx = this.vz = 0; }
      else if (dt > 0) { const ax = (this.x - x0) / dt, az = (this.z - z0) / dt; if (Math.abs(ax) < Math.abs(this.vx)) this.vx = ax * this.vx > 0 ? ax : 0; if (Math.abs(az) < Math.abs(this.vz)) this.vz = az * this.vz > 0 ? az : 0; }
    } else this.push();
    if (this.vy > 0 || this.flying) {
      this.y = Math.min(LIMIT.y, this.y + this.vy * dt);
      if (this.vy > 0) { const c = this.between(this.x, y0, this.z, y0 + HEIGHT - 0.35, this.y + HEIGHT); if (c < Infinity) { this.y = Math.max(y0, c - HEIGHT); this.vy = 0; } }
      const h = this.support(this.x, y0, this.z, Math.max(y0, this.y) + STEP);
      if (this.y <= h) {
        this.y = h;
        if (this.vy <= 0) { this.vy = 0; if (this.flying && y0 > h + 0.001) this.flying = false; this.grounded = !this.flying; }
      }
      return;
    }
    const h = this.support(this.x, y0, this.z, y0 + STEP);
    if (this.grounded && h > y0 - STEP) { this.y = h; this.safe = [this.x, h, this.z]; return; }           // steps and slopes, up and down
    this.grounded = false;
    this.y += this.vy * dt;
    if (this.y <= h) { this.y = h; this.vy = 0; this.grounded = true; }
  }
}
