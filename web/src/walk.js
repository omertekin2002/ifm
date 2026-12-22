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

export function makeWalk({ canvas, camera, world, calm }) {
  const body = new Body(world), held = new Set(), euler = new THREE.Euler(0, 0, 0, 'YXZ'), want = { x: 0, z: 0 };
  let on = false, paused = false, touch = false, yaw = 0, pitch = 0, lag = 0, dash = false, jumped = false, hintTimer = 0, flew = false, lockWanted = false, refused = false, greeting = 0;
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
  function showFlying() {
    flew = body.flying;
    root.classList.toggle('flying', flew);
    $('fly').setAttribute('aria-pressed', String(flew));
    $('up').textContent = flew ? 'Up' : 'Jump';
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
    hint(touch ? 'Left thumb walks, right thumb looks. Push further to run' : `${has() ? 'Mouse looks. ' : canvas.requestPointerLock && !refused ? '' : 'Drag to look. '}WASD walks, Space jumps, Shift runs. Double-tap Space to fly. Esc for the menu`, 9);
  }
  function pause() {
    if (!on || paused) return;
    paused = true;
    lockWanted = false;
    if (has()) document.exitPointerLock();
    release();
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
  const busy = (e) => !on || paused || e.isComposing || $('about').open || (e.target instanceof HTMLButtonElement && (e.code === 'Space' || e.code === 'Enter'));
  addEventListener('keydown', (e) => {
    if (busy(e) || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.code === 'Escape' && !has()) { pause(); return; }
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
  addEventListener('keyup', (e) => { if (e.key === 'Meta') { held.clear(); dash = false; } const m = MOVES[e.code]; if (m) held.delete(m); if (m === 'ahead') dash = false; });
  function tapUp(t) {
    if (t - last.up < TWICE) { setFlying(!body.flying); last.up = -1e9; return; }
    last.up = t;
    jumped = true;
  }

  // ---- mouse and fingers
  for (const n of ['contextmenu', 'wheel']) canvas.addEventListener(n, (e) => { if (on || root.classList.contains('exploring')) e.preventDefault(); }, { passive: false });
  const turn = (dx, dy, k) => { yaw -= dx * k; pitch = Math.min(1.54, Math.max(-1.54, pitch - dy * k)); };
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
    b.addEventListener('pointerdown', (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); held.add(m); if (id === 'up') tapUp(e.timeStamp); });
    for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(n, () => held.delete(m));
    b.addEventListener('contextmenu', (e) => e.preventDefault());
  }
  tapped($('fly'), () => { if (on) setFlying(!body.flying); });

  // ---- one frame
  function aim() { camera.position.set(body.x, body.y + EYE + lag, body.z); camera.quaternion.setFromEuler(euler.set(pitch, yaw, 0)); }
  function update(dt) {
    if (!on) return;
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
      if (body.flying !== flew) showFlying();
    }
    aim();
  }

  return {
    body, update, pause, resume, capture,
    get on() { return on; },
    get paused() { return paused; },
    state: () => ({ x: body.x, y: body.y, z: body.z, flying: body.flying, grounded: body.grounded, yaw, pitch, paused, locked: has() }),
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
