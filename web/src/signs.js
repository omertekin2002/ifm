import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// All lettering in one texture, one flat panel per sign.
export async function makeSigns(signs) {
  await document.fonts.load('700 40px Montserrat', 'AĞİŞÇÖÜığşçöü').catch(() => {});      // else drawn in the system font
  const S = 2048, c = document.createElement('canvas'), g = c.getContext('2d');
  c.width = c.height = S;
  const seen = new Map(), parts = { lit: [], glow: [] };
  let x = 0, y = 0, row = 0;
  for (const s of [...signs].sort((a, b) => rowsOf(b) - rowsOf(a))) {
    const key = [s.text, s.color, (s.w / s.h).toFixed(2)].join('|');
    if (!seen.has(key)) {
      const lines = s.text.split('\n');
      let h = (lines.length > 4 ? 32 : 64) * lines.length, w = (h * s.w) / s.h;
      const k = Math.min(1, 640 / w);
      h = Math.ceil(h * k);
      w = Math.ceil(w * k);
      if (x + w > S) { x = 0; y += row + 4; row = 0; }
      g.fillStyle = `rgb(${s.color})`;
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      let size = (h / lines.length) * 0.95;
      g.font = `700 ${size}px Montserrat, sans-serif`;
      size *= Math.min(1, (w * 0.98) / Math.max(...lines.map((t) => g.measureText(t).width)));
      g.font = `700 ${size}px Montserrat, sans-serif`;
      lines.forEach((t, i) => g.fillText(t, x + w / 2, y + (h * (i + 0.54)) / lines.length));
      seen.set(key, [x, y, w, h]);
      x += w + 4;
      row = Math.max(row, h);
    }
    const [u, v, w, h] = seen.get(key), q = new THREE.PlaneGeometry(s.w, s.h), uv = q.attributes.uv;
    for (let i = 0; i < 4; i++) uv.setXY(i, (u + uv.getX(i) * w) / S, 1 - (v + (1 - uv.getY(i)) * h) / S);
    q.rotateY(Math.atan2(s.n[0], s.n[1])).translate(s.pos[0] + s.n[0] * 0.04, s.pos[1], s.pos[2] + s.n[1] * 0.04);
    parts[s.glow ? 'glow' : 'lit'].push(q);
  }
  if (y + row > S) console.warn('sign texture is full');
  const map = new THREE.CanvasTexture(c);
  Object.assign(map, { colorSpace: THREE.SRGBColorSpace, anisotropy: 8 });
  const group = new THREE.Group(), o = { map, alphaTest: 0.35, transparent: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 };
  if (parts.lit.length) group.add(new THREE.Mesh(mergeGeometries(parts.lit), new THREE.MeshLambertMaterial({ ...o, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 0.25 })));
  if (parts.glow.length) group.add(new THREE.Mesh(mergeGeometries(parts.glow), new THREE.MeshBasicMaterial(o)));
  return group;
}
const rowsOf = (s) => s.text.split('\n').length;
