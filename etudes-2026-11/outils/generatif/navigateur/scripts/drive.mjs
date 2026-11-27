#!/usr/bin/env node
// drive.mjs — serveur statique 127.0.0.1 (deux ports : « Pages » sans COOP/COEP, « isolé » avec COOP/COEP)
// + Chrome headless piloté par CDP (même schéma que banc-rendu/render.mjs) pour le banc onnxruntime-web.
// Usage : node drive.mjs --plan ../plans/p1.json [--out <dossier résultats>] [--name p1] [--port 8811] [--headful]
//                        [--chrome <binaire Chrome>]
//         node drive.mjs --serve-only   (sert la page en mode manuel : /page/index.html?manual=1, p. ex. pour Safari)
//   plan.json = [{ "id": "...", "isolated": false, "cfg": { bundle, ep, threads, model, file, runs, maxSeconds, wantImage } }, ...]
// Chaque essai : Chrome neuf (profil temporaire supprimé ensuite), échantillonnage mémoire (RSS des processus Chrome,
// empreinte « footprint » sous macOS), puis fermeture.
// Dossiers servis (aucun n'est versionné ; défauts sous <dépôt>/work, voir ../README.md) :
//   /page/    → ../page (ce dépôt)
//   /vendor/  → NAV_VENDOR, défaut <travail>/navigateur/vendor/onnxruntime-web-1.31.1/dist (paquet npm, voir README)
//   /data/    → NAV_DONNEES, défaut <travail>/navigateur/data (écrit par prep.py et prep_edit.py)
//   /models/  → FACESWAP_MODELS, défaut <travail>/modeles (poids ONNX, voir ../../MODELES.md)
// <travail> = ETUDES_TRAVAIL, sinon <dépôt>/work (dépôt détecté en remontant jusqu'au dossier applicatif).
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync, rmSync, statSync, createReadStream, appendFileSync } from 'node:fs';
import { dirname, join, resolve, normalize, extname, sep, delimiter, relative } from 'node:path';
import { tmpdir, freemem } from 'node:os';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROLE = dirname(HERE);
const APP_DIR = 'Taquin deux visages interpolés';
function findRepoRoot(start) {
  let dir = resolve(start);
  for (;;) { if (existsSync(join(dir, APP_DIR))) return dir; const parent = dirname(dir); if (parent === dir) return null; dir = parent; }
}
const REPO = process.env.ETUDES_DEPOT ? resolve(process.env.ETUDES_DEPOT) : findRepoRoot(HERE);
const WORK = resolve(process.env.ETUDES_TRAVAIL || join(REPO || process.cwd(), 'work'));
const ROOTS = {
  '/page/': join(ROLE, 'page'),
  '/vendor/': resolve(process.env.NAV_VENDOR || join(WORK, 'navigateur', 'vendor', 'onnxruntime-web-1.31.1', 'dist')),
  '/data/': resolve(process.env.NAV_DONNEES || join(WORK, 'navigateur', 'data')),
  '/models/': resolve(process.env.FACESWAP_MODELS || join(WORK, 'modeles')),
};
// Chrome / Chromium : --chrome, puis CHROME_PATH, puis emplacements usuels (aucun chemin propre à une machine).
function findChrome(explicit) {
  if (explicit && explicit !== true) return explicit;
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const candidates = {
    darwin: ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium', '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary'],
    win32: ['C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'],
  }[process.platform] || [];
  for (const p of candidates) if (existsSync(p)) return p;
  for (const name of ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome'])
    for (const dir of String(process.env.PATH || '').split(delimiter)) if (dir && existsSync(join(dir, name))) return join(dir, name);
  throw Error('Chrome introuvable : indiquer --chrome <binaire> ou la variable CHROME_PATH');
}
const MIME = { '.html': 'text/html; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.wasm': 'application/wasm', '.onnx': 'application/octet-stream', '.bin': 'application/octet-stream', '.png': 'image/png', '.map': 'application/json' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const args = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, arr) => { if (a.startsWith('--')) acc.push([a.slice(2), arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : true]); return acc; }, []));
if (args.help) { console.log(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1).filter(l => l.startsWith('//')).map(l => l.replace(/^\/\/ ?/, '')).join('\n')); process.exit(0); }
if (!args['serve-only'] && (!args.plan || args.plan === true)) { console.error('--plan <plan.json> ou --serve-only requis (voir --help)'); process.exit(2); }
const OUT = resolve(args.out && args.out !== true ? args.out : join(WORK, 'navigateur', 'resultats'));
mkdirSync(OUT, { recursive: true });
const LOG = join(OUT, 'drive.log');
const log = m => { const l = new Date().toISOString().slice(11, 19) + ' ' + m; console.log(l); appendFileSync(LOG, l + '\n'); };
for (const [prefix, dir] of Object.entries(ROOTS)) if (!existsSync(dir)) log(`attention : ${prefix} → ${relative(process.cwd(), dir) || '.'} absent (voir README)`);

