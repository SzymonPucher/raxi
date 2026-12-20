import { CustomBuildingDef } from '../../mapData';
import { MIKOLOW_KAROLA_MIARKI_BUILDINGS } from './karolaMiarki';
import { MIKOLOW_KONSTANTEGO_PRUSA_BUILDINGS } from './konstantegoPrusa';
import { MIKOLOW_PSZCZYNSKA_BUILDINGS } from './pszczynska';
import { MIKOLOW_RYNEK_JANA_PAWLA_BUILDINGS } from './rynekJanaPawla';
import { MIKOLOW_STEFANA_OKRZEI_BUILDINGS } from './stefanaOkrzei';
import { MIKOLOW_SWIETEGO_WOJCIECHA_BUILDINGS } from './swietegoWojciecha';

export {
  MIKOLOW_KAROLA_MIARKI_BUILDINGS,
  MIKOLOW_KONSTANTEGO_PRUSA_BUILDINGS,
  MIKOLOW_PSZCZYNSKA_BUILDINGS,
  MIKOLOW_RYNEK_JANA_PAWLA_BUILDINGS,
  MIKOLOW_STEFANA_OKRZEI_BUILDINGS,
  MIKOLOW_SWIETEGO_WOJCIECHA_BUILDINGS,
};

export interface StreetViewModule {
  readonly id: string;
  readonly name: string;
  readonly buildings: readonly CustomBuildingDef[];
}

export const MIKOLOW_STREET_VIEW_MODULES: readonly StreetViewModule[] = [
  {
    id: 'rynek_jana_pawla',
    name: 'Rynek & ul. Jana Pawła II',
    buildings: MIKOLOW_RYNEK_JANA_PAWLA_BUILDINGS,
  },
  {
    id: 'karola_miarki',
    name: 'ul. Karola Miarki & ul. ks. Józefa Szafranka',
    buildings: MIKOLOW_KAROLA_MIARKI_BUILDINGS,
  },
  {
    id: 'konstantego_prusa',
    name: 'ul. Konstantego Prusa & ul. Kolejowa',
    buildings: MIKOLOW_KONSTANTEGO_PRUSA_BUILDINGS,
  },
  {
    id: 'swietego_wojciecha',
    name: 'ul. Świętego Wojciecha & ul. Powstańców Śląskich',
    buildings: MIKOLOW_SWIETEGO_WOJCIECHA_BUILDINGS,
  },
  {
    id: 'pszczynska',
    name: 'ul. Pszczyńska',
    buildings: MIKOLOW_PSZCZYNSKA_BUILDINGS,
  },
  {
    id: 'stefana_okrzei',
    name: 'ul. Stefana Okrzei',
    buildings: MIKOLOW_STEFANA_OKRZEI_BUILDINGS,
  },
];

interface IndexedStreetBuilding {
  readonly moduleId: string;
  readonly building: CustomBuildingDef;
  readonly polygon?: Array<[number, number]>;
  readonly minX: number;
  readonly maxX: number;
  readonly minZ: number;
  readonly maxZ: number;
}

const GRID_CELL_SIZE = 50;
const CROSS_STREET_DEDUP_DIST = 5.0;
const SAME_STREET_DEDUP_DIST = 1.5;

export function pointInPolygon2D(
  x: number,
  z: number,
  polygon: ReadonlyArray<readonly [number, number]>
): boolean {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i][0];
    const zi = polygon[i][1];
    const xj = polygon[j][0];
    const zj = polygon[j][1];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi + 1e-12) + xi) {
      inside = !inside;
    }
  }
  return inside;
}

export function polygonArea2D(polygon: ReadonlyArray<readonly [number, number]>): number {
  let area2 = 0;
  for (let i = 0; i < polygon.length; i++) {
    const [x0, z0] = polygon[i];
    const [x1, z1] = polygon[(i + 1) % polygon.length];
    area2 += x0 * z1 - x1 * z0;
  }
  return Math.abs(area2) * 0.5;
}

function normalizePolygon(
  polygon: Array<[number, number]> | undefined
): Array<[number, number]> | undefined {
  if (!polygon || polygon.length < 3) return undefined;
  let end = polygon.length;
  while (end > 3) {
    const first = polygon[0];
    const last = polygon[end - 1];
    if (Math.hypot(first[0] - last[0], first[1] - last[1]) < 1e-3) {
      end--;
    } else {
      break;
    }
  }
  return end === polygon.length ? polygon : polygon.slice(0, end);
}

