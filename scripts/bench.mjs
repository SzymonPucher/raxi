// FPS benchmark: node scripts/bench.mjs [url] [map] [seconds]
// Drives a deterministic scripted route (seeded shift + seeded Math.random) and
// reports average FPS, mean JS frame time and renderer.info stats.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

const url = process.argv[2] ?? 'http://localhost:4173/raxi/';
const mapId = process.argv[3] ?? 'mikolow';
const seconds = Number(process.argv[4] ?? 20);
const preset = process.env.PRESET ?? 'medium';

const browser = await chromium.launch({
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
    '--disable-frame-rate-limit', '--disable-gpu-vsync'],
});
const page = await browser.newPage({ viewport: { width: Number(process.env.W ?? 1280), height: Number(process.env.H ?? 720) } });
page.on('pageerror', (e) => console.error('pageerror', e.message));
await page.addInitScript(({ mapId, preset, bd }) => {
  window.__BREAKDOWN__ = bd;
  // Seeded Math.random for reproducible traffic / pedestrians
  let s = 0x9e3779b9;
  // Reseeded right before the shift starts so both builds simulate the same traffic/peds
  // (three.js consumes Math.random for object UUIDs while the world is built).
  window.__reseed = () => { s = 0x9e3779b9; };
  Math.random = () => {
    s |= 0; s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  localStorage.setItem('raxi.v1', JSON.stringify({
    settings: { graphicsPreset: preset, resolutionScale: 1, adaptiveResolution: false, selectedMap: mapId, masterVolume: 0 },
  }));
}, { mapId, preset, bd: !!process.env.BREAKDOWN });

const t0 = Date.now();
await page.goto(url);
await page.waitForFunction(() => window.__RAXI__ && window.__RAXI__.loop, null, { timeout: 120000 });
const loadMs = Date.now() - t0;

await page.evaluate(() => {
  const g = window.__RAXI__;
  // Instrument frame CPU time
  const st = (window.__BENCH__ = { frames: 0, cpu: 0, cpuMax: 0, calls: 0, tris: 0, start: 0, running: false, times: [] });
  const origRender = g.renderFrame.bind(g);
  const origFixed = g.fixedUpdate.bind(g);
  let fixedAcc = 0;
  g.loop.callbacks.fixedUpdate = (dt, r) => { const a = performance.now(); origFixed(dt, r); fixedAcc += performance.now() - a; };
  g.loop.callbacks.render = (alpha, dt) => {
    const a = performance.now();
    origRender(alpha, dt);
    const c = performance.now() - a + fixedAcc;
    fixedAcc = 0;
    if (st.running) {
      st.frames++; st.cpu += c; if (c > st.cpuMax) st.cpuMax = c;
      st.calls += g.renderer.info.render.calls; st.tris += g.renderer.info.render.triangles;
      st.times.push(performance.now());
    }
  };
  // Optional per-subsystem timing breakdown
  st.breakdown = {};
  const wrap = (obj, name, label) => {
    if (!obj || typeof obj[name] !== 'function') return;
    const f = obj[name].bind(obj);
    obj[name] = (...a) => { const t = performance.now(); const r = f(...a); if (st.running) st.breakdown[label] = (st.breakdown[label] ?? 0) + performance.now() - t; return r; };
  };
  if (window.__BREAKDOWN__) {
    wrap(g.physics, 'step', 'physics.step'); wrap(g.vehicle, 'step', 'vehicle.step'); wrap(g.traffic, 'update', 'traffic.update');
    wrap(g.peds, 'update', 'peds.update'); wrap(g.lights, 'update', 'lights.update'); wrap(g.city, 'updateVisibility', 'city.updateVisibility');
    wrap(g.city.props, 'update', 'props.update'); wrap(g.fx, 'update', 'fx.update'); wrap(g.ui.hud, 'update', 'hud.update');
    wrap(g.renderer, 'render', 'renderer.render'); wrap(g.audio, 'update', 'audio.update'); wrap(g, 'updateDrivingGameplay', 'gameplay');
    wrap(g, 'updateNavigation', 'navigation'); wrap(g.chaseCam, 'update', 'chaseCam'); wrap(g.vehicleVisual, 'update', 'vehicleVisual');
    wrap(g.spawner, 'update', 'spawner'); wrap(g.traffic, 'preparePlayerCollisions', 'traffic.prep'); wrap(g, 'processContacts', 'contacts');
    wrap(g.debugPanel, 'update', 'debugPanel'); wrap(g.input, 'update', 'input');
  }
  window.__reseed();
  g.startNewShift(424242);
});

// Scripted drive: throttle with a periodic steering pattern
await page.keyboard.down('KeyW');
await page.waitForTimeout(4500); // shift intro countdown
const steer = setInterval(async () => {}, 1000);
let cdp = null;
if (process.env.PROFILE) { cdp = await page.context().newCDPSession(page); await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 200 }); await cdp.send('Profiler.start'); }
await page.evaluate(() => { const b = window.__BENCH__; b.running = true; b.start = performance.now(); });
const pattern = ['KeyA', null, 'KeyD', null, null];
for (let i = 0; i < seconds; i++) {
  const k = pattern[i % pattern.length];
  if (k) await page.keyboard.down(k);
  await page.waitForTimeout(k ? 600 : 1000);
  if (k) { await page.keyboard.up(k); await page.waitForTimeout(400); }
}
clearInterval(steer);
if (cdp) {
  const { profile } = await cdp.send('Profiler.stop');
  const self = new Map(); const byId = new Map(profile.nodes.map((n) => [n.id, n]));
  const dt = profile.timeDeltas; const counts = new Map();
  profile.samples.forEach((id, i) => counts.set(id, (counts.get(id) ?? 0) + (dt[i] ?? 0)));
  let total = 0;
  for (const [id, t] of counts) { const n = byId.get(id); const cf = n.callFrame; const key = `${cf.functionName || '(anon)'} ${cf.url.split('/').pop()}:${cf.lineNumber}`; self.set(key, (self.get(key) ?? 0) + t); total += t; }
  const top = [...self.entries()].sort((a, b) => b[1] - a[1]).slice(0, Number(process.env.PROFILE));
  for (const [k, t] of top) console.log((t / total * 100).toFixed(1).padStart(5) + '%  ' + k);
}
const r = await page.evaluate(() => {
  const b = window.__BENCH__; b.running = false;
  const el = (performance.now() - b.start) / 1000;
  const g = window.__RAXI__;
  // 1% low from frame intervals
  const iv = []; for (let i = 1; i < b.times.length; i++) iv.push(b.times[i] - b.times[i - 1]);
  iv.sort((a, b) => b - a);
  const p99 = iv[Math.floor(iv.length * 0.01)] ?? 0;
  return { fps: b.frames / el, cpuMs: b.cpu / b.frames, cpuMax: b.cpuMax, calls: b.calls / b.frames, tris: b.tris / b.frames,
    p99ms: p99, breakdown: Object.fromEntries(Object.entries(b.breakdown).sort((x, y) => y[1] - x[1]).map(([k, v]) => [k, +(v / b.frames).toFixed(2)])), state: g.state, dist: g.vehicle.distanceDriven, geoms: g.renderer.info.memory.geometries, tex: g.renderer.info.memory.textures };
});
console.log(JSON.stringify({ map: mapId, preset, loadMs, ...Object.fromEntries(Object.entries(r).map(([k, v]) => [k, typeof v === 'number' ? +v.toFixed(2) : v])) }));
await browser.close();
