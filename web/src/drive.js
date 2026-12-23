import * as THREE from 'three';
import { Body } from './body.js';
import { Car } from './car.js';
import { CARS } from './cars.js';
import { makeEngine } from './engine.js';

// Cars on the page: loading one, drawing it, and the camera behind it. Only the picked car is ever downloaded.
export function makeGarage({ scene, camera, world, info, materials, load, wake }) {
  const engine = makeEngine(), have = CARS.filter((c) => info.cars?.[c.id]), eye = Object.assign(new Body(world.probe()), { radius: 0.25, low: -0.2, high: 0.2 });
  let car = null, look = null, far = 6.4, room = 6.4, checked = 0, inside = false, riding = false, soft = null;
  const env = materials.glass.envMap, std = (o) => new THREE.MeshStandardMaterial({ vertexColors: true, metalness: 0, roughness: 0.9, envMap: env, envMapIntensity: 0.25, ...o });
  // in the page's own list, so that reflections come back after a lost graphics context
  Object.assign(materials, {
    carPaint: std({ roughness: 0.22, metalness: 0.35, envMapIntensity: 0.75 }), carMatte: std({}), carMetal: std({ roughness: 0.3, metalness: 0.6, envMapIntensity: 0.8 }),
    carGlass: std({ roughness: 0.06, metalness: 0.2, envMapIntensity: 0.8, transparent: true, depthWrite: false }), carGlow: new THREE.MeshBasicMaterial({ vertexColors: true }),
  });
  // the shadow map is drawn once for the whole campus, so the car brings a soft patch of its own
  function patch(shape) {
    const c = document.createElement('canvas'), g = c.getContext('2d');
    c.width = c.height = 64;
    const im = g.createImageData(64, 64), fall = (v) => Math.min(1, Math.max(0, (1 - Math.abs(v)) / 0.34));
    for (let i = 0; i < 4096; i++) im.data[i * 4 + 3] = 165 * fall(((i % 64) - 31.5) / 32) * fall(((i >> 6) - 31.5) / 32);
    g.putImageData(im, 0, 0);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(shape.max[0] - shape.min[0] + 0.7, 2.5).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }));
    m.position.set((shape.max[0] + shape.min[0]) / 2, 0.03, 0);
    return m;
  }
  async function build(spec) {
    const shape = info.cars[spec.id], root = await load(`car-${spec.id}`);
    if (!root) return null;
    const group = new THREE.Group(), body = new THREE.Group(), wheels = [], tail = materials.carPaint.clone();
    Object.assign(tail, { emissive: new THREE.Color(0xff2010), emissiveIntensity: 0 });
    const turned = root.children.filter((m) => m.name.startsWith('wheel|'));
    for (const m of [...root.children]) { const kind = m.name.split('|')[1]; m.material = kind === 'Tail' ? tail : materials['car' + kind]; m.receiveShadow = kind !== 'Glow' && kind !== 'Glass'; if (!turned.includes(m)) body.add(m); }
    for (const [i, w] of ['FL', 'FR', 'RL', 'RR'].entries()) {
      const hub = new THREE.Group(), spin = new THREE.Group(), p = shape.wheels[w];
      for (const m of turned) spin.add(m.clone());
      hub.position.set(...p);
      hub.add(spin);
      group.add(hub);
      wheels.push({ hub, spin, y: p[1], left: i % 2 === 0, front: i < 2 });
    }
    group.add(body, patch(shape));
    return { spec, car: new Car(world, spec, shape), group, body, wheels, tail };
  }
  const q = new THREE.Quaternion(), up = new THREE.Vector3(), fwd = new THREE.Vector3(), side = new THREE.Vector3(), basis = new THREE.Matrix4();
  function draw() {
    const { car: c, group, body, wheels, tail } = look, cs = Math.cos(c.turn), sn = Math.sin(c.turn);
    fwd.set(cs, c.slope, -sn).normalize();
    side.set(sn, c.tilt, cs);
    up.crossVectors(side, fwd).normalize();
    side.crossVectors(fwd, up);
    group.position.set(c.x, c.y, c.z);
    group.quaternion.setFromRotationMatrix(basis.makeBasis(fwd, up, side));
    body.rotation.set(-c.sway * 0.035, 0, c.nod * 0.022);
    for (const [i, w] of wheels.entries()) {
      w.hub.position.y = w.y + c.drop[i];
      w.hub.rotation.y = (w.front ? (-c.angle * Math.PI) / 180 : 0) + (w.left ? Math.PI : 0);
      w.spin.rotation.z = w.left ? c.roll : -c.roll;
    }
    tail.emissiveIntensity = c.braking && riding ? 1.6 : 0;
  }

  return {
    have, engine,
    get riding() { return riding; },
    get car() { return car; },
    get name() { return look?.spec.name; },
    close: (b) => car && !riding && Math.hypot(b.x - car.x, b.z - car.z) < 4.2 && Math.abs(b.y - car.y) < 2.5,
    // Brings a car to somebody. 'ok', 'room' or 'net'
    async bring(id, x, y, z, yaw) {
      const spec = have.find((c) => c.id === id);
      if (look?.spec.id !== id) {
        const next = await build(spec);
        if (!next) return 'net';
        if (look) scene.remove(look.group);
        look = next;
      }
      const before = car === look.car && [car.x, car.y, car.z, car.turn];
      car = look.car;
      const found = car.park(x, y, z, yaw + Math.PI / 2);
      if (!found && before) car.place(...before);
      if (!found && !before) { scene.remove(look.group); look = car = null; wake(); return 'room'; }
      scene.add(look.group);
      draw();
      wake();
      return found ? 'ok' : 'room';
    },
    board() { riding = true; room = far; inside = false; engine.wake(); engine.run(true, look.spec.voice); },
    // Where somebody ends up who gets out
    alight(body) {
      riding = false;
      engine.run(false);
      if (!car) return;
      car.vx = car.vz = car.spin = 0;
      draw();
      for (const [a, b] of [[0.2, -1.5], [0.2, 1.5], [-3.2, 0], [3.2, 0]]) { const [x, z] = car.spot(a, b), h = world.drop(x, z, car.y + 0.9); if (h > car.y - 1.2 && body.free(x, h, z)) { body.place(x, h, z); return; } }
      body.place(car.x, car.y + 1.45, car.z);
    },
    view() { inside = !inside; },
    drive(dt, input) {
      const { x, y, z, turn, angle, braking, drop } = car, d0 = drop[0];
      car.move(dt, input);
      engine.update(dt, car.kmh, Math.abs(input.throttle));
      draw();
      if (Math.abs(car.x - x) + Math.abs(car.y - y) + Math.abs(car.z - z) + Math.abs(car.turn - turn) + Math.abs(car.angle - angle) + Math.abs(drop[0] - d0) > 1e-4 || braking !== car.braking) wake();
    },
    // Camera: yaw and pitch as for walking. Comes closer when a wall is in the way
    follow(dt, yaw, pitch) {
      if (inside) {
        look.group.updateMatrixWorld();
        camera.position.set(...look.spec.eye).applyMatrix4(look.group.matrixWorld);
        soft = null;
        return;
      }
      far = 6.2 + Math.min(1.6, car.kmh * 0.012);
      soft = soft === null ? car.y : soft + (car.y - soft) * (1 - Math.exp(-dt * 9));
      const cp = Math.cos(pitch), dx = Math.sin(yaw) * cp, dy = -Math.sin(pitch), dz = Math.cos(yaw) * cp, top = soft + 1.55;
      checked -= dt;
      if (checked <= 0) {
        checked = 0.05;
        let free = far;
        for (let t = 1.2; t <= far + 0.3; t += 0.6) { const x = car.x + dx * t, y = top + dy * t, z = car.z + dz * t; Object.assign(eye, { x, y, z }); eye.push(); if (Math.hypot(eye.x - x, eye.z - z) > 0.03 || eye.between(x, y, z, y - 0.15, y + 0.15) !== Infinity) { free = Math.max(1.6, t - 0.6); break; } }
        room = free;
      }
      const now = this.reach ?? far;
      this.reach = room < now ? now + (room - now) * (1 - Math.exp(-dt * 16)) : now + (Math.min(room, far) - now) * (1 - Math.exp(-dt * 2.5));
      camera.position.set(car.x + dx * this.reach, top + dy * this.reach, car.z + dz * this.reach);
      const ground = eye.support(camera.position.x, camera.position.y, camera.position.z, camera.position.y + 0.8);
      camera.position.y = Math.max(camera.position.y, ground + 0.35);
    },
  };
}
