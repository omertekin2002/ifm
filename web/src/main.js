import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { model } from './files.js';
import { PLACES, NAMES } from './places.js';
import { makeMaterials, makeSky } from './look.js';
import { makeSigns } from './signs.js';
import { makeTrees } from './trees.js';
import { World, Solid, LIMIT, EYE } from './body.js';
import { makeWalk, tapped } from './walk.js';
import { makeGarage } from './drive.js';

const $ = (id) => document.getElementById(id);
const canvas = $('view');
const small = matchMedia('(pointer: coarse)').matches || innerWidth < 700;
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const { clamp } = THREE.MathUtils;

// ---- messages and the About dialog work even without 3D graphics
function notice(text, closable = true) {
  $('notice-text').textContent = text;
  $('dismiss').hidden = !closable;
  $('notice').hidden = false;
  $('loading').classList.add('done');
}
$('reload').onclick = () => location.reload();
$('dismiss').onclick = () => { $('notice').hidden = true; };
const about = $('about');
$('open-about').onclick = () => { about.showModal(); about.scrollTop = 0; };
{
  const outside = (e) => { const r = about.getBoundingClientRect(); return e.target === about && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom); };
  let pressed = false;
  about.addEventListener('pointerdown', (e) => { pressed = outside(e); });
  about.addEventListener('click', (e) => { if (pressed && outside(e)) about.close(); });
}

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
} catch (e) {
  $('toggle-labels').hidden = $('walk').hidden = true;
  notice('This browser can’t show 3D graphics. Try another browser, or turn on hardware acceleration in its settings.', false);
  throw e;
}
const SHARP = Math.min(devicePixelRatio, 2);              // still pictures
const FAST = Math.min(SHARP, small ? 1.25 : 1.5);         // most that is used while the picture moves
let moving = FAST;
renderer.setPixelRatio(SHARP);
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.shadowMap.autoUpdate = false;                    // nothing moves: shadows are drawn again only when a new part has loaded

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, 1, 1, 6000);
const controls = new OrbitControls(camera, canvas);
Object.assign(controls, { enableDamping: true, dampingFactor: 0.12, zoomToCursor: true, minDistance: 3, maxDistance: 1500, zoomSpeed: 1.2, keyPanSpeed: 24 });
controls.listenToKeyEvents(canvas);
renderer.info.autoReset = false;                          // a picture may take two passes, see draw()
const FAR = 6000;
const SUN = new THREE.Vector3(0, 0.62, 0.78).normalize();   // from the south-west, as in the Roblox world
const sun = new THREE.DirectionalLight(0xfff3e0, 2.6);
sun.position.copy(SUN).multiplyScalar(900).add(new THREE.Vector3(20, 0, 0));
sun.target.position.set(20, 0, 0);
sun.castShadow = true;
sun.shadow.mapSize.setScalar(Math.min(small ? 2048 : 4096, renderer.capabilities.maxTextureSize));
Object.assign(sun.shadow.camera, { left: -590, right: 590, top: 400, bottom: -400, near: 300, far: 1500 });
sun.shadow.normalBias = 0.3;
sun.shadow.bias = -0.0005;
scene.add(sun, sun.target, new THREE.HemisphereLight(0xe6edf4, 0xa39c8c, 2.15));

// ---- drawing on demand: a still picture costs no battery
let redraw = true;
const wake = () => { redraw = true; };
const { materials, restore } = makeMaterials(renderer, makeSky(scene, SUN), wake);

// ---- heights in 4 m cells: the ground, and the top of whatever stands there
let level = null, tops = null;
const EDGE = { x: 1000, z: 800 };
function cell(grid, x, z, none) {
  const c = Math.floor((x + EDGE.x) / 4), r = Math.floor((z + EDGE.z) / 4);
  return grid && c >= 0 && c < 500 && r >= 0 && r < 400 ? grid[r * 500 + c] / 50 : none;
}
const ground = (x, z) => cell(level, clamp(x, -EDGE.x, EDGE.x - 1), clamp(z, -EDGE.z, EDGE.z - 1), -60);
const roof = (x, z) => cell(tops, x, z, -99);

