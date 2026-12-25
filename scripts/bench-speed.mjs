// Frame cost at several speeds: node scripts/bench-speed.mjs [url] [map] [speeds in km/h] [slowdown]
// Moves the taxi along the longest nearly straight road at a fixed speed, one 60 Hz step and one frame at a
// time, with the main thread slowed down to about a phone's pace. Shows whether going faster costs more.
// GPU time is not included. Run one at a time: anything else that runs on the computer changes the result.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

const [url = 'http://localhost:4173/', map = 'mikolow', speeds = '160,100,160', slowdown = '4'] = process.argv.slice(2);

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
// The screen of a Galaxy A54 held sideways, with few pixels because the software renderer is slow
const page = await browser.newPage({ viewport: { width: 915, height: 412 }, deviceScaleFactor: 0.4, hasTouch: true });
page.on('pageerror', (e) => console.error('pageerror', e.message));
await page.addInitScript((selectedMap) => {
  let s = 0x9e3779b9;
  window.__reseed = () => { s = 0x9e3779b9; };
  Math.random = () => {
    s |= 0; s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  localStorage.setItem('raxi.v1', JSON.stringify({ settings: { graphicsPreset: 'medium', resolutionScale: 1, adaptiveResolution: false, selectedMap, masterVolume: 0 } }));
}, map);
await page.goto(url);
await page.waitForFunction(() => window.__RAXI__?.loop, null, { timeout: 180000 });

await page.evaluate(() => {
  const g = window.__RAXI__;
  g.loop.stop();
  const { edges, nodes, adjacency } = g.map.graph;
  let best = { length: 0, ids: [] };
  for (const edge of edges) {
    if (edge.isShortcut) continue;
    for (const ids of [[edge.from, edge.to], [edge.to, edge.from]]) {
      const seen = new Set(ids);
      let length = edge.length;
      for (;;) {
        const a = nodes.get(ids.at(-2));
        const b = nodes.get(ids.at(-1));
        let next = null;
        let straightest = 0.8;
        for (const { to, edge: on } of adjacency.get(b.id)) {
          const c = nodes.get(to);
          const size = Math.hypot(b.x - a.x, b.z - a.z) * Math.hypot(c.x - b.x, c.z - b.z) || 1;
          const cos = ((b.x - a.x) * (c.x - b.x) + (b.z - a.z) * (c.z - b.z)) / size;
          if (!seen.has(to) && cos > straightest) [straightest, next] = [cos, { to, length: on.length }];
        }
        if (!next) break;
        seen.add(next.to);
        ids.push(next.to);
        length += next.length;
      }
      if (length > best.length) best = { length, ids };
    }
  }
  const points = best.ids.map((id) => nodes.get(id));
  const place = (metres, speed) => {
    let i = 1;
    let left = metres;
    let span = 0;
    for (; ; i++) {
      span = Math.hypot(points[i].x - points[i - 1].x, points[i].z - points[i - 1].z) || 1;
      if (left <= span || i === points.length - 1) break;
      left -= span;
    }
    const [a, b] = [points[i - 1], points[i]];
    const [dx, dz] = [(b.x - a.x) / span, (b.z - a.z) / span];
    const [x, z] = [a.x + dx * left, a.z + dz * left];
    const yaw = Math.atan2(-dx, -dz);
    const { body } = g.vehicle;
    body.setTranslation({ x, y: Math.max(g.map.heightMap.sample(x, z), a.y + ((b.y - a.y) * left) / span) + 0.75, z }, true);
    body.setRotation({ x: 0, y: Math.sin(yaw / 2), z: 0, w: Math.cos(yaw / 2) }, true);
    body.setLinvel({ x: dx * speed, y: 0, z: dz * speed }, true);
    body.setAngvel({ x: 0, y: 0, z: 0 }, true);
  };

  const dt = 1 / 60;
  const gl = g.renderer.getContext();
  const pixel = new Uint8Array(4);
  g.renderer.info.autoReset = false;
  window.__reseed();
  g.startNewShift(424242);
  g.processContacts = () => {}; // no crashes on the way
  place(20, 0);
  for (let i = 0; i < 250; i++) g.fixedUpdate(dt, dt);
  window.__drive = (kmh, frames) => {
    const times = [];
    let triangles = 0;
    let calls = 0;
    let metres = 300;
    for (let i = -40; i < frames; i++) {
      metres += kmh / 3.6 / 60;
      place(metres, kmh / 3.6);
      g.state = 'Driving';
      g.shift.timer.remaining = 90;
      g.renderer.info.reset();
      const start = performance.now();
      g.fixedUpdate(dt, dt);
      g.renderFrame(1, dt);
      if (i >= 0) {
        times.push(performance.now() - start);
        triangles += g.renderer.info.render.triangles / frames;
        calls += g.renderer.info.render.calls / frames;
      }
      if (i % 5 === 0) gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); // lets the renderer catch up
    }
    times.sort((a, b) => a - b);
    const at = (share) => +times[Math.floor(frames * share)].toFixed(1);
    return { kmh, msMean: +(times.reduce((a, b) => a + b) / frames).toFixed(1), msMedian: at(0.5), msP95: at(0.95), msP99: at(0.99), calls: Math.round(calls), triangles: Math.round(triangles) };
  };
  window.__drive(160, 100); // shaders and first uploads
});
const cdp = await page.context().newCDPSession(page);
await cdp.send('Emulation.setCPUThrottlingRate', { rate: Number(slowdown) });
for (const kmh of speeds.split(',').map(Number)) {
  console.log(JSON.stringify({ map, ...(await page.evaluate((v) => window.__drive(v, 150), kmh)) }));
}
await browser.close();
