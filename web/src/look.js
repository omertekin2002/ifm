import * as THREE from 'three';
import { model } from './files.js';

const HAZE = new THREE.Color(0xc4d5e2), TOP = new THREE.Color(0x5e93c4), LOW = new THREE.Color(0xb7c8cf);

// Sky dome: haze at the horizon, so that the edge of the modelled ground fades away.
export function makeSky(scene, sun) {
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false, toneMapped: false,
    uniforms: { top: { value: TOP }, haze: { value: HAZE }, low: { value: LOW }, sun: { value: sun } },
    vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }',
    fragmentShader: `uniform vec3 top, haze, low, sun; varying vec3 d;
      void main() { vec3 n = normalize(d); float h = n.y;
        vec3 c = h > 0. ? mix(haze, top, pow(min(h * 1.25, 1.), .62)) : mix(haze, low, min(-h * 5., 1.));
        c += vec3(1., .93, .8) * (.22 * pow(max(dot(n, sun), 0.), 24.) + smoothstep(.9994, .9997, dot(n, sun)));
        gl_FragColor = vec4(c, 1.);
        #include <colorspace_fragment>
      }`,
  });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(100, 32, 20), material);
  sky.name = 'sky';
  sky.frustumCulled = false;
  sky.renderOrder = -10;
  scene.add(sky);
  scene.fog = new THREE.Fog(HAZE, 700, 3300);
  return material;
}

// Fine grain in world space, fading with distance: flat colours look like plastic close up.
// calm: 1 keeps the colour, less takes saturation out (the greens were tuned for Roblox's duller light)
function grain(material, amount, size, calm = 1) {
  material.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWorld;').replace('#include <project_vertex>', '#include <project_vertex>\nvWorld = (modelMatrix * vec4(transformed, 1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vWorld;
      float h3(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float n3(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
        return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + 1.), f.x), f.y), f.z); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      { float far = length(vWorld - cameraPosition), a = ${amount.toFixed(3)};
        float g = (n3(vWorld * ${(1 / size).toFixed(3)}) - .5) * smoothstep(${(size * 900).toFixed(1)}, ${(size * 250).toFixed(1)}, far) + (n3(vWorld * ${(0.11 / size).toFixed(4)}) - .5) * .7;
        diffuseColor.rgb *= 1. + g * a;
        diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(.2126, .7152, .0722))), diffuseColor.rgb, ${calm.toFixed(2)}); }`);
  };
  material.customProgramCacheKey = () => `grain${amount}/${size}/${calm}`;
  return material;
}

export function makeMaterials(renderer, sky, onChange) {
  // reflections for glass: the same sky
  const room = new THREE.Scene(), dome = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 20), sky);
  room.add(dome);
  const reflect = () => { const p = new THREE.PMREMGenerator(renderer), t = p.fromScene(room, 0.02).texture; p.dispose(); return t; };
  const env = reflect();
  const std = (o) => new THREE.MeshStandardMaterial({ vertexColors: true, metalness: 0, roughness: 0.92, shadowSide: THREE.DoubleSide, ...o });
  const terrain = grain(std({ vertexColors: false, color: 0x68863a, roughness: 1 }), 0.4, 0.5, 0.66);
  // plain green until the picture of the ground has arrived, or if it never does
  new THREE.TextureLoader().load(model('cover.webp'), (map) => {
    Object.assign(map, { colorSpace: THREE.SRGBColorSpace, flipY: false, anisotropy: 8 });
    Object.assign(terrain, { map, needsUpdate: true });
    terrain.color.set(0xffffff);
    onChange();
  }, undefined, (e) => console.warn('cover.webp', e));
  const materials = {
    matte: grain(std({}), 0.1, 0.5),
    green: grain(std({ roughness: 1 }), 0.45, 0.3, 0.66),
    foliage: grain(std({ roughness: 1 }), 0.6, 1.6, 0.66),
    metal: std({ roughness: 0.55, metalness: 0.15, envMap: env, envMapIntensity: 0.4 }),
    glass: std({ roughness: 0.3, metalness: 0.1, envMap: env, envMapIntensity: 0.8 }),
    clear: std({ roughness: 0.08, envMap: env, envMapIntensity: 0.9, transparent: true, depthWrite: false }),
    glow: new THREE.MeshBasicMaterial({ vertexColors: true }),
    land: grain(std({ roughness: 1 }), 0.4, 0.5, 0.66),
    terrain,
  };
  // after a lost graphics context the reflections have to be drawn again
  const restore = () => { const t = reflect(); for (const m of Object.values(materials)) if (m.envMap) m.envMap = t; };
  return { materials, restore };
}