// Is the straight line from a to b free of buildings? own: footprint that doesn't count
function clear(a, b, own, spare = 0) {
  const n = Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / 4);
  for (let i = 1; i < n; i++) {
    const t = i / n, x = a.x + (b.x - a.x) * t, z = a.z + (b.z - a.z) * t;
    if (own && x > own.min.x - 5 && x < own.max.x + 5 && z > own.min.z - 5 && z < own.max.z + 5) continue;
    if (roof(x, z) + spare > a.y + (b.y - a.y) * t) return false;
  }
  return true;
}
// First thing a ray meets, from the same heights: quick enough for every turn of the wheel
const ray = new THREE.Raycaster(), step = new THREE.Vector3();
function probe(x, y) {
  ray.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), camera);
  const { origin: o, direction: d } = ray.ray;
  for (let t = 3; t < 2600; t += Math.max(1, Math.min(4, t * 0.05))) {
    step.copy(o).addScaledVector(d, t);
    if (step.y < roof(step.x, step.z)) return step.clone();
    if (step.y < -70) return null;
  }
  return null;
}

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  fov = mode === 'orbit' ? (w < h ? 64 : 50) : w < h ? 76 : 66;      // tall screens need a wider view to fit the towers, and so do walkers
  if (!flight || calm.matches) camera.fov = fov;
  camera.updateProjectionMatrix();
  for (const n of names) n.w = 0;
  wake();
}

// ---- the loop
const names = [], boxes = [];
const drawn = { p: new THREE.Vector3(1e9, 0, 0), q: new THREE.Quaternion() };
let sharp = false, quiet = 0, before = 0, average = 25, frames = 0, trees = null, info = null, flight = null, ready = false, lost = false;
let mode = 'orbit', walk = null, garage = null, clock = 0, fov = 50;               // orbit, arriving (on the way to a spot), walk
const fingers = new Map();
const ratio = (r) => { if (Math.abs(renderer.getPixelRatio() - r) > 0.01) renderer.setPixelRatio(r); };
// how far the picture has shifted on screen since it was last drawn, in pixels
function shifted() {
  const scale = innerHeight / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
  const near = mode === 'walk' ? 2 : Math.max(4, Math.min(controls.getDistance(), camera.position.y - ground(camera.position.x, camera.position.z) + 20));
  return (drawn.q.angleTo(camera.quaternion) + drawn.p.distanceTo(camera.position) / near) * scale;
}
function frame(now) {
  requestAnimationFrame(frame);
  if (lost) return;
  const dt = Math.min(0.1, Math.max(0, (now - clock) / 1000));
  clock = now;
  if (Math.abs(camera.fov - fov) > 0.02) { camera.fov += (fov - camera.fov) * (Math.abs(camera.fov - fov) < 0.1 ? 1 : 1 - Math.exp(-dt * 5)); camera.updateProjectionMatrix(); wake(); }
  if (flight) fly(now); else if (mode === 'walk') walk.update(dt); else if (mode === 'orbit') steer();
  const shift = shifted();
  if (shift > (sharp ? 1 : 0.35)) {
    // moving
    quiet = 0;
    const ms = now - before;
    before = now;
    if (ready && ms < 250) {
      average = average * 0.92 + ms * 0.08;
      if (++frames > 20 && average > 36 && moving > 0.7) { moving = Math.max(0.7, moving * 0.85); frames = 0; average = 25; }
      else if (frames > 90 && average < 19 && moving < FAST) { moving = Math.min(FAST, moving * 1.12); frames = 0; }
    }
    ratio(moving);
    sharp = false;
    draw();
  } else if (redraw || (!sharp && ++quiet > (mode === 'walk' ? 14 : 3))) {
    // still: once more in full resolution, and no more creeping
    if (!sharp && mode === 'orbit' && !flight && !fingers.size) { controls.enableDamping = false; controls.update(); controls.enableDamping = true; }
    ratio(SHARP);
    sharp = true;
    draw();
  }
}
function steer() {
  const p = camera.position, t = controls.target, r = controls.getDistance();
  // stop turning at the ground instead of sinking into it
  controls.maxPolarAngle = Math.min(Math.PI * 0.68, Math.acos(clamp((ground(p.x, p.z) + 1.7 - t.y) / r, -1, 0.95)));
  controls.update();
  // the model can't be pushed out of reach
  const x = clamp(t.x, -900, 900) - t.x, z = clamp(t.z, -700, 700) - t.z, y = clamp(t.y, -300, 400) - t.y;
  if (x || y || z) { step.set(x, y, z); t.add(step); p.add(step); }
  const floor = ground(p.x, p.z) + 1.6;
  if (p.y < floor - 0.02) { p.y = floor; camera.lookAt(t); }
}
const SPLIT = 14, sky = scene.getObjectByName('sky');
function range(near, far) { if (camera.near === near && camera.far === far) return; Object.assign(camera, { near, far }); camera.updateProjectionMatrix(); }
function pass(near, far) { range(near, far); renderer.render(scene, camera); }
function draw() {
  redraw = false;
  const p = camera.position;
  drawn.p.copy(p);
  drawn.q.copy(camera.quaternion);
  // the closer the near plane, the worse thin façade layers can be told apart far away: push it out as far as nothing gets cut
  let near = Math.max(0.3, (p.y - ground(p.x, p.z)) * 0.45);
  for (const b of boxes) near = Math.min(near, Math.max(0.3, b.distanceToPoint(p) * 0.6));
  if (mode !== 'orbit') near = Math.min(near, walk.on ? 0.1 : near);
  trees?.update(p);
  renderer.info.reset();
  if (near < 1.5) {
    // down in the street: first everything beyond SPLIT, then what is closer on top. One pass would need so wide a depth range
    // that windows and walls far away flicker
    pass(SPLIT * 0.98, FAR);
    renderer.autoClear = false;
    renderer.clearDepth();
    sky.visible = false;
    trees?.closeOnly(true);
    pass(near, SPLIT);
    trees?.closeOnly(false);
    sky.visible = true;
    renderer.autoClear = true;
    range(near, FAR);
  } else pass(near, FAR);
  placeNames();
}

