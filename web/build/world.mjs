// Loads the packed model in Node, for the tests of the walking physics.
import { NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs';
import { World, Solid } from '../src/body.js';
export async function loadWorld() {
  const dir = new URL('../public/model/', import.meta.url), info = JSON.parse(fs.readFileSync(new URL('scene.json', dir)));
  await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization]).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), solids = [], soft = [];
  for (const f of ['terrain', ...info.packs.map((p) => p.file)]) for (const node of (await io.read(new URL(f + '.glb', dir).pathname)).getRoot().listNodes()) {
    if (!node.getMesh()) continue;
    const p = node.getMesh().listPrimitives()[0], a = p.getAttribute('POSITION'), array = a.getArray(), unit = a.getNormalized() ? 1 / (2 ** (array.BYTES_PER_ELEMENT * 8 - 1) - 1) : 1, offset = node.getTranslation(), scale = node.getScale().map((v) => v * unit), box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
    for (let i = 0; i < array.length; i++) { const k = i % 3, v = array[i] * scale[k] + offset[k]; box[k] = Math.min(box[k], v); box[k + 3] = Math.max(box[k + 3], v); }
    const s = new Solid({ array, stride: 3, first: 0, scale, offset, index: p.getIndices().getArray(), box });
    s.name = node.getName();
    if (!s.name.includes('|land|')) (s.name.split('|')[2] === 'soft' ? soft : solids).push(s);           // as in main.js
  }
  return { info, solids, soft, world: new World(solids, info.trees) };
}
