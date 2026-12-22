// Pictures of the Blender people under the game's light, to judge models and movements:
//   npx vite            (the dev server: the page imports the game's own modules)
//   node scripts/people-shots.mjs <url> <out.jpg> models [name,name,...|all] [clip] [heading in degrees] [columns]
//   FACE=1 in front of it shows only the heads
//   node scripts/people-shots.mjs <url> <out.jpg> strip <name> <clip> [heading] [steps]
// "models" lines people up, "strip" shows one movement step by step from left to right.
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, out, mode, names = 'all', clip = 'idle', heading = '25', count = '10'] = process.argv.slice(2);

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('pageerror', e.message));
page.on('console', (m) => m.type() === 'error' && !/404/.test(m.text()) && console.error(m.text()));
// Any page of the dev server will do, but not the game itself
await page.goto(new URL('/package.json', url).href);
const data = await page.evaluate(async ({ mode, names, clip, heading, count, face }) => {
  const { Crowd } = await import('/src/people/Crowd.ts');
  // Under the very address the crowd uses, which changes when the file is edited: it holds the loaded models
  const source = await (await fetch('/src/people/Crowd.ts')).text();
  const models = await import(source.match(/"(\/src\/people\/PeopleModels\.ts[^"]*)"/)[1]);
  const cast = await import('/src/people/cast.ts');
  const { PASSENGER_TYPES } = await import('/src/gameplay/Passenger.ts');
  const THREE = await import('/node_modules/.vite/deps/three.js').catch(() => import('/node_modules/three/build/three.module.js'));
  await models.loadPeopleModels();
  const colorsOf = (name) => {
    if (cast.PASSENGER_LOOKS[name]) return { ...cast.PASSENGER_LOOKS[name].colors, top: PASSENGER_TYPES[name].shirtColor };
    if (cast.RIDER_LOOKS[name]) return cast.RIDER_LOOKS[name].colors;
    for (let i = 0; i < 40; i++) if (cast.lookOfWalker(i).model === name) return cast.lookOfWalker(i).colors;
    return {};
  };
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xa9c4d6);
  scene.add(new THREE.HemisphereLight(0xd9f2ff, 0x5c6b4d, 0.85));
  const sun = new THREE.DirectionalLight(0xfff6dc, 1.35);
  sun.position.set(4, 9, 7);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 6, bottom: -6 });
  scene.add(sun);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshLambertMaterial({ color: 0x9a9a96 }));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);
  const crowd = new Crowd();
  scene.add(crowd.group);
  const list = mode === 'strip' ? Array(count).fill(names) : names === 'all' ? models.PERSON_MODEL_NAMES : names.split(',');
  const columns = Math.min(count, list.length);
  const rows = Math.ceil(list.length / columns);
  const gap = face ? 0.42 : clip.startsWith('hail') || clip.startsWith('ride') || clip === 'leap' ? 1.35 : 1.0;
  const pictures = [];
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const width = Math.min(1900, columns * (face ? 380 : 260));
  const height = Math.round((width / (columns * gap)) * (face ? 0.55 : 2.35));
  renderer.setSize(width, height);
  const camera = new THREE.PerspectiveCamera(12, width / height, 0.5, 100);
  for (let r = 0; r < rows; r++) {
    const people = list.slice(r * columns, (r + 1) * columns).map((name, i) => {
      const p = crowd.add(name, clip, colorsOf(name));
      p.position.x = (i - (columns - 1) / 2) * gap;
      if (face && models.getPersonModel(name).rig === models.getPersonModel('womanCoat').rig) p.position.y = 0.12;
      p.yaw = (heading * Math.PI) / 180;
      const { duration, loop } = models.getPersonModel(name).rig.clips.get(clip);
      p.time = mode === 'strip' ? (i / (loop ? columns : columns - 1)) * duration * 0.9999 : duration * 0.1;
      if (clip.startsWith('ride') && cast.RIDER_LOOKS[name]) {
        const { board, wheel, wheelRadius } = models.buildBoard(cast.RIDER_LOOKS[name].accent);
        const material = new THREE.MeshLambertMaterial({ vertexColors: true });
        const mesh = new THREE.Mesh(board, material);
        const tyre = new THREE.Mesh(wheel, material);
        tyre.position.y = wheelRadius;
        mesh.add(tyre);
        mesh.castShadow = tyre.castShadow = true;
        mesh.position.copy(p.position);
        mesh.rotation.y = p.yaw;
        scene.add(mesh);
        p.extra = mesh;
      }
      return p;
    });
    const far = (columns * gap) / 2 / Math.tan((6 * Math.PI) / 180) / (width / height);
    camera.position.set(0, 1.6 + (face ? 0 : far * 0.08), far);
    camera.lookAt(0, face ? 1.58 : 0.98, 0);
    crowd.update(0, 0, 0);
    renderer.render(scene, camera);
    pictures.push(await createImageBitmap(renderer.domElement));
    for (const p of people) {
      crowd.remove(p);
      if (p.extra) scene.remove(p.extra);
    }
  }
  const sheet = document.createElement('canvas');
  sheet.width = width;
  sheet.height = height * rows;
  pictures.forEach((p, i) => sheet.getContext('2d').drawImage(p, 0, i * height));
  return sheet.toDataURL('image/jpeg', 0.93);
}, { mode, names, clip, heading: Number(heading), count: Number(count), face: !!process.env.FACE });
writeFileSync(out, Buffer.from(data.split(',')[1], 'base64'));
await browser.close();
