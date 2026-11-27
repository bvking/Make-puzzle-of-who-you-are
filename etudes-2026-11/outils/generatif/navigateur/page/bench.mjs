// bench.mjs — banc onnxruntime-web : chargement, compilation, 1re inférence, régime établi, PSNR vs Python.
// Tout est servi par 127.0.0.1 ; aucune requête externe.
const BUNDLES = {
  webgpu: '/vendor/ort.webgpu.bundle.min.mjs',   // EP WebGPU natif (asyncify)
  jsep: '/vendor/ort.bundle.min.mjs',            // EP WebGPU « JSEP » (JS) + WASM
  wasm: '/vendor/ort.wasm.bundle.min.mjs',       // CPU WASM seul
};
const logEl = document.getElementById('log');
const log = (...a) => { const s = a.join(' '); console.log(s); if (logEl) logEl.textContent += s + '\n'; };
let ort = null, session = null, manifest = null;
const now = () => performance.now();
const median = a => { const s = [...a].sort((x, y) => x - y); return s.length ? (s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2) : null; };

async function loadTensor(name) {
  const d = manifest.tensors[name];
  const buf = await (await fetch('/data/' + d.file)).arrayBuffer();
  return { data: new Float32Array(buf), dims: d.dims };
}
function toU8(data, mean, std, n) {
  const out = new Uint8Array(n);
  for (let i = 0; i < n; i++) { let v = data[i] * std + mean; v = v < 0 ? 0 : v > 1 ? 1 : v; out[i] = Math.round(v * 255); }
  return out;
}
function psnr(a, b) {
  let mse = 0, mx = 0;
  for (let i = 0; i < a.length; i++) { const d = a[i] - b[i]; mse += d * d; if (Math.abs(d) > mx) mx = Math.abs(d); }
  mse /= a.length;
  return { psnr: mse === 0 ? Infinity : 10 * Math.log10(255 * 255 / mse), maxAbs: mx };
}
function chwToPng(u8, size) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size;
  const ctx = cv.getContext('2d'); const img = ctx.createImageData(size, size); const n = size * size;
  for (let i = 0; i < n; i++) { img.data[4 * i] = u8[i]; img.data[4 * i + 1] = u8[n + i]; img.data[4 * i + 2] = u8[2 * n + i]; img.data[4 * i + 3] = 255; }
  ctx.putImageData(img, 0, 0); return cv.toDataURL('image/png');
}

window.probe = async () => {
  const r = { crossOriginIsolated: self.crossOriginIsolated, sharedArrayBuffer: typeof SharedArrayBuffer !== 'undefined',
    hardwareConcurrency: navigator.hardwareConcurrency, userAgent: navigator.userAgent, deviceMemory: navigator.deviceMemory ?? null,
    gpu: !!navigator.gpu };
  try { // SIMD128 : module minimal (v128.const) validé par WebAssembly.validate
    r.wasmSimd = WebAssembly.validate(new Uint8Array([0,97,115,109,1,0,0,0,1,5,1,96,0,1,123,3,2,1,0,10,10,1,8,0,65,0,253,15,253,98,11]));
  } catch (e) { r.wasmSimd = 'erreur ' + e; }
  if (navigator.gpu) {
    try {
      const ad = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
      if (ad) {
        const info = ad.info || (ad.requestAdapterInfo ? await ad.requestAdapterInfo() : {});
        r.adapter = { vendor: info.vendor, architecture: info.architecture, device: info.device, description: info.description,
          isFallbackAdapter: ad.isFallbackAdapter ?? info.isFallbackAdapter ?? null, features: [...ad.features].sort(),
          maxBufferSize: ad.limits.maxBufferSize, maxStorageBufferBindingSize: ad.limits.maxStorageBufferBindingSize };
      } else r.adapter = null;
    } catch (e) { r.adapterError = String(e); }
  }
  try { if (navigator.storage?.estimate) r.storageEstimate = await navigator.storage.estimate(); } catch (e) { r.storageError = String(e); }
  return r;
};

