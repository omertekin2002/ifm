// Runs the tests of the web page and keeps their complete output: npm test [name ...]     Needs `npm run pack` and `npm run build` first.
// Names: walk, car, page, desktop, phone, extra, drive. Two run side by side if 3 GB of memory is available, otherwise one at a time.
// `page` always runs alone: it measures speed, and other work on the graphics chip would make it fail.
// Full output is in web/.test-logs/NAME.log, so nobody has to run a test again to read it. Failures are printed here too.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium } from 'playwright';

const web = new URL('..', import.meta.url).pathname, logs = web + '.test-logs/';
const TESTS = { walk: ['walk.test.mjs'], car: ['car.test.mjs'], page: ['test.mjs'], desktop: ['explore.test.mjs', 'desktop'], phone: ['explore.test.mjs', 'phone'], extra: ['explore.test.mjs', 'extra'], drive: ['explore.test.mjs', 'drive'] };
const PLAIN = ['walk', 'car'], names = process.argv.slice(2), wanted = names.length ? names : Object.keys(TESTS);
for (const n of wanted) if (!TESTS[n]) { console.error(`no test ${n}; there are ${Object.keys(TESTS).join(', ')}`); process.exit(2); }

// Playwright's own browser, or else the newest one in its folder (another version may be installed)
function browser() {
  if (process.env.CHROMIUM || fs.existsSync(chromium.executablePath())) return process.env.CHROMIUM;
  const dir = process.env.PLAYWRIGHT_BROWSERS_PATH ?? path.join(os.homedir(), '.cache/ms-playwright');
  const found = (fs.existsSync(dir) ? fs.readdirSync(dir) : []).filter((d) => /^chromium-\d+$/.test(d)).sort((a, b) => b.slice(9) - a.slice(9)).flatMap((d) => fs.readdirSync(path.join(dir, d)).map((s) => path.join(dir, d, s, 'chrome'))).find((f) => fs.existsSync(f));
  if (!found) { console.error('no Chromium found: run npx playwright install chromium, or set CHROMIUM'); process.exit(2); }
  return found;
}
const needsBrowser = wanted.some((n) => !PLAIN.includes(n)), CHROMIUM = needsBrowser ? browser() : undefined;
if (needsBrowser && !fs.existsSync(web + 'dist/index.html')) { console.error('web/dist is missing: run npm run build first'); process.exit(2); }

fs.mkdirSync(logs, { recursive: true });
let bad = 0;
const run = (name) => new Promise((done) => {
  const [file, only] = TESTS[name], t0 = Date.now(), out = fs.openSync(`${logs}${name}.log`, 'w');
  const child = spawn(process.execPath, [`build/${file}`], { cwd: web, stdio: ['ignore', out, out], env: { ...process.env, ...(only && { ONLY: only }), ...(CHROMIUM && { CHROMIUM }) } });
  child.on('close', (code, signal) => {
    fs.closeSync(out);
    const lines = fs.readFileSync(`${logs}${name}.log`, 'utf8').split('\n'), passed = lines.filter((l) => l.startsWith('ok ')).length, failed = lines.filter((l) => l.startsWith('FAIL'));
    const good = code === 0;
    if (!good) bad++;
    console.log(`${good ? 'ok  ' : 'FAIL'} ${name.padEnd(8)} ${passed} checks passed, ${failed.length} failed, ${((Date.now() - t0) / 1000).toFixed(0)} s${good ? '' : `   (${signal ?? 'exit code ' + code}, web/.test-logs/${name}.log)`}`);
    // a crash has no FAIL line: show how it ended
    if (!good) console.log((failed.length ? failed : lines.filter(Boolean).slice(-12)).map((l) => '     ' + l).join('\n'));
    done();
  });
});
// (os.freemem counts reclaimable memory as free on Linux)
const together = async (list) => { const left = [...list], next = async () => { while (left.length) await run(left.shift()); }; await Promise.all(Array.from({ length: os.freemem() > 3e9 ? 2 : 1 }, next)); };
await together(wanted.filter((n) => PLAIN.includes(n)));
if (wanted.includes('page')) await run('page');
await together(wanted.filter((n) => !PLAIN.includes(n) && n !== 'page'));
process.exit(bad ? 1 : 0);
