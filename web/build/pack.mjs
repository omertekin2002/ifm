// Compresses web/.raw (written by convert.py) into web/public/model.
import { Document, NodeIO, Logger } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { dedup, prune, quantize, reorder } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs';
import path from 'node:path';
import { CARS } from '../src/cars.js';

const raw = new URL('../.raw/', import.meta.url).pathname, out = new URL('../public/model/', import.meta.url).pathname;
fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization]).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

let total = 0;
for (const f of fs.readdirSync(raw).sort()) {
  if (f.endsWith('.glb')) {
    const doc = await io.read(raw + f);
    doc.setLogger(new Logger(Logger.Verbosity.ERROR));
    for (const node of doc.getRoot().listNodes()) {
      if (!node.getName().endsWith('|farwood')) continue;         // trunks of distant trees
      const p = node.getMesh().listPrimitives()[0], pos = new Float32Array(p.getAttribute('POSITION').getArray()), index = new Uint32Array(p.getIndices().getArray());
      const [less] = MeshoptSimplifier.simplifySloppy(index, pos, 3, null, 3 * 130, 0.2);
      p.getIndices().setArray(new Uint32Array(less));
      if (less.length < 30) throw new Error('trunk lost: ' + node.getName());
    }
    // 16 bits keep positions within a centimetre: façade layers sit only a few centimetres apart
    await doc.transform(dedup(), prune(), reorder({ encoder: MeshoptEncoder }), quantize({ quantizePosition: 16, quantizeNormal: 8, quantizeColor: 16, quantizeTexcoord: 12 }));
    doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
    await io.write(out + f, doc);
  } else if (f === 'cover.png') await sharp(raw + f).webp({ quality: 82 }).toFile(out + 'cover.webp');
  else if (f.endsWith('.png')) await sharp(raw + f).resize(1024, 1024, { fit: 'inside', withoutEnlargement: true }).webp({ quality: 80, alphaQuality: 90 }).toFile(out + path.basename(f, '.png') + '.webp');
  else fs.copyFileSync(raw + f, out + f);
}
// cars: body and one wheel, merged into one mesh per look with the colour stored per vertex
const LOOK = { Paint: 'Paint', PaintDark: 'Paint', Cap: 'Paint', Rim: 'Paint', Glass: 'Glass', LightClear: 'Glass', TailLight: 'Glass', DRL: 'Glow', TailGlow: 'Tail', Chrome: 'Metal', Metal: 'Metal', Disc: 'Metal', Hub: 'Paint' }, linear = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const garage = {}, stock = new URL('../../studio/uploads/vehicles/', import.meta.url).pathname;
for (const { id, draft, paint } of CARS) {
  if (draft) continue;
  const doc = new Document(), buffer = doc.createBuffer(), root = doc.createScene();
  doc.setLogger(new Logger(Logger.Verbosity.ERROR));
  const info = JSON.parse(fs.readFileSync(`${stock}${id}.json`)), min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9];
  for (const [part, file] of [['body', id], ['wheel', id + 'Wheel']]) {
    const { materials } = JSON.parse(fs.readFileSync(`${stock}${file}.json`)), groups = {};
    for (const node of (await io.read(`${stock}${file}.glb`)).getRoot().listNodes()) {
      const key = node.getName().split('_')[1], m = materials[key], p = node.getMesh().listPrimitives()[0], t = node.getTranslation(), g = (groups[LOOK[key] ?? 'Matte'] ??= { pos: [], nrm: [], col: [], idx: [] }), base = g.pos.length / 3, pos = p.getAttribute('POSITION').getArray(), rgba = [...(key === 'Paint' && paint ? paint : m.color).map(linear), 1 - m.transparency];
      for (let i = 0; i < pos.length; i += 3) { for (let k = 0; k < 3; k++) { const v = pos[i + k] + t[k]; g.pos.push(v); if (part === 'body' && key === 'Paint') { min[k] = Math.min(min[k], v); max[k] = Math.max(max[k], v); } } g.col.push(...rgba); }
      for (const v of p.getAttribute('NORMAL').getArray()) g.nrm.push(v);
      for (const i of p.getIndices().getArray()) g.idx.push(i + base);
    }
    for (const [look, g] of Object.entries(groups)) {
      const attribute = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buffer);
      root.addChild(doc.createNode(`${part}|${look}`).setMesh(doc.createMesh().addPrimitive(doc.createPrimitive().setAttribute('POSITION', attribute('VEC3', new Float32Array(g.pos))).setAttribute('NORMAL', attribute('VEC3', new Float32Array(g.nrm))).setAttribute('COLOR_0', attribute('VEC4', new Float32Array(g.col))).setIndices(attribute('SCALAR', new Uint32Array(g.idx))))));
    }
  }
  await doc.transform(dedup(), reorder({ encoder: MeshoptEncoder }), quantize({ quantizePosition: 16, quantizeNormal: 10, quantizeColor: 8 }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(`${out}car-${id}.glb`, doc);
  garage[id] = { wheels: info.wheels, radius: info.radius, min, max };
}
// sizes for the loading bar: the browser can't know them, because the server compresses the files on the way
const scene = JSON.parse(fs.readFileSync(out + 'scene.json', 'utf8'));
scene.bytes = {};
scene.cars = garage;
for (const f of fs.readdirSync(out)) { const n = fs.statSync(out + f).size; total += n; if (f.endsWith('.glb') && !f.startsWith('car-')) scene.bytes[f] = n; console.log(f.padEnd(18), (n / 1e6).toFixed(2), 'MB'); }
fs.writeFileSync(out + 'scene.json', JSON.stringify(scene));
// licences of what the page ships
const credit = '\n\nGreen car (car-Bmw420i.glb)\n===========================\n\nChanged from "2021 BMW 430i xDrive Coupé (4-Series)" by Ddiaz Design (https://sketchfab.com/ddiaz-design), licensed under\nCC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/): repainted, simplified, badges removed. The changed model is\nunder the same licence.\n\n\nEngine sound\n============\n\nCut from "Car Engine Loop 96kHz, 4s" by qubodup (https://opengameart.org/content/car-engine-loop-96khz-4s), licensed under\nCC BY 3.0 (https://creativecommons.org/licenses/by/3.0/).\n';
const text = (f) => fs.readFileSync(new URL('../node_modules/' + f, import.meta.url), 'utf8').trim();
fs.writeFileSync(new URL('../public/licenses.txt', import.meta.url), [['three.js', 'three/LICENSE'], ['meshoptimizer', 'meshoptimizer/LICENSE.md'], ['Montserrat font', '@fontsource/montserrat/LICENSE']].map(([n, f]) => `${n}\n${'='.repeat(n.length)}\n\n${text(f)}\n`).join('\n\n') + credit);
console.log('total', (total / 1e6).toFixed(1), 'MB');
