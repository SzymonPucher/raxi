import * as THREE from 'three';
import { Rng } from '../core/Rng';
import { CustomBuildingDef, MapDefinition, findPedestrianArea, isInsidePolygon } from './mapData';

/**
 * Finds the ground-floor walls that look onto the pedestrian area and shares them out between shops
 * and house doors (models: blender/square_shops.py). Fronts are as wide as one or two windows of the
 * painted house walls, so that they never cut a window in half.
 */
export interface FrontPlacement {
  kind: 'shop' | 'door';
  /** Middle of the front, on the wall and at the height of the pavement */
  x: number;
  y: number;
  z: number;
  /** Turns a front that faces -Z away from the wall */
  yaw: number;
  /** Relative to the size of the model */
  scaleX: number;
  scaleY: number;
}

interface Wall {
  /** Left end for someone who stands in front of it */
  x: number;
  z: number;
  /** Direction to the right along the wall, and out of the house */
  right: [number, number];
  out: [number, number];
  length: number;
  /** Width of one window with the wall around it */
  bay: number;
  /** Where the first window starts */
  offset: number;
  /** Top of the ground floor, and how far a front may reach above it before it covers a window */
  floorTop: number;
  spare: number;
}

/** As modelled in square_shops.py: a door is one window wide, a shop two. */
const BAY = 2.375;
const HEIGHT = 3.1;
const PAVING_LIFT = 0.04;

export function planShopfronts(map: MapDefinition): FrontPlacement[] {
  const zone = map.pedestrianZone;
  if (!zone) return [];
  const xs = zone.areas.flatMap((a) => a.polygon.map((p) => p[0]));
  const zs = zone.areas.flatMap((a) => a.polygon.map((p) => p[1]));
  const [minX, maxX, minZ, maxZ] = [
    Math.min(...xs),
    Math.max(...xs),
    Math.min(...zs),
    Math.max(...zs),
  ];
  const houses = (map.customBuildings ?? [])
    .filter((b) => b.x > minX - 40 && b.x < maxX + 40 && b.z > minZ - 40 && b.z < maxZ + 40)
    .map((b) => ({ def: b, outline: outlineOf(b) }));
  const isFree = (x: number, z: number) =>
    findPedestrianArea(map, x, z) !== null && !houses.some((h) => isInsidePolygon(x, z, h.outline));

  const fronts: FrontPlacement[] = [];
  for (const { def, outline } of houses) {
    for (const wall of wallsOf(def, outline, map)) {
      const bays = Math.floor((wall.length - wall.offset) / wall.bay + 0.01);
      const at = (along: number, out: number): [number, number] => [
        wall.x + wall.right[0] * along + wall.out[0] * out,
        wall.z + wall.right[1] * along + wall.out[1] * out,
      ];
      const open = Array.from({ length: bays }, (_, i) =>
        [0.05, 0.5, 0.95].every((t) => isFree(...at(wall.offset + (i + t) * wall.bay, 0.9)))
      );
      const rng = new Rng(`${wall.x.toFixed(1)}:${wall.z.toFixed(1)}`);
      const put = (kind: FrontPlacement['kind'], first: number, count: number) => {
        const [x, z] = at(wall.offset + (first + count / 2) * wall.bay, 0);
        const [gx, gz] = at(wall.offset + (first + count / 2) * wall.bay, 0.4);
        const y = map.heightMap.sample(gx, gz) + PAVING_LIFT;
        const top = THREE.MathUtils.clamp(y + HEIGHT, wall.floorTop, wall.floorTop + wall.spare);
        fronts.push({
          kind,
          x,
          y,
          z,
          yaw: Math.atan2(-wall.out[0], -wall.out[1]),
          scaleX: wall.bay / BAY,
          scaleY: (top - y) / HEIGHT,
        });
      };
      for (let i = 0; i < bays;) {
        let end = i;
        while (end < bays && open[end]) end++;
        // One door to the flats upstairs per house, the rest is shops with a plain window here and there
        const door = end - i >= 3 ? i + 2 * rng.int(0, Math.floor((end - i - 1) / 2)) : -1;
        while (i < end) {
          if (i === door) {
            put('door', i, 1);
            i++;
          } else if (i + 1 < end && i + 1 !== door) {
            if (rng.chance(0.85)) put('shop', i, 2);
            i += 2;
          } else {
            i++;
          }
        }
        i = end + 1;
      }
    }
  }
  return fronts;
}

/** Corners of the house, so that outside is on the left of each side (as buildCustomBuildings has it). */
function outlineOf(b: CustomBuildingDef): Array<[number, number]> {
  if (b.polygon && b.polygon.length >= 3) {
    const area = b.polygon.reduce((sum, [x, z], i) => {
      const [nx, nz] = b.polygon![(i + 1) % b.polygon!.length];
      return sum + x * nz - nx * z;
    }, 0);
    return area >= 0 ? b.polygon : b.polygon.slice().reverse();
  }
  const cos = Math.cos(b.rotY ?? 0);
  const sin = Math.sin(b.rotY ?? 0);
  return [
    [-0.5, -0.5],
    [0.5, -0.5],
    [0.5, 0.5],
    [-0.5, 0.5],
  ].map(([sx, sz]) => [
    b.x + sx * b.w * cos + sz * b.d * sin,
    b.z - sx * b.w * sin + sz * b.d * cos,
  ]);
}

/** Walls with the grid of their painted windows, which follows the texture scales in CityBuilder. */
function wallsOf(
  b: CustomBuildingDef,
  outline: Array<[number, number]>,
  map: MapDefinition
): Wall[] {
  const isPolygon = b.polygon !== undefined && b.polygon.length >= 3;
  let ground = map.heightMap.sample(b.x, b.z);
  let floorTop = ground + 3.02;
  let spare = 0.42;
  if (isPolygon) {
    const cx = outline.reduce((sum, p) => sum + p[0], 0) / outline.length;
    const cz = outline.reduce((sum, p) => sum + p[1], 0) / outline.length;
    ground = map.heightMap.sample(cx, cz);
    floorTop = ground + 3.02;
  } else if (b.style === 'kamienica') {
    floorTop = ground + Math.min(3.3, b.h * 0.32) + 0.16;
    spare = 0.36;
  } else {
    return [];
  }
  return outline.map(([ax, az], i) => {
    const [bx, bz] = outline[(i + 1) % outline.length];
    const length = Math.hypot(bx - ax, bz - az);
    const dir: [number, number] = [(bx - ax) / length, (bz - az) / length];
    // Seen from outside a is the right-hand end. Polygon walls start their windows there, boxes on the left.
    let bay = isPolygon ? 9.5 / 4 : length / (4 * Math.max(0.5, b.w / 9));
    // Boxes squeeze as many windows into their short sides as into the long ones
    bay *= Math.max(1, Math.round(BAY / bay));
    return {
      x: bx,
      z: bz,
      right: [-dir[0], -dir[1]],
      out: [dir[1], -dir[0]],
      length,
      bay,
      offset: isPolygon ? length % bay : 0,
      floorTop,
      spare,
    };
  });
}
