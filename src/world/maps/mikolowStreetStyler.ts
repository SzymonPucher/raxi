import { CustomBuildingDef, CustomBuildingStyle } from '../mapData';
import { MIKOLOW_STREET_PROFILES, ProfileRoof, StreetBuildingProfile } from './mikolowStreetProfiles';

export interface NamedSegment {
  ax: number;
  az: number;
  bx: number;
  bz: number;
  name: string;
}

/** Buildings farther than this from every street centreline keep their original look. */
export const STREET_PROFILE_MAX_DIST = 45;
const STOREY_H = 2.9;
const CELL = 64;

function hash2(x: number, z: number, salt: number): number {
  let h = Math.imul(Math.round(x * 10) ^ 0x9e3779b1, 0x85ebca6b) ^ Math.imul(Math.round(z * 10) + salt, 0xc2b2ae35);
  h ^= h >>> 15;
  h = Math.imul(h, 0x2c1b3c6d);
  h ^= h >>> 12;
  return (h >>> 0) / 0x100000000;
}

function pick<T>(list: readonly T[], r: number): T {
  return list[Math.min(list.length - 1, Math.floor(r * list.length))];
}

function pickWeighted(list: ReadonlyArray<[ProfileRoof, number]>, r: number): ProfileRoof {
  const total = list.reduce((s, [, w]) => s + w, 0);
  let acc = r * total;
  for (const [v, w] of list) {
    acc -= w;
    if (acc < 0) return v;
  }
  return list[list.length - 1][0];
}

function storeyHeight(range: [number, number], r: number, extra: number): number {
  const storeys = range[0] + Math.floor(r * (range[1] - range[0] + 1));
  return Number((storeys * STOREY_H + extra).toFixed(1));
}

function segDist(px: number, pz: number, s: NamedSegment): number {
  const dx = s.bx - s.ax;
  const dz = s.bz - s.az;
  const l2 = dx * dx + dz * dz || 1;
  const t = Math.max(0, Math.min(1, ((px - s.ax) * dx + (pz - s.az) * dz) / l2));
  return Math.hypot(px - s.ax - t * dx, pz - s.az - t * dz);
}

/** Spatial grid over street segments so each lookup checks only nearby segments. */
export class NearestStreetIndex {
  private cells = new Map<string, NamedSegment[]>();

  constructor(segments: readonly NamedSegment[]) {
    const pad = STREET_PROFILE_MAX_DIST;
    for (const s of segments) {
      const x0 = Math.floor((Math.min(s.ax, s.bx) - pad) / CELL);
      const x1 = Math.floor((Math.max(s.ax, s.bx) + pad) / CELL);
      const z0 = Math.floor((Math.min(s.az, s.bz) - pad) / CELL);
      const z1 = Math.floor((Math.max(s.az, s.bz) + pad) / CELL);
      for (let cx = x0; cx <= x1; cx++) {
        for (let cz = z0; cz <= z1; cz++) {
          const key = `${cx},${cz}`;
          let list = this.cells.get(key);
          if (!list) this.cells.set(key, (list = []));
          list.push(s);
        }
      }
    }
  }

  nearest(x: number, z: number): { name: string; dist: number } | null {
    const list = this.cells.get(`${Math.floor(x / CELL)},${Math.floor(z / CELL)}`);
    if (!list) return null;
    let best: NamedSegment | null = null;
    let bestD = Infinity;
    for (const s of list) {
      const d = segDist(x, z, s);
      if (d < bestD) {
        bestD = d;
        best = s;
      }
    }
    return best && bestD <= STREET_PROFILE_MAX_DIST ? { name: best.name, dist: bestD } : null;
  }
}

/** Restyles one filler building according to its street's observed profile. */
export function applyStreetProfile(b: CustomBuildingDef, p: StreetBuildingProfile): CustomBuildingDef {
  const style: CustomBuildingStyle = p.forceStyle?.[b.style] ?? b.style;
  const r = (salt: number) => hash2(b.x, b.z, salt);
  const out: CustomBuildingDef = { ...b, style };

  if (style === 'domek' && p.house) {
    out.color = pick(p.house.facadePalette, r(1));
    out.roofColor = pick(p.house.roofPalette, r(2));
    out.roofStyle = pickWeighted(p.house.roofs, r(3));
    out.h = storeyHeight(p.house.storeys, r(4), 0.6);
  } else if (style === 'blok' && p.blok) {
    out.color = pick(p.blok.facadePalette, r(1));
    out.h = storeyHeight(p.blok.storeys, r(4), 0.8);
  } else if (style === 'kamienica' && p.tenement) {
    out.color = pick(p.tenement.facadePalette, r(1));
    out.roofColor = pick(p.tenement.roofPalette, r(2));
    out.h = storeyHeight(p.tenement.storeys, r(4), 1.2);
  } else if ((style === 'retail' || style === 'industrial') && p.commercial) {
    out.roofColor = pick(p.commercial.roofPalette, r(2));
    if (p.commercial.facadePalette) out.color = pick(p.commercial.facadePalette, r(1));
  }
  return out;
}

/**
 * Restyles every filler building whose nearest street has an observed profile.
 * Buildings near unprofiled streets are returned unchanged.
 */
export function applyStreetProfiles(
  buildings: readonly CustomBuildingDef[],
  segments: readonly NamedSegment[],
  profiles: readonly StreetBuildingProfile[] = MIKOLOW_STREET_PROFILES
): CustomBuildingDef[] {
  if (profiles.length === 0) return buildings.slice();
  const byName = new Map(profiles.map((p) => [p.street, p]));
  const index = new NearestStreetIndex(segments);
  return buildings.map((b) => {
    const near = index.nearest(b.x, b.z);
    const profile = near ? byName.get(near.name) : undefined;
    return profile ? applyStreetProfile(b, profile) : b;
  });
}