function serve(port, isolated) {
  const srv = createServer((req, res) => {
    const url = new URL(req.url, 'http://x');
    const prefix = Object.keys(ROOTS).find(p => url.pathname.startsWith(p));
    if (!prefix) { res.writeHead(404); return res.end('404'); }
    const base = ROOTS[prefix];
    let file;
    try { file = normalize(join(base, decodeURIComponent(url.pathname.slice(prefix.length)))); } catch { res.writeHead(400); return res.end(); }
    if ((file !== base && !file.startsWith(base + sep)) || !existsSync(file) || statSync(file).isDirectory()) { res.writeHead(404); return res.end('404'); }
    const h = { 'Content-Type': MIME[extname(file)] || 'application/octet-stream', 'Content-Length': statSync(file).size, 'Cache-Control': 'no-store' };
    if (isolated) { h['Cross-Origin-Opener-Policy'] = 'same-origin'; h['Cross-Origin-Embedder-Policy'] = 'require-corp'; }
    res.writeHead(200, h); createReadStream(file).pipe(res);
  });
  return new Promise((ok, ko) => { srv.on('error', ko); srv.listen(port, '127.0.0.1', () => ok(srv)); });
}

function chromeTree(rootPid) {
  const out = execFileSync('ps', ['-ax', '-o', 'pid=,ppid=,rss=,command='], { encoding: 'utf8', maxBuffer: 1 << 24 });
  const rows = out.split('\n').filter(Boolean).map(l => { const m = l.trim().match(/^(\d+)\s+(\d+)\s+(\d+)\s+(.*)$/); return m && { pid: +m[1], ppid: +m[2], rss: +m[3] * 1024, cmd: m[4] }; }).filter(Boolean);
  const set = new Set([rootPid]); let grown = true;
  while (grown) { grown = false; for (const r of rows) if (!set.has(r.pid) && set.has(r.ppid)) { set.add(r.pid); grown = true; } }
  const procs = rows.filter(r => set.has(r.pid));
  const type = c => (c.match(/--type=([\w-]+)/) || [, 'browser'])[1] + (c.includes('--utility-sub-type=') ? ':' + (c.match(/--utility-sub-type=([\w.]+)/) || [])[1] : '');
  return procs.map(p => ({ ...p, type: type(p.cmd) }));
}
// Empreinte physique (macOS seulement : /usr/bin/footprint) ; null ailleurs.
function footprint(pid) {
  try { const o = execFileSync('/usr/bin/footprint', ['-p', String(pid)], { encoding: 'utf8', timeout: 20000 }); const m = o.match(/phys_footprint:\s*([\d.]+)\s*([KMG]B)/i) || o.match(/Footprint:\s*([\d.]+)\s*([KMG]B)/i); return m ? +m[1] * ({ KB: 1e3, MB: 1e6, GB: 1e9 }[m[2].toUpperCase()]) : null; } catch { return null; }
}
async function launch(headful) {
  // Profil Chrome neuf dans le dossier temporaire du système (jamais dans le dépôt), supprimé après l'essai.
  const profile = mkdtempSync(join(tmpdir(), 'banc-navigateur-chrome-'));
  const flags = [headful ? null : '--headless=new', '--no-first-run', '--no-default-browser-check', `--user-data-dir=${profile}`, '--remote-debugging-port=0',
    '--enable-unsafe-webgpu', '--window-size=900,700', headful ? '--window-position=40,40' : null, '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
    '--disable-backgrounding-occluded-windows', '--disable-extensions', '--mute-audio', '--js-flags=--max-old-space-size=8192', 'about:blank'].filter(Boolean);
  const child = spawn(findChrome(args.chrome), flags, { stdio: ['ignore', 'ignore', 'pipe'] });
  let stderr = ''; child.stderr.on('data', c => { stderr += c; if (stderr.length > 100000) stderr = stderr.slice(-50000); });
  const pf = join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 300; i++) { if (existsSync(pf)) { const [p] = readFileSync(pf, 'utf8').split('\n'); if (p) return { child, port: +p, profile, stderr: () => stderr }; } await sleep(100); }
  child.kill('SIGKILL'); throw Error('Chrome : DevToolsActivePort absent');
}
async function connect(port) {
  let pages = [];
  for (let i = 0; i < 50; i++) { try { pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); if (pages.some(p => p.type === 'page')) break; } catch { } await sleep(100); }
  const page = pages.find(p => p.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((ok, ko) => { ws.onopen = ok; ws.onerror = () => ko(Error('ws')); });
  let id = 0; const pend = new Map(), lis = new Map();
  ws.onmessage = ev => { const m = JSON.parse(typeof ev.data === 'string' ? ev.data : Buffer.from(ev.data).toString()); if (m.id !== undefined) { const p = pend.get(m.id); if (!p) return; pend.delete(m.id); m.error ? p.ko(Error(m.error.message)) : p.ok(m.result); } else for (const f of lis.get(m.method) || []) f(m.params); };
  return { send: (method, params = {}) => { const i = ++id; ws.send(JSON.stringify({ id: i, method, params })); return new Promise((ok, ko) => pend.set(i, { ok, ko })); }, on: (m, f) => { if (!lis.has(m)) lis.set(m, []); lis.get(m).push(f); }, close: () => { try { ws.close(); } catch { } } };
}
async function evaluate(cdp, expression, timeout = 600000) {
  let timer; const r = await Promise.race([cdp.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }), new Promise((_, ko) => { timer = setTimeout(() => ko(Error('délai dépassé : ' + expression.slice(0, 60))), timeout); })]).finally(() => clearTimeout(timer));
  if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
}
// Mémoire récupérable : vm_stat sous macOS (pages libres + inactives + spéculatives + purgeables), sinon os.freemem().
function memFreeGB() {
  try {
    const o = execFileSync('vm_stat', { encoding: 'utf8' }); const ps = +(o.match(/page size of (\d+)/) || [, 16384])[1];
    const g = k => +((o.match(new RegExp(k + ':\\s+(\\d+)')) || [, 0])[1]);
    return (g('Pages free') + g('Pages inactive') + g('Pages speculative') + g('Pages purgeable')) * ps / 1e9;
  } catch { return freemem() / 1e9; }
}

