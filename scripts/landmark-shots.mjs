// Screenshots of each Mikołów landmark from a fixed viewpoint, for before/after comparisons:
//   node scripts/landmark-shots.mjs <url> <outDir> [id,id,...|all] [turn]
// `turn` swings every camera round by that many degrees and lifts it, to check the other sides.
// The page is rendered with software GL, so the game loop is stopped and one frame is drawn per shot.
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, outDir, only = 'all', turn = '0'] = process.argv.slice(2);

// Looked-at point (x, z), camera bearing from it in degrees (0 = north, 90 = east), distance and
// camera height above the ground there, and the height of the looked-at point.
const VIEWS = {
  ratusz_rynek: [14, 138, 50, 40, 5, 7],
  bazylika_wojciecha: [345, 143, 338, 56, 7, 20],
  kosciol_ewangelicki: [-36, -243, 150, 58, 7, 19],
  mdk_mikolow: [36, 82, 78, 28, 4, 5],
  dworzec_pkp: [-324, -208, 125, 36, 6, 3],
  szpital_sw_jozefa: [316, 37, 210, 34, 8, 7],
  mosir_hala: [-234, 526, 118, 62, 16, 5],
  galeria_pik: [8, 378, 140, 62, 14, 4],
  starostwo_powiatowe: [-366, 72, 70, 56, 10, 5],
  lo_karola_miarki: [-692, 272, 75, 46, 6, 6],
  kaufland_mikolow: [-690, -128, 100, 52, 9, 4],
  policja_mikolow: [-655, -272, 100, 44, 6, 8],
  osiedle_mickiewicza: [-905, 38, 222, 52, 12, 4],
  osiedle_grunwaldzkie: [462, 345, 195, 60, 14, 5],
  auchan_mikolow: [-1302, -960, 262, 62, 10, 4],
  zaklady_yazaki_industrial: [-815, -300, 165, 62, 16, 4],
};

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
page.on('pageerror', (e) => console.error('pageerror', e.message));
page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text()) && console.error(m.text()));
await page.addInitScript(() => {
  localStorage.setItem('raxi.v1', JSON.stringify({ settings: { graphicsPreset: 'medium', resolutionScale: 1, adaptiveResolution: false, selectedMap: 'mikolow', masterVolume: 0 } }));
});
await page.goto(url);
await page.addStyleTag({ content: '#ui-root{display:none !important}' });
await page.waitForFunction(() => window.__RAXI__ && window.__RAXI__.loop, null, { timeout: 180000 });
await page.evaluate(() => window.__RAXI__.loop.stop());
for (const [id, [x, z, bearing, d, up, lookUp]] of Object.entries(VIEWS)) {
  if (only !== 'all' && !only.split(',').includes(id)) continue;
  const view = Number(turn) ? { x, z, bearing: bearing + Number(turn), d: d * 1.3, up: up + d * 0.55, lookUp } : { x, z, bearing, d, up, lookUp };
  const data = await page.evaluate(({ x, z, bearing, d, up, lookUp }) => {
    const g = window.__RAXI__;
    const a = (bearing * Math.PI) / 180;
    const cx = x + d * Math.sin(a);
    const cz = z - d * Math.cos(a);
    const hm = g.map.heightMap;
    const cam = g.camera;
    cam.position.set(cx, Math.max(hm.sample(cx, cz), hm.sample(x, z)) + up, cz);
    cam.lookAt(x, hm.sample(x, z) + lookUp, z);
    cam.fov = 55;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld();
    // Load the surroundings of this spot, and move the sun's shadow box there
    g.city.updateVisibility(x, z, 600, 150);
    if (g.sunLight) {
      const offset = g.sunLight.position.clone().sub(g.sunLight.target.position);
      g.sunLight.target.position.set(x, hm.sample(x, z), z);
      g.sunLight.position.copy(g.sunLight.target.position).add(offset);
      g.sunLight.target.updateMatrixWorld();
      g.sunLight.updateMatrixWorld();
      g.renderer.shadowMap.needsUpdate = true;
    }
    g.renderer.render(g.scene, cam);
    return g.renderer.domElement.toDataURL('image/jpeg', 0.92);
  }, view);
  writeFileSync(`${outDir}/${id}.jpg`, Buffer.from(data.split(',')[1], 'base64'));
  console.log('shot', id);
}
await browser.close();