// ---- names above the buildings
function addNames() {
  for (const [text, models, top] of NAMES) {
    const b = new THREE.Box3();
    for (const m of models) { const q = info.boxes[m]; b.expandByPoint(step.set(q[0], q[1], q[2])).expandByPoint(step.set(q[3], q[4], q[5])); }
    const el = Object.assign(document.createElement('span'), { textContent: text });
    $('labels').append(el);
    names.push({ el, at: new THREE.Vector3((b.min.x + b.max.x) / 2, (top ?? b.max.y) + 4, (b.min.z + b.max.z) / 2), box: b, wide: top ? 0 : 0.3, w: 0 });
  }
}
document.fonts.ready.then(() => { for (const n of names) n.w = 0; wake(); });
const v = new THREE.Vector3();
function placeNames() {
  if ($('labels').classList.contains('off')) return;
  const w = innerWidth, h = innerHeight, used = [];
  for (const n of names) { n.d = n.at.distanceTo(camera.position); n.w ||= n.el.offsetWidth; }
  for (const n of [...names].sort((a, b) => a.d - b.d)) {
    v.copy(n.at).project(camera);
    const front = v.z < 1, x = (v.x * 0.5 + 0.5) * w, half = n.w / 2 + 4;
    let y = (0.5 - v.y * 0.5) * h;
    // from below, the near edge of the roof is higher on screen than its middle: stay above both, or the name covers the sign on the façade
    if (front && n.wide) for (const [i, k] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      v.set(n.at.x + i * n.wide * (n.box.max.x - n.box.min.x), n.at.y, n.at.z + k * n.wide * (n.box.max.z - n.box.min.z)).project(camera);
      if (v.z < 1) y = Math.min(y, (0.5 - v.y * 0.5) * h);
    }
    const show = front && n.d < 1500 && x > half && x < w - half && y > 98 && y < h - 90 && !used.some((q) => Math.abs(q[0] - x) < q[2] + half && Math.abs(q[1] - y) < 24) && clear(camera.position, n.at, n.box);
    n.el.style.visibility = show ? 'visible' : 'hidden';
    if (show) { used.push([x, y, half]); n.el.style.transform = `translate(${(x - n.w / 2).toFixed(1)}px, ${(y - 24).toFixed(1)}px)`; }
  }
}
$('toggle-labels').onclick = (e) => {
  const off = $('labels').classList.toggle('off');
  e.currentTarget.setAttribute('aria-pressed', String(!off));
  wake();
};

