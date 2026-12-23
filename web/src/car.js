// How a car moves: tyres with limited grip on two axles, four wheels that feel for the drawn ground, three round bumpers that keep it out
// of the drawn walls. It never rolls over. No three.js in here: build/car.test.mjs runs it in Node.
// Car frame: X forward, Y up, Z to the right. turn: angle about Y, positive to the left. y: ground under the middle of the car.
import { Body, LIMIT, floor } from './body.js';
const ROUND = 0.88, LOW = 0.36, HIGH = 1.3, INERTIA = 1.9, WHEELS = ['FL', 'FR', 'RL', 'RR'];
const near = (a, b, k) => a + (b - a) * k;

export class Car {
  constructor(world, spec, shape) {
    Object.assign(this, { spec, shape, x: 0, y: 0, z: 0, turn: 0, vx: 0, vy: 0, vz: 0, spin: 0, angle: 0, slope: 0, tilt: 0, nod: 0, sway: 0, speed: 0, slip: 0, hit: 0, grounded: true, braking: false, roll: 0, safe: [], since: 0, clear: null, low: 0 });
    this.long = shape.wheels.FL[0] - shape.wheels.RL[0];
    this.wide = shape.wheels.FR[2] - shape.wheels.FL[2];
    this.half = [(shape.max[0] - shape.min[0]) / 2, (shape.max[2] - shape.min[2]) / 2];
    this.mid = (shape.max[0] + shape.min[0]) / 2;
    this.drop = [0, 0, 0, 0];
    this.bumpers = [this.mid + this.half[0] - ROUND, this.mid, this.mid - this.half[0] + ROUND].map((at) => Object.assign(new Body(world.probe(2.5, 1.1)), { at, radius: ROUND, low: LOW, high: HIGH }));
  }

  get kmh() { return Math.abs(this.speed) * 3.6; }
  // plan point of a spot in the car frame
  spot(a, b) { const c = Math.cos(this.turn), s = Math.sin(this.turn); return [this.x + c * a + s * b, this.z - s * a + c * b]; }
  level(a, b) { return this.y + this.slope * a + this.tilt * b; }

  // input: throttle and steer from -1 to 1 (right is positive), handbrake
  move(dt, input) {
    const n = Math.max(1, Math.ceil(dt * 90 - 0.01), Math.ceil((Math.hypot(this.vx, this.vz) * dt) / 0.2));
    this.hit = 0;
    for (let i = 0; i < n; i++) this.step(dt / n, input);
    this.since += dt;
    if (this.since > 0.7 && this.grounded && this.fits()) { this.since = 0; this.safe.push([this.x, this.y, this.z, this.turn]); if (this.safe.length > 4) this.safe.shift(); }
    this.air = this.grounded ? 0 : (this.air ?? 0) + dt;
    // three seconds in the air: there is no such drop here, somebody found a hole
    if (this.air > 3 || this.y < -120 || !Number.isFinite(this.x + this.y + this.z)) this.back();
  }

  step(dt, { throttle = 0, steer = 0, handbrake = false }) {
    const { spec } = this, c = Math.cos(this.turn), s = Math.sin(this.turn);
    const ahead = this.vx * c - this.vz * s, side = this.vx * s + this.vz * c, kmh = Math.abs(ahead) * 3.6;
    this.speed = ahead;
    // the faster, the less the wheels turn
    const want = steer * spec.steer * Math.max(0.09, 1 / (1 + (kmh / 42) ** 1.45)), rate = (Math.abs(want) < Math.abs(this.angle) ? 170 : 95) * dt;
    this.angle += Math.max(-rate, Math.min(rate, want - this.angle));
    let brake = 0, drive = 0;
    if (Math.abs(throttle) < 0.05) brake = kmh < 4 ? 0.4 : 0.06;
    else if (throttle * ahead < 0 && kmh > 5) brake = Math.abs(throttle);
    else if (throttle > 0) drive = throttle * spec.pull * Math.max(0, Math.min(1, 1.02 - (kmh / spec.top) ** 2));
    else drive = throttle * spec.pull * 0.7 * Math.max(0, 1 - kmh / 38);
    this.braking = brake > 0.1 && Math.abs(throttle) > 0.05;
    let fa = 0, fs = 0, torque = 0;
    this.slip = 0;
    if (this.grounded) for (const rear of [false, true]) {
      const arm = this.long / 2 * (rear ? -1 : 1), d = rear ? 0 : (this.angle * Math.PI) / 180, cd = Math.cos(d), sd = Math.sin(d);
      const across = side - this.spin * arm, a = ahead * cd + across * sd, b = across * cd - ahead * sd;
      let limit = spec.grip / 2, push = rear === spec.rear ? drive : 0, hold = (brake * spec.brake) / 2;
      if (handbrake && rear) { hold = spec.brake / 2; limit *= 0.55; }
      push -= Math.sign(a) * Math.min(hold, (Math.abs(a) * 0.4) / dt);
      let grip = (-b * 0.375) / dt;
      const all = Math.hypot(push, grip);
      if (all > limit) { this.slip = Math.max(this.slip, Math.min(1, (all - limit) / limit) * Math.min(1, Math.abs(b) / 3.4)); push *= limit / all; grip *= limit / all; }
      const l = push * cd - grip * sd, r = push * sd + grip * cd;
      fa += l;
      fs += r;
      torque -= r * arm;
    }
    this.vx += (fa * c + fs * s) * dt;
    this.vz += (fs * c - fa * s) * dt;
    this.spin = (this.spin + (torque / INERTIA) * dt) * Math.exp(-dt * 0.3);
    const v = Math.hypot(this.vx, this.vz), k = 1 - Math.min(0.5, v * 0.00043 * dt);
    this.vx *= k;
    this.vz *= k;
    if (v < 0.04 && !drive && Math.abs(this.spin) < 0.02) this.vx = this.vz = this.spin = 0;
    this.nod = near(this.nod, Math.max(-1, Math.min(1, fa / 12)), 1 - Math.exp(-dt * 7));
    this.sway = near(this.sway, Math.max(-1, Math.min(1, fs / 12)), 1 - Math.exp(-dt * 7));
    this.roll = (this.roll + ((handbrake ? 0 : ahead) / this.shape.radius) * dt) % (2 * Math.PI);
    if (this.vx || this.vz || this.spin) this.travel(dt);
    this.stand(dt);
    // the ground can also close in from above while the car sinks or climbs: back to where it was clear
    if (!this.under()) { this.clear = [this.x, this.y, this.z, this.turn, this.slope, this.tilt]; this.low = 0; } else if (this.clear && (this.low += dt) > 0.05) {
      [this.x, this.y, this.z, this.turn, this.slope, this.tilt] = this.clear;
      this.vx *= -0.15;
      this.vz *= -0.15;
      this.vy = this.spin = this.low = 0;
    }
  }

