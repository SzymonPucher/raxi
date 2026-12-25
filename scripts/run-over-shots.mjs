// Pictures of someone being run over in the real game, to judge the bodies and the blood:
//   npx vite            (or npm run preview after a build)
//   node scripts/run-over-shots.mjs <url> <out.jpg> [km/h] [camera] [model] [map]
//   camera: side (default), front, top, chase = the one of the game
//   model:  a name from PERSON_MODEL_NAMES, or "any"
//   PEOPLE=5 puts more people in a row, BRAKE=1 brakes after the hit, SHOTS=12 EVERY=6 (steps of 1/60 s)
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, out, kmh = '50', camera = 'side', model = 'any', map = 'mikolow'] = process.argv.slice(2);
const { PEOPLE = '1', BRAKE = '', SHOTS = '12', EVERY = '6' } = process.env;

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
page.on('pageerror', (e) => console.error('pageerror', e.message));
await page.addInitScript((map) => {
  const settings = { graphicsPreset: 'medium', resolutionScale: 1, adaptiveResolution: false, selectedMap: map, masterVolume: 0 };
  localStorage.setItem('raxi.v1', JSON.stringify({ settings }));
}, map);
await page.goto(url);
await page.waitForFunction(() => window.__RAXI__?.loop, null, { timeout: 120000 });
const sheet = await page.evaluate(async ({ kmh, camera, model, people, brake, shots, every }) => {
  const g = window.__RAXI__;
  const dt = 1 / 60;
  const step = (n) => { for (let i = 0; i < n; i++) g.fixedUpdate(dt, dt); };
  const key = (type, code) => window.dispatchEvent(new KeyboardEvent(type, { code }));
  g.loop.stop();
  g.startNewShift(424242);
  // The countdown, during which the crowd stands still
  step(200);

  // The most level long street, and a place on it: metres along, and to the right of the middle
  const { graph, heightMap } = g.map;
  const ends = (e) => [graph.getNode(e.from), graph.getNode(e.to)];
  const [a, b] = graph.edges
    .filter((e) => !e.isShortcut && !e.isRoundabout && e.length > 110)
    .map(ends)
    .sort((p, q) => Math.abs(p[0].y - p[1].y) - Math.abs(q[0].y - q[1].y))[0];
  const length = Math.hypot(b.x - a.x, b.z - a.z);
  const [dx, dz] = [(b.x - a.x) / length, (b.z - a.z) / length];
  const at = (along, right) => ({ x: a.x + dx * along - dz * right, z: a.z + dz * along + dx * right });

  const speed = kmh / 3.6;
  const start = at(12, 1.6);
  g.traffic.reset();
  for (const car of g.traffic.allTraffic) car.despawn();
  g.vehicle.setPositionAndYaw(start.x, heightMap.sample(start.x, start.z) + 0.67, start.z, Math.atan2(-dx, -dz));
  g.vehicle.body.setLinvel({ x: dx * speed, y: 0, z: dz * speed }, true);
  g.vehicle.syncFromBody();
  g.chaseCam.snapToVehicle(g.vehicle);

  // They stand in the lane, about to cross
  const cast = g.peds.peds.filter((p) => model === 'any' || p.look.model === model).slice(0, people);
  if (!cast.length) throw new Error(`Nobody looks like "${model}"`);
  cast.forEach((p, i) => {
    g.peds.crowd.remove(p.person);
    // The first one falls off on the side of the camera
    const { x, z } = at(15 + speed * 0.25 + i * 1.4, 1.6 + 0.3 * (i % 2 ? 1 : -1));
    p.person = g.peds.crowd.add(p.look.model, p.look.idle, p.look.colors);
    p.person.scale = p.look.scale;
    Object.assign(p, { active: true, inHotspot: true, x, z, anchorX: x, anchorZ: z, patrolRadius: 30 });
    Object.assign(p, { walkDirX: -dz, walkDirZ: dx, heading: Math.atan2(-dz, dx), pauseTimer: 99, scareCooldown: 9 });
  });
  const { x: x0, z: z0 } = cast[0];

  key('keydown', 'KeyW');
  const columns = Math.min(4, shots);
  const canvas = document.createElement('canvas');
  canvas.width = columns * 640;
  canvas.height = Math.ceil(shots / columns) * 360;
  const paper = canvas.getContext('2d');
  paper.font = '16px sans-serif';
  paper.fillStyle = '#fff';
  for (let i = 0; i < shots; i++) {
    for (let k = 0; k < every; k++) {
      step(1);
      if (brake && g.shift.pedestriansHit) {
        key('keyup', 'KeyW');
        key(g.vehicle.forwardSpeed > 1 ? 'keydown' : 'keyup', 'KeyS');
      }
      if (camera === 'chase') g.renderFrame(1, dt);
    }
    if (camera !== 'chase') {
      g.renderFrame(1, dt);
      const body = g.peds.casualties.all[0]?.limp.root;
      const [x, z] = body ? [body.x, body.z] : [x0, z0];
      const y = heightMap.sample(x, z) + 0.8;
      const [right, up, back] = { side: [-4.6, 1.2, 0.6], front: [1.2, 1, -6], top: [0.2, 6.5, 0.2] }[camera];
      g.camera.position.set(x - dz * right - dx * back, y + up, z + dx * right - dz * back);
      g.camera.lookAt(x, y, z);
      g.camera.updateMatrixWorld();
      g.renderer.render(g.scene, g.camera);
    }
    const [left, top] = [(i % columns) * 640, Math.floor(i / columns) * 360];
    paper.drawImage(g.renderer.domElement, left, top, 640, 360);
    paper.fillText(`${(((i + 1) * every) / 60).toFixed(2)} s, ${Math.round(g.vehicle.speed * 3.6)} km/h`, left + 10, top + 24);
  }
  return canvas.toDataURL('image/jpeg', 0.92);
}, { kmh: Number(kmh), camera, model, people: Number(PEOPLE), brake: !!BRAKE, shots: Number(SHOTS), every: Number(EVERY) });
writeFileSync(out, sheet.split(',')[1], 'base64');
await browser.close();
