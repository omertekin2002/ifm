import { createHash } from 'node:crypto';
import fs from 'node:fs';

const dir = new URL('./public/model/', import.meta.url), hash = createHash('sha256');
for (const f of fs.readdirSync(dir).sort()) hash.update(f).update(fs.readFileSync(new URL(f, dir)));

// Relative paths, so that the page also works under /ifm/ on GitHub Pages.
export default {
  base: './',
  define: { __MODEL_VERSION__: JSON.stringify(hash.digest('hex').slice(0, 10)) },
  build: { target: 'es2022', chunkSizeWarningLimit: 900 },
};
