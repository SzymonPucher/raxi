// Deterministic frame-cost benchmark: [SYNC=1] node scripts/bench-frames.mjs [url] [map] [frames]
// Stops the real-time loop and drives the game manually with exactly one 60 Hz fixed step +
// one render per frame (seeded randomness, scripted input), so the simulation is identical
// across runs. Reports main-thread ms per frame and the CPU-limited FPS ceiling (1000 / ms).
// GPU rasterisation happens out of process and is not included (see scripts/bench.mjs).
// With SYNC=1 each frame also waits for the GPU (1-pixel readPixels) at 1280x720, so the
// result is the full deterministic frame cost (CPU + GPU) and `fps` is a real frame rate.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

const url = process.argv[2] ?? 'http://localhost:4173/';
const mapId = process.argv[3] ?? 'mikolow';
const frames = Number(process.argv[4] ?? 1500);

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const sync = !!process.env.SYNC;
const page = await browser.newPage({ viewport: sync ? { width: 1280, height: 720 } : { width: 640, height: 360 } });
page.on('pageerror', (e) => console.error('pageerror', e.message));
await page.addInitScript(({ mapId }) => {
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
  localStorage.setItem('raxi.v1', JSON.stringify({ settings: { graphicsPreset: 'medium', resolutionScale: 1, adaptiveResolution: false, selectedMap: mapId, masterVolume: 0 } }));
}, { mapId });
await page.goto(url);
await page.waitForFunction(() => window.__RAXI__ && window.__RAXI__.loop, null, { timeout: 120000 });
const r = await page.evaluate(({ frames, sync }) => {
  const g = window.__RAXI__;
  g.loop.stop();
  const dt = 1 / 60;
  const gl = g.renderer.getContext();
  const px = new Uint8Array(4);
  const drain = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const finish = () => { if (sync) drain(); };
  const key = (type, code) => window.dispatchEvent(new KeyboardEvent(type, { code }));
  window.__reseed();
  g.startNewShift(424242);
  key('keydown', 'KeyW');
  // 3-2-1 intro + warm-up (shader compile, first uploads)
  for (let i = 0; i < 300; i++) { g.fixedUpdate(dt, dt); g.renderFrame(1, dt); if (i % 50 === 49) drain(); }
  const times = [];
  const steerAt = (f) => { const p = Math.floor(f / 60) % 5; return p === 0 ? 'KeyA' : p === 2 ? 'KeyD' : null; };
  let held = null;
  for (let f = 0; f < frames; f++) {
    const want = steerAt(f);
    if (want !== held) { if (held) key('keyup', held); if (want) key('keydown', want); held = want; }
    const a = performance.now();
    g.fixedUpdate(dt, dt);
    g.renderFrame(1, dt);
    finish();
    times.push(performance.now() - a);
    // Outside the measured time: unlike in a browser, nothing holds back the frames here, and a
    // software renderer falls so far behind that uploads would stall for seconds
    if (!sync && f % 50 === 49) drain();
  }
  if (held) key('keyup', held);
  const sorted = [...times].sort((x, y) => x - y);
  const mean = times.reduce((x, y) => x + y, 0) / times.length;
  return { mean, median: sorted[Math.floor(sorted.length / 2)], p99: sorted[Math.floor(sorted.length * 0.99)], dist: g.vehicle.distanceDriven, state: g.state };
}, { frames, sync });
console.log(JSON.stringify({ map: mapId, mode: sync ? 'cpu+gpu' : 'cpu', frames, msMean: +r.mean.toFixed(2), msMedian: +r.median.toFixed(2), msP99: +r.p99.toFixed(2), fps: +(1000 / r.mean).toFixed(1), dist: +r.dist.toFixed(1), state: r.state }));
await browser.close();
