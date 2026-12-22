// Screenshots of each Mikołów landmark from a fixed viewpoint: node scripts/landmark-shots.mjs <url> <outDir>
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, outDir] = [process.argv[2], process.argv[3]];
const LANDMARKS = {
  ratusz_rynek: [-6.4, 145.6], bazylika_wojciecha: [358, 152], kosciol_ewangelicki: [-37, -250],
  mdk_mikolow: [6, 74], dworzec_pkp: [-322, -215], szpital_sw_jozefa: [333, 20], mosir_hala: [-232, 512],
  galeria_pik: [12, 362], starostwo_powiatowe: [-365, 63], lo_karola_miarki: [-714, 269],
  kaufland_mikolow: [-660, -148], policja_mikolow: [-662.4, -270.2], osiedle_mickiewicza: [-915, -35],
  osiedle_grunwaldzkie: [457.6, 319.9], auchan_mikolow: [-1071.6, -1038.7], zaklady_yazaki_industrial: [-795, -310],
};
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
page.on('pageerror', (e) => console.error('pageerror', e.message));
await page.addInitScript(() => {
  localStorage.setItem('raxi.v1', JSON.stringify({ settings: { graphicsPreset: 'medium', resolutionScale: 1, selectedMap: 'mikolow', masterVolume: 0 } }));
});
await page.goto(url);
await page.addStyleTag({ content: '#ui-root{display:none !important}' });
await page.waitForFunction(() => window.__RAXI__ && window.__RAXI__.loop, null, { timeout: 180000 });
for (const [id, [x, z]] of Object.entries(LANDMARKS)) {
  await page.evaluate(({ x, z }) => {
    const g = window.__RAXI__;
    g.loop.stop();
    const gy = g.map.heightMap.sample(x, z);
    // Stand 70 m south-west of the centre, a little above ground, and look at it.
    const cx = x - 45, cz = z + 45, cy = g.map.heightMap.sample(cx, cz) + 12;
    g.vehicle.setPositionAndYaw(cx, cy - 1, cz, 0);
    const cam = g.camera;
    cam.position.set(cx, cy + 4, cz);
    cam.lookAt(x, gy + 8, z);
    cam.updateMatrixWorld();
    g.renderer.render(g.scene, cam);
  }, { x, z });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${outDir}/${id}.png` });
  console.log('shot', id);
}
await browser.close();