  travel(dt) {
    const was = [this.x, this.z, this.turn], stuck = this.deep() > 0.05 || this.under();
    this.x += this.vx * dt;
    this.z += this.vz * dt;
    this.turn += this.spin * dt;
    let left = 0;
    for (let round = 0; round < 3; round++) {
      left = 0;
      for (const b of this.bumpers) {
        const [x, z] = this.spot(b.at, 0);
        Object.assign(b, { x, z, y: this.level(b.at, 0) });
        left = Math.max(left, b.push());
        const dx = b.x - x, dz = b.z - z, d = Math.hypot(dx, dz);
        if (d < 1e-4) continue;
        this.x += dx;
        this.z += dz;
        // bounce a little, slide along, and turn away from the wall
        const nx = dx / d, nz = dz / d, rx = x - this.x + dx, rz = z - this.z + dz, into = (this.vx + this.spin * rz) * nx + (this.vz - this.spin * rx) * nz;
        if (into >= 0) continue;
        const lever = rz * nx - rx * nz, j = (-1.15 * into) / (1 + (lever * lever) / INERTIA);
        this.vx = (this.vx + j * nx) * 0.995;
        this.vz = (this.vz + j * nz) * 0.995;
        this.spin += (j * lever) / INERTIA;
        this.hit = Math.max(this.hit, -into);
      }
      if (left < 0.003) break;
    }
    // squeezed between two things, or thrown about by several: stay where it was
    if (!stuck && (left > 0.06 || Math.hypot(this.x - was[0], this.z - was[1]) > Math.hypot(this.vx, this.vz) * dt + 0.45 || this.under())) { [this.x, this.z, this.turn] = was; this.vx *= -0.1; this.vz *= -0.1; this.spin = 0; }
    for (const [a, v, l] of [['x', 'vx', LIMIT.x], ['z', 'vz', LIMIT.z]]) if (Math.abs(this[a]) > l) { this[a] = Math.sign(this[a]) * l; this[v] = 0; }
  }
  // Is something overhead too low to drive under, such as the open edge of a road on a bank?
  // Or has the ground climbed too steeply to follow, so that it is overhead now and nothing is below?
  under() {
    return this.bumpers.some((b) => {
      const [x, z] = this.spot(b.at, 0), h = this.level(b.at, 0), over = b.between(x, h, z, h + 0.8, h + 4.5);
      return over < h + 2.2 || (over !== Infinity && floor(b.world, x, z, h + 0.8) === -Infinity);
    });
  }
  // how far a bumper is inside something
  deep() {
    let d = 0;
    for (const b of this.bumpers) { const [x, z] = this.spot(b.at, 0); Object.assign(b, { x, z, y: this.level(b.at, 0) }); b.push(); d = Math.max(d, Math.hypot(b.x - x, b.z - z)); }
    return d;
  }