// ---- flying to places: straight if the way is free, otherwise up, across and down
const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
const ramp = (t, a, b) => { const u = clamp((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u); };
function go(eye, target, done) {
  if (calm.matches) { camera.position.copy(eye); controls.target.copy(target); if (mode === 'orbit') controls.update(); done?.(); wake(); return; }
  const from = camera.position.clone(), far = from.distanceTo(eye), f = { t0: performance.now(), from, eye, a: controls.target.clone(), b: target, done };
  if (clear(from, eye, null, 6)) f.ms = Math.min(2400, 700 + far * 1.6);
  else {
    let top = Math.max(from.y, eye.y);
    for (let i = 0; i <= 200; i++) { const t = i / 200, x = from.x + (eye.x - from.x) * t, z = from.z + (eye.z - from.z) * t; for (const [a, b] of [[0, 0], [8, 0], [-8, 0], [0, 8], [0, -8]]) top = Math.max(top, roof(x + a, z + b) + 14); }
    Object.assign(f, { top, ms: Math.min(4200, 1800 + far * 1.4 + (top * 2 - from.y - eye.y) * 1.6) });
  }
  flight = f;
}
function fly(now) {
  const f = flight, t = clamp((now - f.t0) / f.ms, 0, 1), p = camera.position;
  if (f.top === undefined) { const k = ease(t); p.lerpVectors(f.from, f.eye, k); controls.target.lerpVectors(f.a, f.b, k); }
  else {
    const across = ramp(t, 0.27, 0.73), y = t < 0.5 ? f.from.y + (f.top - f.from.y) * ramp(t, 0, 0.3) : f.eye.y + (f.top - f.eye.y) * ramp(t, 1, 0.7);
    p.lerpVectors(f.from, f.eye, across);
    p.y = y;
    controls.target.lerpVectors(f.a, f.b, ramp(t, 0.1, 0.8));
  }
  camera.lookAt(controls.target);
  if (t === 1) { flight = null; f.done?.(); }
}
function mark(id) { for (const b of $('places').children) b.setAttribute('aria-current', String(b.dataset.id === id)); }
function show(id, jump) {
  const p = PLACES.find((q) => q.id === id) ?? PLACES[0];
  if (mode !== 'orbit') { visit(p); return; }
  const eye = new THREE.Vector3(...p.eye), target = new THREE.Vector3(...p.target);
  if (innerWidth < innerHeight && p.back) eye.sub(target).multiplyScalar(p.back).add(target);
  flight = null;
  if (jump) { camera.position.copy(eye); controls.target.copy(target); controls.update(); wake(); } else go(eye, target);
  mark(p.id);
  $('places').querySelector('[aria-current=true]')?.scrollIntoView({ inline: 'center', block: 'nearest', behavior: jump || calm.matches ? 'auto' : 'smooth' });
}
for (const p of PLACES) {
  const b = Object.assign(document.createElement('button'), { type: 'button', textContent: p.name });
  b.dataset.id = p.id;
  b.onclick = () => { history.replaceState(null, '', '#' + p.id); show(p.id); };
  $('places').append(b);
}
addEventListener('hashchange', () => show(location.hash.slice(1)));

// ---- walking and flying
function setMode(m) { mode = m; controls.enabled = m === 'orbit'; $('walk').textContent = m === 'orbit' ? 'Walk' : 'Overview'; resize(); }
// Goes to a spot and hands over there
function arrive(x, y, z, look, flying, then) {
  const h = flying ? Math.min(y, LIMIT.y) : walk.body.world.drop(x, z, y + 3), eye = new THREE.Vector3(x, h + EYE, z);
  if (walk.on) walk.ahead(controls.target);               // or the view would snap to where the last flight looked
  mode = 'arriving';
  go(eye, look, () => { walk.start(x, h, z, look, flying); setMode('walk'); then?.(); });
  if (flight) setMode('arriving');
}
function visit(p) {
  if (p.walk) arrive(...p.walk, new THREE.Vector3(...(p.look ?? p.target)), false); else arrive(...p.eye, new THREE.Vector3(...p.target), true);
  mark(p.id);
}
function enter(byTouch) {
  const p = camera.position, h = walk.body.world.drop(p.x, p.z, p.y), t = controls.target;
  walk.prepare(byTouch);
  flight = null;
  if (Math.abs(p.x) < LIMIT.x && Math.abs(p.z) < LIMIT.z && p.y - h < 4 && walk.body.free(p.x, h, p.z)) { arrive(p.x, h, p.z, t.clone(), false); mark(null); return; }
  const on = PLACES.find((q) => q.walk && q.id === $('places').querySelector('[aria-current=true]')?.dataset.id);
  visit(on ?? PLACES.filter((q) => q.walk).sort((a, b) => Math.hypot(a.walk[0] - t.x, a.walk[2] - t.z) - Math.hypot(b.walk[0] - t.x, b.walk[2] - t.z))[0]);
}
function leave() {
  const p = camera.position, d = walk.on ? walk.heading() : { x: 0, z: -1 };
  if (walk.on) walk.ahead(controls.target);
  walk.stop();
  mark(null);
  mode = 'orbit';
  // step back and up, to the side if a building is in the way
  const target = new THREE.Vector3(clamp(p.x, -900, 900), clamp(p.y, -30, 300), clamp(p.z, -700, 700)), eye = new THREE.Vector3(), high = Math.max(target.y, roof(target.x, target.z)) + 4;
  const sees = target.clone().setY(high), back = Math.atan2(-d.z, -d.x);
  search: for (const [out, up] of [[95, 55], [70, 75], [55, 120], [40, 190]]) for (const turn of [0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9, 2.6, -2.6]) {
    eye.set(target.x + Math.cos(back + turn) * out, target.y + up, target.z + Math.sin(back + turn) * out);
    if (roof(eye.x, eye.z) + 25 < eye.y && clear(eye, sees, null, 3)) break search;
  }
  flight = null;
  go(eye, target);
  setMode('orbit');
  canvas.focus({ preventScroll: true });
}
tapped($('walk'), (e) => { if ($('walk').disabled) return; if (mode === 'orbit') enter(e.pointerType === 'touch'); else leave(); });
$('leave').onclick = leave;

// ---- cars
const ROAD = { at: [-318, -7.6, 167.4], look: [-250, -6, 167.4] };       // where a drive starts from the overview
let byTouch = false, fetching = false;
function openGarage() {
  if (!garage || garage.riding && mode !== 'walk' || mode === 'arriving') return;
  walk.unlock();
  $('garage-note').textContent = '';
  $('garage').showModal();
}
// Back to the mouse after the menu has closed, inside the click that closed it
const closeGarage = () => { $('garage').close(); if (mode === 'walk' && !walk.paused) walk.capture(); };
async function pick(id) {
  if (fetching) return;
  fetching = true;
  garage.engine.wake();
  const from = mode;
  if (from === 'orbit') { $('garage').close(); walk.prepare(byTouch); flight = null; } else $('garage-note').textContent = 'Bringing the car…';
  const come = async () => {
    const { x, y, z, yaw } = walk.state(), r = await garage.bring(id, x, y, z, yaw);
    fetching = false;
    if (mode !== 'walk') return;
    if (r === 'ok') { if ($('garage').open) closeGarage(); if (walk.paused) walk.resume(); walk.board(); return; }
    const text = r === 'room' ? 'No room for a car here. Go to a more open spot.' : 'The car didn’t load. Check your connection and try again.';
    if ($('garage').open) $('garage-note').textContent = text; else notice(text);
  };
  if (from === 'orbit') arrive(...ROAD.at, new THREE.Vector3(...ROAD.look), false, come); else { if (garage.riding) walk.alight(); await come(); }
}
function fillGarage() {
  for (const c of garage.have) {
    const b = Object.assign(document.createElement('button'), { type: 'button' });
    b.append(Object.assign(document.createElement('strong'), { textContent: c.name }), Object.assign(document.createElement('span'), { textContent: `${c.note} · ${c.top} km/h` }));
    b.dataset.car = c.id;
    tapped(b, (e) => { byTouch = e.pointerType === 'touch'; pick(c.id); });
    $('car-list').append(b);
  }
  $('drive').hidden = !garage.have.length;
  $('drive').disabled = false;
  $('sound').onchange = (e) => { garage.engine.muted = !e.target.checked; };
}
tapped($('drive'), () => { if (!$('drive').disabled) openGarage(); });
$('garage-close').onclick = closeGarage;

// ---- wheel and pinch: aim at what is under the pointer, so that zooming slows down in front of it and can always reach it
const dir = new THREE.Vector3();
function aim(x, y) {
  const hit = probe(x, y);
  if (!hit) return;
  const depth = hit.sub(camera.position).dot(camera.getWorldDirection(dir));
  if (depth < controls.minDistance || depth > controls.maxDistance) return;
  step.copy(camera.position).addScaledVector(dir, depth);
  // this may lie below the ground when the pointer is high up in the picture: fine for zooming, see pointerdown for turning
  if (Math.abs(step.x) < 900 && Math.abs(step.z) < 700 && step.y < 400 && step.y > -300) controls.target.copy(step);
}
const stop = () => { flight = null; mark(null); };
const orbiting = (f) => (e) => { if (mode === 'orbit') f(e); };
let wheeled = -1e9, last = 'mouse', press = null, tap = null;
canvas.addEventListener('wheel', orbiting((e) => { stop(); if (e.timeStamp - wheeled > 180) aim(e.clientX, e.clientY); wheeled = e.timeStamp; }), { passive: true, capture: true });
canvas.addEventListener('keydown', orbiting((e) => { if (e.key.startsWith('Arrow')) stop(); }));
canvas.addEventListener('pointerdown', orbiting((e) => {
  stop();
  canvas.focus({ preventScroll: true });
  last = e.pointerType;
  fingers.set(e.pointerId, [e.clientX, e.clientY]);
  press = fingers.size === 1 ? { x: e.clientX, y: e.clientY, t: e.timeStamp } : null;
  if (fingers.size === 1 && controls.target.y < ground(controls.target.x, controls.target.z)) aim(innerWidth / 2, innerHeight / 2);
  if (fingers.size === 2) { const [a, b] = [...fingers.values()]; aim((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); tap = null; }
}), { capture: true });
addEventListener('pointermove', (e) => { if (fingers.has(e.pointerId)) fingers.set(e.pointerId, [e.clientX, e.clientY]); });
for (const n of ['pointerup', 'pointercancel']) addEventListener(n, (e) => fingers.delete(e.pointerId));

// ---- double-click or double-tap: go closer to that spot and turn around it
const world = new THREE.Group();
scene.add(world);
function focus(x, y) {
  ray.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), camera);
  const hit = ray.intersectObjects(world.children, true)[0];
  if (!hit || Math.abs(hit.point.x) > 900 || Math.abs(hit.point.z) > 700) return;
  const d = camera.position.distanceTo(hit.point), eye = camera.position.clone().lerp(hit.point, d > 60 ? 0.45 : 0.2);
  eye.y = Math.max(eye.y, ground(eye.x, eye.z) + 1.7);
  mark(null);
  go(eye, hit.point);
}
canvas.addEventListener('dblclick', orbiting((e) => { if (last !== 'touch') focus(e.clientX, e.clientY); }));
canvas.addEventListener('pointerup', orbiting((e) => {
  if (e.pointerType !== 'touch') return;
  const short = press && e.timeStamp - press.t < 260 && Math.hypot(e.clientX - press.x, e.clientY - press.y) < 10;
  press = null;
  if (!short) { tap = null; return; }
  if (tap && e.timeStamp - tap.t < 340 && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 24) { focus(e.clientX, e.clientY); tap = null; } else tap = { t: e.timeStamp, x: e.clientX, y: e.clientY };
}));

