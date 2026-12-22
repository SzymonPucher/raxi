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
  };
});

writeFileSync(join(here, 'landmarks.json'), JSON.stringify({ map: 'mikolow', landmarks }, null, 1) + '\n');
console.log(`wrote ${landmarks.length} landmarks`);