function computeIndexedEntry(
  moduleId: string,
  raw: CustomBuildingDef
): IndexedStreetBuilding {
  const polygon = normalizePolygon(raw.polygon);
  const building =
    polygon && polygon !== raw.polygon ? { ...raw, polygon } : raw;

  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;

  if (polygon && polygon.length >= 3) {
    for (const [px, pz] of polygon) {
      if (px < minX) minX = px;
      if (px > maxX) maxX = px;
      if (pz < minZ) minZ = pz;
      if (pz > maxZ) maxZ = pz;
    }
  } else {
    const hw = building.w * 0.5;
    const hd = building.d * 0.5;
    minX = building.x - hw;
    maxX = building.x + hw;
    minZ = building.z - hd;
    maxZ = building.z + hd;
  }

  return { moduleId, building, polygon, minX, maxX, minZ, maxZ };
}

function cellKey(cx: number, cz: number): string {
  return `${cx},${cz}`;
}

function addToSpatialGrid(
  grid: Map<string, IndexedStreetBuilding[]>,
  entry: IndexedStreetBuilding
): void {
  const minCx = Math.floor(entry.minX / GRID_CELL_SIZE);
  const maxCx = Math.floor(entry.maxX / GRID_CELL_SIZE);
  const minCz = Math.floor(entry.minZ / GRID_CELL_SIZE);
  const maxCz = Math.floor(entry.maxZ / GRID_CELL_SIZE);

  for (let cx = minCx; cx <= maxCx; cx++) {
    for (let cz = minCz; cz <= maxCz; cz++) {
      const key = cellKey(cx, cz);
      let bucket = grid.get(key);
      if (!bucket) {
        bucket = [];
        grid.set(key, bucket);
      }
      bucket.push(entry);
    }
  }
}

function isDuplicateOf(
  candidate: IndexedStreetBuilding,
  existing: IndexedStreetBuilding
): boolean {
  const isCrossStreet = candidate.moduleId !== existing.moduleId;
  const distLimit = isCrossStreet
    ? CROSS_STREET_DEDUP_DIST
    : SAME_STREET_DEDUP_DIST;

  // Quick AABB rejection
  if (
    candidate.maxX + distLimit < existing.minX ||
    candidate.minX - distLimit > existing.maxX ||
    candidate.maxZ + distLimit < existing.minZ ||
    candidate.minZ - distLimit > existing.maxZ
  ) {
    return false;
  }

  const dist = Math.hypot(
    candidate.building.x - existing.building.x,
    candidate.building.z - existing.building.z
  );
  if (dist < distLimit) {
    return true;
  }

  if (
    existing.polygon &&
    pointInPolygon2D(candidate.building.x, candidate.building.z, existing.polygon)
  ) {
    return true;
  }

  if (
    candidate.polygon &&
    pointInPolygon2D(existing.building.x, existing.building.z, candidate.polygon)
  ) {
    return true;
  }

  return false;
}

const spatialGrid = new Map<string, IndexedStreetBuilding[]>();
const deduplicatedBuildings: CustomBuildingDef[] = [];

for (const mod of MIKOLOW_STREET_VIEW_MODULES) {
  for (const raw of mod.buildings) {
    const entry = computeIndexedEntry(mod.id, raw);
    const minCx = Math.floor((entry.minX - CROSS_STREET_DEDUP_DIST) / GRID_CELL_SIZE);
    const maxCx = Math.floor((entry.maxX + CROSS_STREET_DEDUP_DIST) / GRID_CELL_SIZE);
    const minCz = Math.floor((entry.minZ - CROSS_STREET_DEDUP_DIST) / GRID_CELL_SIZE);
    const maxCz = Math.floor((entry.maxZ + CROSS_STREET_DEDUP_DIST) / GRID_CELL_SIZE);

    let duplicate = false;
    const seen = new Set<IndexedStreetBuilding>();

    outer: for (let cx = minCx; cx <= maxCx; cx++) {
      for (let cz = minCz; cz <= maxCz; cz++) {
        const bucket = spatialGrid.get(cellKey(cx, cz));
        if (!bucket) continue;
        for (const existing of bucket) {
          if (seen.has(existing)) continue;
          seen.add(existing);
          if (isDuplicateOf(entry, existing)) {
            duplicate = true;
            break outer;
          }
        }
      }
    }

    if (!duplicate) {
      deduplicatedBuildings.push(entry.building);
      addToSpatialGrid(spatialGrid, entry);
    }
  }
}

