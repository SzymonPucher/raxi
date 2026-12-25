// Screenshots of Czernica from fixed viewpoints, to compare with the real streets:
//   node scripts/town-shots.mjs <url> <outDir> [name,name,...|all] [width] [preset]
// or from any spots: node scripts/town-shots.mjs <url> <outDir> "at:<x>,<z>,<heading>[,<eye height>[,<pitch>]][;...]"
// The page is rendered with software GL, so the game loop is stopped and one frame is drawn per shot.
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, outDir, only = 'all', width = '960', preset = 'high'] = process.argv.slice(2);

// Eye point (x, z), heading in degrees (0 = north, 90 = east), eye height and pitch in degrees.
// Street views stand on the street nearest to the point, in the right-hand lane, and look along it
// in the direction closest to the heading, turned by `side` degrees if given.
const street = (x, z, heading, side = 0, pitch = 1) => ({ x, z, heading, side, up: 2.4, pitch, snap: true });
const free = (x, z, heading, up, pitch) => ({ x, z, heading, side: 0, up, pitch, snap: false });
const VIEWS = {
  square: street(80, 190, 110, 10, 4),
  square_south: street(120, 240, 0, -12, 4),
  wroclawska_barn: street(-5, 160, 290, -30),
  wroclawska_96: free(-1.5, 148.7, 195, 2, 5),
  wroclawska_96_east: free(28.7, 158.7, 250, 1.6, 4),
  wroclawska_far_west: street(-960, -30, 100),
  wroclawska_west: street(-560, -48, 100),
  wroclawska_houses: street(-420, -20, 100, -45),
  underpass_west: street(-775, -178, 118),
  underpass_east: street(-640, -110, 298),
  station: street(-330, -170, 60, 10, 3),
  kolejowa: street(-150, -165, 270),
  level_crossing: street(462, -188, 5),
  corn: street(-985, -430, 30, 40),
  cemetery: street(330, 60, 150, 30, 5),
  wojska_flats: street(365, 90, 0),
  wojska_flats_south: street(385, -60, 180),
  dino: street(400, 170, 90),
  church: street(330, 180, 80, -30, 5),
  town_hall: free(-335, -128, 240, 3, 2),
  kochanowskiego: street(300, 280, 180),
  gajowa: street(-900, -300, 0),
  morelowa: street(-700, 120, 180),
  side_street: street(-560, 80, 180),
  fabryczna: street(150, 60, 0),
  odrzanska: street(60, 300, 200),
  jana_pawla_3: free(149, 107, 293, 2.4, 6),
  jana_pawla_3_lane: free(144.9, 120.8, 322, 2.1, 0),
  centrum_ogrodnicze_gate: free(-1389.5, -572.5, 118, 2.4, 2),
  centrum_ogrodnicze_corner: free(-1397, -521, 60, 2.6, 2),
  glowna: street(-1330, -780, 190),
  jelczanska: street(-1200, -480, 285),
  jelczanska_west: street(-1470, -545, 285, -40),
  truskawkowa: street(-1590, -660, 0),
  overview: free(150, 420, 340, 90, -24),
  overview_west: free(-700, 250, 40, 110, -24),
  overview_jeszkowice: free(-1450, -350, 330, 110, -24),
};
const spots = only.startsWith('at:')
  ? only.slice(3).split(';').map((spot, i) => {
      const [x, z, heading, up = 2.4, pitch = 0] = spot.split(',').map(Number);
      return [`spot${i + 1}`, free(x, z, heading, up, pitch)];
    })
  : Object.entries(VIEWS).filter(([name]) => only === 'all' || only.split(',').includes(name));

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: Number(width), height: Math.round((Number(width) * 9) / 16) } });
page.on('pageerror', (e) => console.error('pageerror', e.message));
page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text()) && console.error(m.text()));
await page.addInitScript((graphicsPreset) => {
  localStorage.setItem('raxi.v1', JSON.stringify({ settings: { graphicsPreset, resolutionScale: 1, adaptiveResolution: false, selectedMap: 'czernica', masterVolume: 0 } }));
}, preset);
await page.goto(url);
await page.addStyleTag({ content: '#ui-root{display:none !important}' });
await page.waitForFunction(() => window.__RAXI__?.loop, null, { timeout: 180000 });
await page.evaluate(() => window.__RAXI__.loop.stop());
for (const [name, view] of spots) {
  const { data, info } = await page.evaluate(({ x, z, heading, side, up, pitch, snap }) => {
    const g = window.__RAXI__;
    let a = (heading * Math.PI) / 180;
    if (snap) {
      const at = g.map.graph.projectPoint(x, z, Math.sin(a), -Math.cos(a), 150);
      const forward = at.dirX * Math.sin(a) - at.dirZ * Math.cos(a) >= 0 ? 1 : -1;
      x = at.closestX + at.rightX * forward * at.halfWidth * 0.45;
      z = at.closestZ + at.rightZ * forward * at.halfWidth * 0.45;
      a = Math.atan2(at.dirX * forward, -at.dirZ * forward) + (side * Math.PI) / 180;
    }
    const p = (pitch * Math.PI) / 180;
    const y = g.map.heightMap.sample(x, z) + up;
    const cam = g.camera;
    cam.position.set(x, y, z);
    cam.fov = 60;
    cam.updateProjectionMatrix();
    cam.lookAt(x + Math.sin(a) * Math.cos(p), y + Math.sin(p), z - Math.cos(a) * Math.cos(p));
    cam.updateMatrixWorld();
    const ahead = up > 20 ? 150 : 30;
    const [fx, fz] = [x + Math.sin(a) * ahead, z - Math.cos(a) * ahead];
    const sun = g.sunLight;
    const offset = sun.position.clone().sub(sun.target.position);
    sun.target.position.set(fx, g.map.heightMap.sample(fx, fz), fz);
    sun.position.copy(sun.target.position).add(offset);
    sun.target.updateMatrixWorld();
    sun.updateMatrixWorld();
    g.renderer.shadowMap.needsUpdate = true;
    g.garageBeams?.forEach((b) => (b.visible = false));
    for (const beam of g.city.garageBeams) beam.visible = false;
    g.city.updateVisibility(x, z, 760, 150, { camera: cam, sun });
    g.renderer.render(g.scene, cam);
    const { calls, triangles } = g.renderer.info.render;
    return { data: g.renderer.domElement.toDataURL('image/jpeg', 0.92), info: `${calls} draw calls, ${triangles} triangles` };
  }, view);
  writeFileSync(`${outDir}/${name}.jpg`, Buffer.from(data.split(',')[1], 'base64'));
  console.log(name, info);
}
await browser.close();