  // Height of the drawn ground under the four wheels
  feel(reach) {
    return WHEELS.map((w, i) => {
      const [a, , b] = this.shape.wheels[w], [x, z] = this.spot(a, b), h = this.level(a, b), p = this.bumpers[i < 2 ? 0 : 2], [px, pz] = this.spot(p.at, 0);
      p.world.gather(px, this.level(p.at, 0), pz);
      return Math.max(floor(p.world, x, z, h + reach), h - 1.5);
    });
  }
  stand(dt) {
    const g = this.feel(0.75), b1 = this.bumpers[1], [mx, mz] = this.spot(b1.at, 0), hm = this.level(b1.at, 0);
    b1.world.gather(mx, hm, mz);
    // the belly may not sink into a crest either
    const flat = Math.max((g[0] + g[1] + g[2] + g[3]) / 4, floor(b1.world, mx, mz, hm + 0.75) - this.slope * b1.at - 0.14), soft = 1 - Math.exp(-dt * 14);
    this.grounded = flat > this.y - 0.3;
    this.slope = near(this.slope, Math.max(-0.8, Math.min(0.8, (g[0] + g[1] - g[2] - g[3]) / 2 / this.long)), soft);
    this.tilt = near(this.tilt, Math.max(-0.6, Math.min(0.6, (g[1] + g[3] - g[0] - g[2]) / 2 / this.wide)), soft);
    if (this.grounded) {
      const climb = this.slope * this.speed;
      this.vy += ((flat - this.y) * 160 - (this.vy - climb) * 20) * dt;
      this.y += this.vy * dt;
      if (this.y < flat - 0.12) { this.y = flat - 0.12; this.vy = Math.max(this.vy, climb); }
      if (Math.abs(this.vy) < 0.004 && Math.abs(flat - this.y) < 0.001) { this.y = flat; this.vy = 0; }
    } else { this.vy = Math.max(this.vy - 12.5 * dt, -55); this.y += this.vy * dt; }
    // a wheel over an edge must not pull the others through the floor
    let lift = 0;
    WHEELS.forEach((w, i) => { const [a, , b] = this.shape.wheels[w]; lift = Math.max(lift, g[i] - 0.28 - this.level(a, b)); });
    if (lift > 0) { this.y += lift; this.vy = Math.max(this.vy, 0); this.grounded = true; }
    WHEELS.forEach((w, i) => { const [a, , b] = this.shape.wheels[w]; this.drop[i] = near(this.drop[i], Math.max(-0.1, Math.min(0.09, g[i] - this.level(a, b))), 1 - Math.exp(-dt * 22)); });
  }

  place(x, y, z, turn) {
    Object.assign(this, { x, y, z, turn, vx: 0, vy: 0, vz: 0, spin: 0, angle: 0, slope: 0, tilt: 0, nod: 0, sway: 0, speed: 0, grounded: true, clear: null, low: 0 });
    for (let i = 0; i < 40; i++) this.stand(1 / 30);
  }
  back() { const p = this.safe.length > 1 ? this.safe.splice(-2)[0] : this.safe[0]; if (p) this.place(...p); else this.place(-300, -7.5, 168, 0); }

  // level ground, nothing in the way, a roof high enough
  fits() {
    const g = this.feel(0.4);
    if (Math.max(...g) - Math.min(...g) > 0.5 || this.deep() > 0.02 || this.under()) return false;
    for (const b of this.bumpers) for (const s of [-0.6, 0, 0.6]) { const [x, z] = this.spot(b.at, s), h = this.level(b.at, s); if (b.between(x, h, z, h + LOW, h + 1.95) !== Infinity) return false; }
    return true;
  }
  // Free spot near somebody: ahead of them first, then all around
  park(x, y, z, turn) {
    const world = this.bumpers[0].world, ground = world.under(x, z, y + 0.6);
    for (const far of [4.5, 6.5, 9, 13, 18, 25]) for (const a of [0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4, 2.1, -2.1, Math.PI]) for (const quarter of [0, Math.PI / 2]) {
      const px = x + Math.cos(turn + a) * far, pz = z - Math.sin(turn + a) * far, h = world.under(px, pz, ground + 1.2);
      if (h < ground - 4) continue;
      this.place(px, h, pz, turn + quarter);
      if (Math.abs(this.y - h) < 0.5 && this.fits()) { this.safe = [[this.x, this.y, this.z, this.turn]]; return true; }
    }
    return false;
  }
  // Keeps somebody on foot out of the parked car
  shove(body) {
    if (body.y > this.y + 1.35 || body.y < this.y - 1.6) return;
    const c = Math.cos(this.turn), s = Math.sin(this.turn), dx = body.x - this.x, dz = body.z - this.z, a = dx * c - dz * s - this.mid, b = dx * s + dz * c, da = this.half[0] + 0.3 - Math.abs(a), db = this.half[1] + 0.28 - Math.abs(b);
    if (da <= 0 || db <= 0) return;
    const pa = da < db ? Math.sign(a || 1) * da : 0, pb = da < db ? 0 : Math.sign(b || 1) * db;
    body.x += c * pa + s * pb;
    body.z += c * pb - s * pa;
  }
}