window.runBench = async (cfg) => {
  const res = { cfg, ok: false, steps: {} };
  try {
    manifest = await (await fetch(cfg.manifest || '/data/manifest.json')).json();
    let t = now();
    ort = await import(BUNDLES[cfg.bundle]);
    ort.env.wasm.wasmPaths = location.origin + '/vendor/';
    ort.env.wasm.numThreads = cfg.threads ?? 1;
    ort.env.wasm.proxy = false;
    ort.env.logLevel = cfg.logLevel || 'warning';
    res.steps.importMs = now() - t;
    res.crossOriginIsolated = self.crossOriginIsolated;
    const spec = manifest.models[cfg.model];
    if (!spec) throw Error('modèle inconnu dans manifest : ' + cfg.model);
    // 1) téléchargement (local) du modèle
    t = now();
    const resp = await fetch(cfg.file);
    if (!resp.ok) throw Error('HTTP ' + resp.status + ' ' + cfg.file);
    const bytes = new Uint8Array(await resp.arrayBuffer());
    res.modelBytes = bytes.byteLength; res.steps.fetchMs = now() - t;
    // 2) création de session (analyse + optimisation du graphe + upload des poids / compilation)
    t = now();
    const so = { executionProviders: [cfg.ep], graphOptimizationLevel: 'all', logSeverityLevel: cfg.logLevel === 'verbose' ? 0 : 2 };
    if (cfg.ep === 'webgpu' && cfg.gpuOutput) so.preferredOutputLocation = 'gpu-buffer';
    if (cfg.noCpuFallback) so.extra = { session: { disable_cpu_ep_fallback: '1' } };
    session = await ort.InferenceSession.create(bytes, so);
    res.steps.createMs = now() - t;
    res.inputNames = session.inputNames; res.outputNames = session.outputNames;
    // 3) entrées précalculées par Python (faceswap.py)
    const feeds = {};
    for (const [inName, tName] of Object.entries(spec.inputs)) { const tt = await loadTensor(tName); feeds[inName] = new ort.Tensor('float32', tt.data, tt.dims); }
    const mainOut = spec.main_output || Object.keys(spec.outputs)[0];
    const fetchesOut = async (o) => { const x = o[mainOut]; return x.location === 'cpu' || x.location === undefined ? x.data : await x.getData(); };
    t = now();
    let out = await session.run(feeds);
    let data = await fetchesOut(out);
    res.steps.firstRunMs = now() - t;
    // 4) régime établi
    const times = []; const t0 = now();
    for (let i = 0; i < (cfg.runs ?? 5); i++) {
      if (i >= 2 && now() - t0 > (cfg.maxSeconds ?? 30) * 1000) break;
      t = now(); out = await session.run(feeds); data = await fetchesOut(out); times.push(now() - t);
    }
    res.steps.steadyMs = times.map(x => Math.round(x * 10) / 10);
    res.steps.steadyMedianMs = median(times);
    // 5) exactitude vs Python
    const ref = await loadTensor(spec.outputs[mainOut]);
    if (spec.kind === 'image') {
      const n = ref.data.length, size = ref.dims[ref.dims.length - 1];
      const u = toU8(data, spec.post_mean, spec.post_std, n), r = toU8(ref.data, spec.post_mean, spec.post_std, n);
      Object.assign(res, psnr(u, r));
      if (cfg.wantImage) res.png = chwToPng(u, size);
      let maxf = 0; for (let i = 0; i < n; i++) maxf = Math.max(maxf, Math.abs(data[i] - ref.data[i])); res.maxAbsFloat = maxf;
    } else if (spec.kind === 'raw') {
      let num = 0, den = 0, mx = 0, bad = 0;
      for (let i = 0; i < ref.data.length; i++) { const dd = data[i] - ref.data[i]; if (!Number.isFinite(data[i])) bad++; num += dd * dd; den += ref.data[i] ** 2; mx = Math.max(mx, Math.abs(dd)); }
      res.relL2 = Math.sqrt(num / Math.max(den, 1e-30)); res.maxAbsFloat = mx; res.nonFinite = bad; res.outLength = data.length;
    } else {
      let d = 0, na = 0, nb = 0; for (let i = 0; i < ref.data.length; i++) { d += data[i] * ref.data[i]; na += data[i] ** 2; nb += ref.data[i] ** 2; }
      res.cos = d / Math.sqrt(na * nb);
    }
    if (performance.memory) res.jsHeapMB = Math.round(performance.memory.usedJSHeapSize / 1e6);
    res.ok = true;
  } catch (e) {
    res.error = String(e && e.message || e); res.stack = String(e && e.stack || '').slice(0, 2000);
  }
  return res;
};

window.releaseBench = async () => { try { if (session) await session.release(); session = null; return true; } catch (e) { return String(e); } };
window.__benchReady = true;
// Mode manuel (?manual=1) : même banc sans CDP, résultats affichés dans la page (ex. Safari macOS / iPhone).
if (new URLSearchParams(location.search).has('manual')) {
  const f = document.getElementById('manual'); f.hidden = false;
  f.addEventListener('submit', async ev => {
    ev.preventDefault();
    const [model, file] = f.model.value.split('|'), [bundle, ep] = f.be.value.split('|');
    log('… ' + model + ' / ' + ep);
    log(JSON.stringify(await window.probe()).slice(0, 400));
    const r = await window.runBench({ bundle, ep, threads: self.crossOriginIsolated ? 4 : 1, model, file, runs: 10, maxSeconds: 20 });
    delete r.png; log(JSON.stringify(r, null, 1)); await window.releaseBench();
  });
}
log('banc prêt');
