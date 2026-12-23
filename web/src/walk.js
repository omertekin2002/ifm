import * as THREE from 'three';
import { Body, EYE } from './body.js';

// Walking and flying, first person. Computer: mouse and WASD as in most games, Minecraft's creative mode for flying.
// Phone: thumb stick on the left, drag to look, buttons on the right.
const $ = (id) => document.getElementById(id);
const TWICE = 320;                                        // ms between the taps of a double tap
const MOVES = { KeyW: 'ahead', KeyS: 'back', KeyA: 'left', KeyD: 'right', ArrowUp: 'ahead', ArrowDown: 'back', ArrowLeft: 'turnL', ArrowRight: 'turnR', Space: 'up', ShiftLeft: 'shift', ShiftRight: 'shift' };

// Click by mouse and keyboard, but at once for a finger: with another finger on the stick browsers send no click
export function tapped(el, act) {
  let t = -1e9;
  el.addEventListener('pointerup', (e) => { if (e.pointerType === 'touch' && document.elementFromPoint(e.clientX, e.clientY) === el) { t = e.timeStamp; act(e); } });
  el.addEventListener('click', (e) => { if (e.timeStamp - t > 700) act(e); });
}

// garage: the cars (drive.js). menu: opens the list of cars
export function makeWalk({ canvas, camera, world, calm, garage, menu }) {
  const body = new Body(world), held = new Set(), euler = new THREE.Euler(0, 0, 0, 'YXZ'), want = { x: 0, z: 0 };
  let on = false, paused = false, touch = false, yaw = 0, pitch = 0, lag = 0, dash = false, jumped = false, hintTimer = 0, flew = false, lockWanted = false, refused = false, greeting = 0, looked = -1e9, near = false;
  const last = { up: -1e9, ahead: -1e9 }, stick = { id: null, x: 0, y: 0, dx: 0, dy: 0 }, look = { id: null, x: 0, y: 0 };
  const root = document.documentElement, has = () => document.pointerLockElement === canvas;

  function hint(text, seconds) {
    clearTimeout(hintTimer);
    $('hint').textContent = text;
    $('hint').classList.toggle('off', !text);
    if (text) hintTimer = setTimeout(() => $('hint').classList.add('off'), seconds * 1000);
  }
  const release = () => { held.clear(); dash = false; stick.id = look.id = null; stick.dx = stick.dy = 0; drawStick(); };
  function setFlying(fly) {
    body.flying = fly;
    if (fly) { body.vy = 0; body.grounded = false; }
    showFlying();
    hint(fly ? (touch ? 'Flying. Hold Up or Down to change height' : 'Flying. Space up, Shift down, double-tap W to go faster') : 'Walking', fly ? 5 : 1.5);
  }
  // ---- cars
  function setDriving(drive) {
    root.classList.toggle('driving', drive);
    $('fly').textContent = drive ? 'Get out' : 'Fly';
    $('up').textContent = drive ? 'Brake' : 'Jump';
    $('down').textContent = drive ? 'Horn' : 'Down';
    held.clear();
  }
  function board() {
    if (!garage.car) return;
    garage.board();
    setDriving(true);
    yaw = garage.car.turn - Math.PI / 2;
    pitch = -0.16;
    looked = -1e9;
    lag = 0;
    hint(touch ? 'Left thumb drives and steers, right thumb looks' : 'WASD drives, Space handbrake, C view, E to get out. Esc for all keys', 8);
  }
  function alight() {
    if (!garage.riding) return;
    garage.alight(body);
    setDriving(false);
    showFlying();
    pitch = 0;
    hint(touch ? '' : 'E to get back in, V for the cars', 4);
  }
  function showFlying() {
    flew = body.flying;
    root.classList.toggle('flying', flew);
    $('fly').setAttribute('aria-pressed', String(flew));
    if (!garage.riding) $('up').textContent = flew ? 'Up' : 'Jump';
  }

  // ---- mouse capture; where the browser refuses it, dragging turns the view instead
  async function capture(again = true) {
    if (touch || !canvas.requestPointerLock || has()) return;
    lockWanted = true;
    refused = false;
    try { await canvas.requestPointerLock(); } catch {
      // Chrome says no for about a second after Esc
      refused = true;
      if (again) setTimeout(() => { if (on && !paused && !has()) capture(false); }, 1400); else if (on && !paused) hint('Click the picture to look around with the mouse', 6);
    }
  }
  function greet() {
    greeting = performance.now();
    hint(touch ? 'Left thumb walks, right thumb looks. Push further to run' : `${has() ? 'Mouse looks. ' : canvas.requestPointerLock && !refused ? '' : 'Drag to look. '}WASD walks, Space jumps, Shift runs. Double-tap Space to fly, V for a car. Esc for the menu`, 9);
  }
  function pause() {
    if (!on || paused) return;
    paused = true;
    lockWanted = false;
    if (has()) document.exitPointerLock();
    release();
    garage.engine.quiet();
    hint('', 0);
    root.classList.add('paused');
    $('continue').focus({ preventScroll: true });
  }
  function resume() {
    if (!on) return;
    paused = false;
    root.classList.remove('paused');
    canvas.focus({ preventScroll: true });
    capture();
  }
  document.addEventListener('pointerlockchange', () => {
    root.classList.toggle('locked', has());
    if (has()) { if (!lockWanted) document.exitPointerLock(); else if (on && performance.now() - greeting < 4000) greet(); } else { if (on && lockWanted) pause(); lockWanted = false; }
  });
  $('continue').onclick = resume;
  addEventListener('blur', release);

  // ---- keys
  const busy = (e) => !on || paused || e.isComposing || $('about').open || $('garage').open || (e.target instanceof HTMLButtonElement && (e.code === 'Space' || e.code === 'Enter'));
  addEventListener('keydown', (e) => {
    if (busy(e) || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.code === 'Escape' && !has()) { pause(); return; }
    if (e.code === 'KeyV' && !e.repeat) { menu(); return; }
    if (e.code === 'KeyE' && !e.repeat) { if (garage.riding) alight(); else if (garage.close(body)) board(); return; }
    if (garage.riding && !e.repeat) { if (e.code === 'KeyC') garage.view(); if (e.code === 'KeyH') garage.engine.horn(true); if (e.code === 'KeyR') garage.car.back(); if (e.code === 'KeyF') return; }
    if (e.code === 'KeyF' && !e.repeat) { setFlying(!body.flying); return; }
    const m = MOVES[e.code];
    if (!m) return;
    e.preventDefault();
    if (e.repeat) return;
    held.add(m);
    if (m === 'up') tapUp(e.timeStamp);
    if (m === 'ahead') { if (e.timeStamp - last.ahead < TWICE) dash = true; last.ahead = e.timeStamp; }
  });
  // macOS doesn't report keys released while Cmd is down
  addEventListener('keyup', (e) => { if (e.code === 'KeyH') garage.engine.horn(false); if (e.key === 'Meta') { held.clear(); dash = false; } const m = MOVES[e.code]; if (m) held.delete(m); if (m === 'ahead') dash = false; });
  function tapUp(t) {
    if (garage.riding) return;
    if (t - last.up < TWICE) { setFlying(!body.flying); last.up = -1e9; return; }
    last.up = t;
    jumped = true;
  }

  // ---- mouse and fingers
  for (const n of ['contextmenu', 'wheel']) canvas.addEventListener(n, (e) => { if (on || root.classList.contains('exploring')) e.preventDefault(); }, { passive: false });
  const turn = (dx, dy, k) => { looked = performance.now(); yaw -= dx * k; pitch = Math.min(1.54, Math.max(-1.54, pitch - dy * k)); };
  canvas.addEventListener('pointerdown', (e) => {
    if (!on || paused) return;
    e.preventDefault();
    canvas.focus({ preventScroll: true });
    if (e.pointerType !== 'touch') { if (!has()) { look.id = e.pointerId; look.x = e.clientX; look.y = e.clientY; capture(); } return; }
    if (!touch) { touch = true; root.classList.add('touch'); }
    if (stick.id === null && e.clientX < innerWidth * 0.42 && e.clientY > innerHeight * 0.35) Object.assign(stick, { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 });
    else if (look.id === null) Object.assign(look, { id: e.pointerId, x: e.clientX, y: e.clientY });
    canvas.setPointerCapture?.(e.pointerId);
    drawStick();
  });
  addEventListener('pointermove', (e) => {
    if (!on || paused) return;
    if (has()) { if (Math.abs(e.movementX) < 400 && Math.abs(e.movementY) < 400) turn(e.movementX, e.movementY, 0.0022); return; }
    if (e.pointerId === stick.id) { stick.dx = (e.clientX - stick.x) / 52; stick.dy = (e.clientY - stick.y) / 52; drawStick(); }
    else if (e.pointerId === look.id) { turn(e.clientX - look.x, e.clientY - look.y, 0.0052); look.x = e.clientX; look.y = e.clientY; }
  });
  for (const n of ['pointerup', 'pointercancel']) addEventListener(n, (e) => {
    if (e.pointerId === stick.id) { stick.id = null; stick.dx = stick.dy = 0; drawStick(); }
    if (e.pointerId === look.id) look.id = null;
  });
  function drawStick() {
    const el = $('stick'), l = Math.max(1, Math.hypot(stick.dx, stick.dy) / 1.35);
    el.style.translate = stick.id === null ? '' : `${stick.x - 60}px ${stick.y - innerHeight + 60}px`;
    el.classList.toggle('used', stick.id !== null);
    el.firstElementChild.style.translate = `${(stick.dx / l) * 40}px ${(stick.dy / l) * 40}px`;
  }
  for (const [id, m] of [['up', 'up'], ['down', 'shift']]) {
    const b = $(id);
    b.addEventListener('pointerdown', (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); if (garage.riding && id === 'down') { garage.engine.horn(true); return; } held.add(m); if (id === 'up') tapUp(e.timeStamp); });
    for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(n, () => { held.delete(m); if (id === 'down') garage.engine.horn(false); });
    b.addEventListener('contextmenu', (e) => e.preventDefault());
  }
  tapped($('fly'), () => { if (!on) return; if (garage.riding) alight(); else setFlying(!body.flying); });

  // ---- one frame
  function aim() { camera.position.set(body.x, body.y + EYE + lag, body.z); camera.quaternion.setFromEuler(euler.set(pitch, yaw, 0)); }
  function driveOn(dt) {
    const pull = stick.id !== null, full = (v) => Math.max(-1, Math.min(1, v)), dead = (v) => (Math.abs(v) < 0.14 ? 0 : full((v - Math.sign(v) * 0.14) * 1.25));
    const throttle = full(held.has('ahead') - held.has('back') - (pull ? dead(stick.dy) : 0)), steer = full(held.has('right') + held.has('turnR') - held.has('left') - held.has('turnL') + (pull ? dead(stick.dx) : 0));
    const was = garage.car.turn;
    garage.drive(dt, { throttle, steer, handbrake: held.has('up') || held.has('shift') });
    const { car } = garage;
    // the view turns with the car, and swings back behind it a while after somebody looked around
    yaw += car.turn - was;
    if (performance.now() - looked > 1300 && look.id === null && (car.kmh > 3 || throttle)) {
      const back = car.turn - Math.PI / 2 - yaw, k = 1 - Math.exp(-dt * 3.2);
      yaw += Math.atan2(Math.sin(back), Math.cos(back)) * k;
      pitch += (-0.16 - pitch) * k;
    }
    Object.assign(body, { x: car.x, y: car.y, z: car.z, vx: 0, vy: 0, vz: 0, flying: false, grounded: true });
    $('kmh').textContent = String(Math.round(car.kmh));
  }
  function update(dt) {
    if (!on) return;
    if (garage.riding) {
      if (!paused) driveOn(dt);
      garage.follow(dt, yaw, pitch);
      camera.quaternion.setFromEuler(euler.set(pitch, yaw, 0));
      return;
    }
    if (!paused) {
      if (held.has('turnL')) yaw += 1.9 * dt;
      if (held.has('turnR')) yaw -= 1.9 * dt;
      let f = held.has('ahead') - held.has('back'), s = held.has('right') - held.has('left');
      const pull = Math.hypot(stick.dx, stick.dy);
      if (stick.id !== null && pull > 0.12) { const k = Math.min(1, pull) / pull; f -= stick.dy * k; s += stick.dx * k; }
      const l = Math.max(1, Math.hypot(f, s)), sin = Math.sin(yaw), cos = Math.cos(yaw);
      want.x = (-sin * f + cos * s) / l;
      want.z = (-cos * f - sin * s) / l;
      const fast = dash || pull > 1.3 || (!body.flying && held.has('shift')), up = held.has('up') - held.has('shift');
      const n = Math.max(1, Math.ceil(dt * 60 - 0.01));
      for (let i = 0; i < n; i++) {
        const y = body.y, foot = body.grounded;
        body.move(dt / n, want, up, jumped, fast);
        jumped = false;
        if (foot && body.grounded && !calm.matches) lag = Math.max(-0.6, Math.min(0.6, lag + y - body.y));      // stairs and kerbs glide instead of jolting
        lag *= Math.exp((-dt / n) * 13);
      }
      if (Math.abs(lag) < 0.002) lag = 0;
      if (garage.car) { garage.car.shove(body); const c = !!garage.close(body); if (c !== near) { near = c; if (c && !touch && performance.now() - greeting > 3000) hint(`E to drive ${garage.name}`, 4); } }
      if (body.flying !== flew) showFlying();
    }
    aim();
  }

  return {
    body, update, pause, resume, capture, board, alight,
    // lets go of the mouse without opening the menu
    unlock() { lockWanted = false; release(); garage.engine.quiet(); if (has()) document.exitPointerLock(); },
    get on() { return on; },
    get paused() { return paused; },
    state: () => ({ x: body.x, y: body.y, z: body.z, flying: body.flying, grounded: body.grounded, yaw, pitch, paused, locked: has(), driving: garage.riding, kmh: garage.car?.kmh ?? 0 }),
    // byTouch: started with a finger. Call it inside the click, or the browser won't hand over the mouse
    prepare(byTouch) {
      touch = byTouch;
      paused = false;
      root.classList.remove('paused');
      root.classList.add('exploring');
      root.classList.toggle('touch', touch);
      canvas.focus({ preventScroll: true });
      capture();
    },
    start(x, y, z, target, flying) {
      if (garage.riding) { garage.alight(body); setDriving(false); }
      const dx = target.x - x, dz = target.z - z;
      yaw = Math.atan2(-dx, -dz);
      pitch = Math.max(-1.2, Math.min(1.2, Math.atan2(target.y - y - EYE, Math.hypot(dx, dz))));
      lag = 0;
      release();
      body.place(x, y, z, flying);
      on = true;
      showFlying();
      aim();
      if (paused) return;
      greet();
    },
    stop() {
      if (garage.riding) { garage.alight(body); setDriving(false); }
      on = paused = false;
      release();
      hint('', 0);
      lockWanted = false;
      root.classList.remove('exploring', 'paused', 'touch', 'flying');
      if (has()) document.exitPointerLock();
    },
    // horizontal direction, and the point looked at some way ahead
    heading: () => ({ x: -Math.sin(yaw), z: -Math.cos(yaw) }),
    ahead: (v) => v.set(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)).multiplyScalar(25).add(camera.position),
  };
}
