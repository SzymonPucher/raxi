/**
 * Writes blender/mikolow_streets/game_map.json: the ground heights, roads, landmarks and other fixed
 * things of the Mikołów map that the street models have to fit. Run it after changing any of them:
 *
 *    npx tsx blender/mikolow_streets/export_game_map.ts
 */
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createMapById } from '../../src/world/MapRegistry';

const here = dirname(fileURLToPath(import.meta.url));
const map = createMapById('mikolow');
/** The part of the map around the seven streets. */
const area = { minX: -1760, maxX: 1140, minZ: -1160, maxZ: 940 };
const inside = (x: number, z: number, margin = 0) =>
  x > area.minX - margin && x < area.maxX + margin && z > area.minZ - margin && z < area.maxZ + margin;
const round = (n: number) => Math.round(n * 100) / 100;

const { heightMap: ground } = map;
const cell = ground.cellSize;
const firstColumn = Math.floor((area.minX - ground.area.minX) / cell);
const lastColumn = Math.ceil((area.maxX - ground.area.minX) / cell);
const firstRow = Math.floor((area.minZ - ground.area.minZ) / cell);
const lastRow = Math.ceil((area.maxZ - ground.area.minZ) / cell);
const heights: number[][] = [];
for (let row = firstRow; row <= lastRow; row++) {
  const line: number[] = [];
  for (let column = firstColumn; column <= lastColumn; column++) {
    line.push(Math.round(ground.heights[row * ground.gridWidth + column] * 1000));
  }
  heights.push(line);
}

const roads = map.graph.edges.flatMap((e) => {
  const a = map.graph.getNode(e.from)!;
  const b = map.graph.getNode(e.to)!;
  if (!inside(a.x, a.z, 60) && !inside(b.x, b.z, 60)) return [];
  const walk = Math.max(0, e.sidewalkWidth ?? (e.roadType === 'country' ? 0.65 : 1.55));
  return [
    {
      id: e.id,
      name: e.name ?? '',
      type: e.roadType,
      from: e.from,
      to: e.to,
      a: [round(a.x), round(a.z)],
      b: [round(b.x), round(b.z)],
      width: e.width,
      // Seen along the edge, x east and z south: `left` lies towards -right = (dz, -dx)
      left: Math.max(0, e.sidewalkLeftWidth ?? walk),
      right: Math.max(0, e.sidewalkRightWidth ?? walk),
      ...(e.isOneWay ? { oneWay: true } : {}),
      ...(e.isShortcut ? { shortcut: true } : {}),
      ...(e.roundaboutCenter ? { ring: [round(e.roundaboutCenter.x), round(e.roundaboutCenter.z)] } : {}),
    },
  ];
});

const polygon = (points: Array<[number, number]>) => points.map(([x, z]) => [round(x), round(z)]);
const landmarks = map.landmarks
  .filter((l) => inside(l.x, l.z))
  .map((l) => ({
    id: l.id,
    outlines: (l.footprintParts ?? []).map((p) => polygon(p.polygon)),
    lots: (l.parkingLots ?? []).map((p) => polygon(p.polygon)),
  }));

// Around these the game paves its ground, see Terrain.ts.
const townHall = map.landmarks.find((l) => l.style === 'townhall')!;
const paved = map.landmarks
  .filter((l) => ['train_station', 'retail_center', 'townhall', 'mall', 'hospital'].includes(l.style))
  .map((l) => [l.x, l.z, l.footprintW * 0.9 + 24, l.footprintD * 0.9 + 24].map(round));

writeFileSync(
  join(here, 'game_map.json'),
  JSON.stringify({
    ground: {
      x0: ground.area.minX + firstColumn * cell,
      z0: ground.area.minZ + firstRow * cell,
      cell,
      unit: 0.001,
      heights,
    },
    townCentre: [townHall.x + 22, townHall.z - 25].map(round),
    paved,
    roads,
    landmarks,
    garages: map.garages.filter((g) => inside(g.x, g.z)).map((g) => ({ id: g.id, x: g.x, z: g.z, yaw: g.yaw })),
    ramps: map.ramps.filter((r) => inside(r.x, r.z)).map((r) => ({ id: r.id, x: r.x, z: r.z, yaw: r.yaw, width: r.width, length: r.length })),
    spots: map.sidewalkSpots.filter((s) => inside(s.x, s.z)).map((s) => [round(s.x), round(s.z)]),
    greenZones: (map.greenZones ?? []).map((g) => ({ kind: g.kind, polygon: polygon(g.polygon) })),
    railLines: (map.railLines ?? []).map((l) => polygon(l.points)),
    railwayBridges: map.railwayBridges ?? [],
    raisedRails: map.raisedRails ?? [],
  })
);
console.log(`${roads.length} road edges, ${heights.length} x ${heights[0].length} heights, ${landmarks.length} landmarks`);
