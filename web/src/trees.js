import * as THREE from 'three';
import { model } from './files.js';

// 2,197 trees as instances: full meshes near the camera, a simple trunk and a few larger leaf cards further away.
export async function makeTrees(root, info, materials, small) {
  const NEAR = small ? 60 : 110, group = new THREE.Group(), kinds = [], maps = {}, loader = new THREE.TextureLoader();
  await Promise.all([...new Set(Object.values(info.treeLooks).map((l) => l.atlas))].map(async (a) => {
    maps[a] = await loader.loadAsync(model(a + '.webp'));
    Object.assign(maps[a], { colorSpace: THREE.SRGBColorSpace, flipY: false, anisotropy: 4 });
  }));
  const leaf = {};
  for (const a in maps) {
    leaf[a] = new THREE.MeshLambertMaterial({ color: new THREE.Color().setRGB(1.3, 1.18, 1.3), map: maps[a], alphaTest: a === 'twig' ? 0.3 : 0.42, side: THREE.DoubleSide });
    // both sides of a leaf get the light of the crown's outside
    leaf[a].onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'))
        // smaller texture sizes average leaves with gaps: make up for it, or crowns thin out with distance
        .replace('#include <map_fragment>', `#include <map_fragment>
          { vec2 t = vMapUv * vec2(textureSize(map, 0)); float lod = .5 * log2(max(dot(dFdx(t), dFdx(t)), dot(dFdy(t), dFdy(t)))); diffuseColor.a *= 1. + max(0., lod) * .4; }`); };
  }
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), p = new THREE.Vector3(), s = new THREE.Vector3();
  for (const [name, list] of Object.entries(info.trees)) {
    const n = list.length / 5, look = info.treeLooks[name], part = (k) => root.children.find((c) => c.name === `${name}|${k}`);
    const bark = new THREE.MeshLambertMaterial({ color: new THREE.Color(`rgb(${look.wood})`) });
    const make = (k, mat) => {
      const src = part(k), g = src.geometry; src.updateMatrix();
      const i = new THREE.InstancedMesh(g, mat, n);
      Object.assign(i, { count: 0, frustumCulled: false, castShadow: true, receiveShadow: !k.startsWith('far') });
      i.userData.fix = src.matrix.clone();                 // undoes the quantisation of the packed mesh
      group.add(i);
      return i;
    };
    const mats = [];
    for (let i = 0; i < n; i++) {
      const [x, y, z, k, a] = list.slice(i * 5, i * 5 + 5);
      mats.push({ x, z, y, m: m.compose(p.set(x, y, z), q.setFromAxisAngle(up, a), s.setScalar(k)).clone() });
    }
    kinds.push({ mats, wood: make('wood', bark), leaves: make('leaves', leaf[look.atlas]), far: make('far', leaf[look.atlas]), farwood: make('farwood', bark) });
  }
  const last = new THREE.Vector3(1e9, 0, 0);
  function update(eye) {
    if (last.distanceTo(eye) < 12) return;
    last.copy(eye);
    for (const k of kinds) {
      let a = 0, b = 0;
      for (const t of k.mats) {
        if (Math.hypot(t.x - eye.x, t.y - eye.y, t.z - eye.z) < NEAR) {
          k.wood.setMatrixAt(a, m.multiplyMatrices(t.m, k.wood.userData.fix));
          k.leaves.setMatrixAt(a++, m.multiplyMatrices(t.m, k.leaves.userData.fix));
        } else {
          k.farwood.setMatrixAt(b, m.multiplyMatrices(t.m, k.farwood.userData.fix));
          k.far.setMatrixAt(b++, m.multiplyMatrices(t.m, k.far.userData.fix));
        }
      }
      k.wood.count = k.leaves.count = a;
      k.far.count = k.farwood.count = b;
      for (const i of [k.wood, k.leaves, k.far, k.farwood]) i.instanceMatrix.needsUpdate = true;
    }
  }
  // the second pass of a street-level picture only needs what stands close by
  const closeOnly = (yes) => { for (const k of kinds) k.far.visible = k.farwood.visible = !yes; };
  return { group, update, closeOnly };
}