// ---- loading, most important parts first
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const TEXT = { terrain: 'Loading the ground', towers: 'Loading the towers', plaza: 'Loading the plaza', blocks: 'Loading the offices', ground: 'Loading the gardens', roads: 'Loading the roads', landmarks: 'Loading the neighbours', city: 'Loading the city', trees: 'Loading the trees' };
const twice = async (f) => { try { return await f(); } catch { await new Promise((r) => setTimeout(r, 1500)); return f(); } };
const get = (f) => twice(async () => { const r = await fetch(model(f)); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r; });
const progress = {};
const bar = () => { $('bar').value = Object.values(progress).reduce((a, b) => a + b, 0) / Object.values(info.bytes).reduce((a, b) => a + b, 0); };
async function part(file) {
  const all = info.bytes[file + '.glb'];
  try {
    return (await twice(() => new Promise((ok, no) => loader.load(model(file + '.glb'), ok, (e) => { progress[file] = Math.min(e.loaded, all); bar(); }, no)))).scene;
  } catch (e) {
    console.error(file, e);
    return null;
  } finally {
    progress[file] = all;
    bar();
  }
}
// what stops people on foot: the drawn meshes themselves, except loose plants
const solids = [];
function solid(m) {
  const p = m.geometry.attributes.position, a = p.isInterleavedBufferAttribute ? p.data.array : p.array, unit = p.normalized ? 1 / (2 ** (a.BYTES_PER_ELEMENT * 8 - 1) - 1) : 1, e = m.matrix.elements, scale = [e[0] * unit, e[5] * unit, e[10] * unit], offset = [e[12], e[13], e[14]];
  m.geometry.computeBoundingBox();
  const b = m.geometry.boundingBox.clone().applyMatrix4(m.matrix);
  return new Solid({ array: a, stride: p.isInterleavedBufferAttribute ? p.data.stride : 3, first: p.offset ?? 0, scale, offset, index: m.geometry.index.array, box: [...b.min, ...b.max] });
}
function add(file, root, shadow) {
  for (const m of [...root.children]) {
    const [, kind, loose] = m.name.split('|');
    m.material = materials[kind];
    m.castShadow = shadow && kind !== 'clear' && kind !== 'glow';
    m.receiveShadow = file !== 'city' && kind !== 'glow';
    m.updateMatrix();
    m.matrixAutoUpdate = false;
    if (loose !== 'soft' && kind !== 'land') solids.push(solid(m));
    world.add(m);
  }
  renderer.shadowMap.needsUpdate = true;
  wake();
}
async function load() {
  info = await (await get('scene.json')).json();
  [level, tops] = await Promise.all(['level.bin', 'tops.bin'].map(async (f) => new Int16Array(await (await get(f)).arrayBuffer())));
  for (const [n, b] of Object.entries(info.boxes)) if (!/^(Ground|Road|City|Plaza|Landmarks)/.test(n)) boxes.push(new THREE.Box3(new THREE.Vector3(...b.slice(0, 3)), new THREE.Vector3(...b.slice(3))));
  addNames();
  const order = ['terrain', 'towers', 'plaza', 'blocks', 'ground', 'roads', 'landmarks', 'city', 'trees'], shadow = Object.fromEntries(info.packs.map((p) => [p.file, p.shadow]));
  // two downloads at a time, shown in order
  const jobs = order.map(() => null), done = order.map((_, i) => new Promise((r) => { jobs[i] = r; }));
  let next = 0, missing = 0;
  const pull = async () => { while (next < order.length) { const i = next++; jobs[i](await part(order[i])); } };
  pull();
  pull();
  for (const [i, file] of order.entries()) {
    $('loading-text').textContent = TEXT[file];
    const root = await done[i];
    try {
      if (!root) throw new Error('not loaded');
      if (file === 'trees') { trees = await makeTrees(root, info, materials, small); scene.add(trees.group); renderer.shadowMap.needsUpdate = true; wake(); } else add(file, root, !!shadow[file]);
    } catch (e) {
      console.error(file, e);
      missing++;
    }
    if (file === 'towers') makeSigns(info.signs).then((s) => { scene.add(s); wake(); }, (e) => console.error('signs', e));
  }
  const solid3 = new World(solids, info.trees);
  garage = makeGarage({ scene, camera, world: solid3, info, materials, load: (file) => twice(() => loader.loadAsync(model(file + '.glb'))).then((g) => g.scene, (e) => { console.warn(file, e); return null; }), wake });
  walk = makeWalk({ canvas, camera, calm, world: solid3, garage, menu: openGarage });
  fillGarage();
  $('walk').disabled = false;
  $('loading').classList.add('done');
  ready = true;
  document.documentElement.dataset.ready = 'true';
  if (missing) notice('Part of the model didn’t load. Check your connection and reload the page.');
}

// ---- the browser may take the graphics memory away and usually gives it back
let waiting = 0;
canvas.addEventListener('webglcontextlost', (e) => {
  e.preventDefault();
  lost = true;
  waiting = setTimeout(() => notice('The browser stopped the 3D picture. Reload the page, or open it on a computer if this keeps happening.'), 4000);
});
canvas.addEventListener('webglcontextrestored', () => {
  clearTimeout(waiting);
  $('notice').hidden = true;
  lost = false;
  restore();
  renderer.shadowMap.needsUpdate = true;
  wake();
});

addEventListener('resize', resize);
resize();
show(location.hash.slice(1), true);
requestAnimationFrame(frame);
load().catch((e) => {
  console.error(e);
  notice('The model didn’t load. Check your connection and reload the page.');
});
if (import.meta.env.DEV || location.search.includes('debug')) window.ifm = { camera, controls, renderer, scene, wake, show, ground, roof, THREE, get walk() { return walk; }, get garage() { return garage; }, state: () => ({ mode, sharp, moving, flight: !!flight, average }) };