/**
 * Combined, deduplicated Street View verified polygonal buildings across all 6
 * Mikołów downtown & arterial street modules.
 */
export const MIKOLOW_STREET_VIEW_BUILDINGS: readonly CustomBuildingDef[] =
  deduplicatedBuildings;

/**
 * Fast spatial overlap check used by `mikolowData.ts` to suppress only generic
 * `RAW_BUILDINGS` boxes that overlap a Street View verified polygonal building,
 * without blanking out unmodeled surrounding blocks.
 */
export function overlapsStreetViewBuilding(
  x: number,
  z: number,
  w: number,
  d: number,
  rotY = 0
): boolean {
  const cos = Math.cos(rotY);
  const sin = Math.sin(rotY);
  const hw = w * 0.5;
  const hd = d * 0.5;
  const aabbHw = Math.abs(hw * cos) + Math.abs(hd * sin);
  const aabbHd = Math.abs(hw * sin) + Math.abs(hd * cos);

  const minX = x - aabbHw;
  const maxX = x + aabbHw;
  const minZ = z - aabbHd;
  const maxZ = z + aabbHd;

  const minCx = Math.floor((minX - 1.5) / GRID_CELL_SIZE);
  const maxCx = Math.floor((maxX + 1.5) / GRID_CELL_SIZE);
  const minCz = Math.floor((minZ - 1.5) / GRID_CELL_SIZE);
  const maxCz = Math.floor((maxZ + 1.5) / GRID_CELL_SIZE);

  const pointInRawBox = (px: number, pz: number, shrink: number): boolean => {
    const dx = px - x;
    const dz = pz - z;
    const lx = dx * cos - dz * sin;
    const lz = dx * sin + dz * cos;
    return (
      Math.abs(lx) <= Math.max(0.4, hw - shrink) &&
      Math.abs(lz) <= Math.max(0.4, hd - shrink)
    );
  };

  // Sample points inset slightly from the generic box perimeter so touching party
  // walls do not falsely suppress unmodeled neighbors, while overlapping boxes do.
  const sx = hw * 0.72;
  const sz = hd * 0.72;
  const rawSamples: Array<[number, number]> = [
    [x, z],
    [x + sx * cos + sz * sin, z - sx * sin + sz * cos],
    [x + sx * cos - sz * sin, z - sx * sin - sz * cos],
    [x - sx * cos + sz * sin, z + sx * sin + sz * cos],
    [x - sx * cos - sz * sin, z + sx * sin - sz * cos],
    [x + sx * cos, z - sx * sin],
    [x - sx * cos, z + sx * sin],
    [x + sz * sin, z + sz * cos],
    [x - sz * sin, z - sz * cos],
  ];

  const seen = new Set<IndexedStreetBuilding>();
  for (let cx = minCx; cx <= maxCx; cx++) {
    for (let cz = minCz; cz <= maxCz; cz++) {
      const bucket = spatialGrid.get(cellKey(cx, cz));
      if (!bucket) continue;

      for (const sv of bucket) {
        if (seen.has(sv)) continue;
        seen.add(sv);

        if (
          sv.maxX + 0.5 < minX ||
          sv.minX - 0.5 > maxX ||
          sv.maxZ + 0.5 < minZ ||
          sv.minZ - 0.5 > maxZ
        ) {
          continue;
        }

        if (Math.hypot(x - sv.building.x, z - sv.building.z) < 2.5) {
          return true;
        }

        if (pointInRawBox(sv.building.x, sv.building.z, 0.2)) {
          return true;
        }

        if (sv.polygon) {
          for (const [rx, rz] of rawSamples) {
            if (pointInPolygon2D(rx, rz, sv.polygon)) {
              return true;
            }
          }
          // Check polygon vertices nudged slightly inward toward centroid
          for (const [vx, vz] of sv.polygon) {
            const ix = vx + (sv.building.x - vx) * 0.12;
            const iz = vz + (sv.building.z - vz) * 0.12;
            if (pointInRawBox(ix, iz, 0.25)) {
              return true;
            }
          }
        } else {
          // Axis-aligned fallback with small margin
          if (
            sv.maxX - 0.3 > minX &&
            sv.minX + 0.3 < maxX &&
            sv.maxZ - 0.3 > minZ &&
            sv.minZ + 0.3 < maxZ
          ) {
            return true;
          }
        }
      }
    }
  }

  return false;
}