const plan = args['serve-only'] ? [] : JSON.parse(readFileSync(resolve(args.plan), 'utf8'));
const PORT_PLAIN = +(args.port || 8811), PORT_ISO = PORT_PLAIN + 1;
const s1 = await serve(PORT_PLAIN, false), s2 = await serve(PORT_ISO, true);
log(`serveurs : http://127.0.0.1:${PORT_PLAIN}/ (sans COOP/COEP, comme GitHub Pages) et :${PORT_ISO} (COOP/COEP)`);
if (args['serve-only']) { log(`mode manuel : http://127.0.0.1:${PORT_PLAIN}/page/index.html?manual=1 (Ctrl-C pour arrêter)`); await new Promise(() => {}); }
const results = [];
const resFile = join(OUT, (args.name && args.name !== true ? args.name : 'bench') + '.json');
for (const item of plan) {
  for (let w = 0; w < 60 && memFreeGB() < 2.5; w++) { log(`mémoire libre ${memFreeGB().toFixed(1)} Go < 2,5 Go : attente 10 s`); await sleep(10000); }
  const memBefore = memFreeGB();
  let chrome, cdp, sampler, peak = { total: 0, byType: {} };
  const rec = { id: item.id, isolated: !!item.isolated, memFreeBeforeGB: +memBefore.toFixed(2) };
  try {
    chrome = await launch(!!args.headful);
    cdp = await connect(chrome.port);
    const consoleLines = [];
    cdp.on('Runtime.consoleAPICalled', p => consoleLines.push(`[${p.type}] ` + p.args.map(a => a.value ?? a.description ?? a.type).join(' ').slice(0, 6000)));
    cdp.on('Runtime.exceptionThrown', p => consoleLines.push('[exception] ' + (p.exceptionDetails.exception?.description || p.exceptionDetails.text).slice(0, 500)));
    await cdp.send('Runtime.enable'); await cdp.send('Page.enable');
    const loaded = new Promise(ok => cdp.on('Page.loadEventFired', ok));
    await cdp.send('Page.navigate', { url: `http://127.0.0.1:${item.isolated ? PORT_ISO : PORT_PLAIN}/page/index.html` });
    await loaded;
    for (let i = 0; i < 100; i++) { if (await evaluate(cdp, 'window.__benchReady===true')) break; await sleep(100); }
    rec.probe = await evaluate(cdp, 'window.probe()', 60000);
    const base = chromeTree(chrome.child.pid).reduce((s, p) => s + p.rss, 0);
    sampler = setInterval(() => { try { const tr = chromeTree(chrome.child.pid); const tot = tr.reduce((s, p) => s + p.rss, 0); if (tot > peak.total) peak.total = tot; for (const p of tr) peak.byType[p.type] = Math.max(peak.byType[p.type] || 0, p.rss); } catch { } }, 250);
    if (item.cfg) {
      const t0 = Date.now();
      rec.result = await evaluate(cdp, `window.runBench(${JSON.stringify(item.cfg)})`, (item.timeoutS || 900) * 1000);
      rec.wallS = (Date.now() - t0) / 1000;
      // empreinte physique (footprint) du moteur de rendu et du processus GPU, session encore chargée
      const tr = chromeTree(chrome.child.pid);
      rec.footprintMB = {};
      for (const p of tr.filter(p => /^(renderer|gpu-process)$/.test(p.type))) { const f = footprint(p.pid); if (f) rec.footprintMB[p.type + ':' + p.pid] = Math.round(f / 1e6); }
      if (rec.result?.png) { writeFileSync(join(OUT, item.id + '.png'), Buffer.from(rec.result.png.split(',')[1], 'base64')); rec.result.png = item.id + '.png'; }
      rec.release = await evaluate(cdp, 'window.releaseBench()', 60000);
    }
    clearInterval(sampler);
    rec.rssPeakMB = { totalAboveIdle: Math.round((peak.total - base) / 1e6), total: Math.round(peak.total / 1e6), byType: Object.fromEntries(Object.entries(peak.byType).map(([k, v]) => [k, Math.round(v / 1e6)])) };
    rec.console = consoleLines.slice(-40); rec.consoleKeyLines = consoleLines.filter(l => /fallback|assigned|not supported|CPUExecutionProvider|GridSample|NOT_IMPLEMENTED|kernel/i.test(l)).slice(0, 60);
  } catch (e) {
    rec.driverError = String(e && e.message || e);
  } finally {
    clearInterval(sampler); cdp?.close(); try { chrome?.child.kill('SIGKILL'); } catch { }
    await sleep(800); try { if (chrome?.profile) rmSync(chrome.profile, { recursive: true, force: true }); } catch { }
  }
  const r = rec.result || {};
  log(`${item.id} : ok=${r.ok} create=${r.steps?.createMs?.toFixed?.(0)} ms, 1re=${r.steps?.firstRunMs?.toFixed?.(0)} ms, médiane=${r.steps?.steadyMedianMs?.toFixed?.(1)} ms, psnr=${r.psnr?.toFixed?.(2) ?? r.cos} , rss+=${rec.rssPeakMB?.totalAboveIdle} Mo ${r.error ? 'ERREUR ' + r.error.slice(0, 300) : ''}${rec.driverError ? ' PILOTE ' + rec.driverError : ''}`);
  results.push(rec);
  writeFileSync(resFile, JSON.stringify(results, null, 1));
}
s1.close(); s2.close(); s1.closeAllConnections?.(); s2.closeAllConnections?.();
log('fini → ' + (relative(process.cwd(), resFile) || resFile));
process.exit(0);
