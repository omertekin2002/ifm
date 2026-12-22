// Compresses web/.raw (written by convert.py) into web/public/model.
import { NodeIO, Logger } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { dedup, prune, quantize, reorder } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs';
import path from 'node:path';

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
// sizes for the loading bar: the browser can't know them, because the server compresses the files on the way
const scene = JSON.parse(fs.readFileSync(out + 'scene.json', 'utf8'));
scene.bytes = {};
for (const f of fs.readdirSync(out)) { const n = fs.statSync(out + f).size; total += n; if (f.endsWith('.glb')) scene.bytes[f] = n; console.log(f.padEnd(18), (n / 1e6).toFixed(2), 'MB'); }
fs.writeFileSync(out + 'scene.json', JSON.stringify(scene));
// licences of what the page ships
const text = (f) => fs.readFileSync(new URL('../node_modules/' + f, import.meta.url), 'utf8').trim();
fs.writeFileSync(new URL('../public/licenses.txt', import.meta.url), [['three.js', 'three/LICENSE'], ['meshoptimizer', 'meshoptimizer/LICENSE.md'], ['Montserrat font', '@fontsource/montserrat/LICENSE']].map(([n, f]) => `${n}\n${'='.repeat(n.length)}\n\n${text(f)}\n`).join('\n\n'));
console.log('total', (total / 1e6).toFixed(1), 'MB');
