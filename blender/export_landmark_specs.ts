/**
 * Writes blender/landmarks.json: the Mikołów landmark footprints, heights and colours that
 * blender/build_landmarks.py models. Run it after changing a landmark in the game data:
 *
 *    npx tsx blender/export_landmark_specs.ts
 */
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createMapById } from '../src/world/MapRegistry';

const here = dirname(fileURLToPath(import.meta.url));
const map = createMapById('mikolow');

const rect = (x: number, z: number, w: number, d: number): Array<[number, number]> => [
  [x - w / 2, z - d / 2],
  [x + w / 2, z - d / 2],
  [x + w / 2, z + d / 2],
  [x - w / 2, z + d / 2],
];

/** Terrain around the footprints on a regular grid, relative to the ground at the landmark's centre. */
function groundGrid(points: Array<[number, number]>, base: number) {
  const margin = 12;
  const xs = points.map((p) => p[0]);
  const zs = points.map((p) => p[1]);
  const x0 = Math.floor(Math.min(...xs) - margin);
  const z0 = Math.floor(Math.min(...zs) - margin);
  const width = Math.max(...xs) + margin - x0;
  const depth = Math.max(...zs) + margin - z0;
  const step = Math.max(3, Math.ceil(Math.sqrt((width * depth) / 4000)));
  const nx = Math.ceil(width / step) + 1;
  const nz = Math.ceil(depth / step) + 1;
  const heights: number[] = [];
  for (let j = 0; j < nz; j++) {
    for (let i = 0; i < nx; i++) {
      heights.push(Number((map.heightMap.sample(x0 + i * step, z0 + j * step) - base).toFixed(2)));
    }
  }
  return { x0, z0, step, nx, nz, heights };
}

const landmarks = map.landmarks.map((lm) => {
  const parts =
    lm.footprintParts && lm.footprintParts.length > 0
      ? lm.footprintParts.map((p) => ({
          polygon: p.polygon,
          height: p.height ?? lm.height,
          color: p.color ?? lm.color,
          accentColor: p.accentColor ?? lm.accentColor,
          roofStyle: p.roofStyle ?? (lm.style === 'retail_center' ? 'flat_fascia' : 'flat'),
        }))
      : [
          {
            polygon: rect(lm.x, lm.z, lm.footprintW, lm.footprintD),
            height: lm.height,
            color: lm.color,
            accentColor: lm.accentColor,
            roofStyle: lm.style === 'retail_center' ? 'flat_fascia' : 'flat',
          },
        ];
  const ground = groundGrid(parts.flatMap((p) => p.polygon), map.heightMap.sample(lm.x, lm.z));
  return {
    id: lm.id,
    name: lm.name,
    style: lm.style,
    x: lm.x,
    z: lm.z,
    footprintW: lm.footprintW,
    footprintD: lm.footprintD,
    height: lm.height,
    color: lm.color,
    accentColor: lm.accentColor,
    parts,
    ground,
  };
});

writeFileSync(join(here, 'landmarks.json'), JSON.stringify({ map: 'mikolow', landmarks }) + '\n');
console.log(`wrote ${landmarks.length} landmarks`);
