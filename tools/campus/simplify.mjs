// node simplify.mjs IN.json OUT.json   thins meshes out: [{pos, nrm, idx, target, error}] -> [{idx}], keeping outlines and shading (meshoptimizer)
import fs from 'node:fs';
import { MeshoptSimplifier as S } from '../../web/node_modules/meshoptimizer/index.js';
await S.ready;
const [, , src, out] = process.argv, L = JSON.parse(fs.readFileSync(src));
const R = L.map((m) => {
  const idx = new Uint32Array(m.idx), pos = new Float32Array(m.pos), nrm = new Float32Array(m.nrm), want = Math.min(idx.length, Math.round(m.target) * 3);
  if (want >= idx.length) return { idx: m.idx };
  const [r, e] = S.simplifyWithAttributes(idx, pos, 3, nrm, 3, [0.35, 0.35, 0.35], null, want, m.error, ['Prune']);
  console.log(m.name, idx.length / 3, '->', r.length / 3, 'error', e.toFixed(4));
  return { idx: Array.from(r) };
});
fs.writeFileSync(out, JSON.stringify(R));
