import { HeightMap } from '../HeightMap';

type Point = [number, number];

/** A road that dips below the surrounding ground between retaining walls. */
export interface RoadCut {
  /** Outline of the sunken road; the height grid holds its floor. */
  road: Point[];
  /** Outline of the footpath beside it, which dips less. */
  path: Point[];
  /** Points along the middle of the footpath with how far it lies below the ground: [x, z, drop]. */
  dip: Array<[number, number, number]>;
}

function contains(ring: Point[], x: number, z: number): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, zi] = ring[i];
    const [xj, zj] = ring[j];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}

/**
 * Height map of a town with a road underpass. A 4 m grid cannot hold a vertical retaining wall, so
 * around the walls the height comes from the exact outlines instead: the floor inside the cut, the
 * undisturbed ground beside it.
 */
export class TownHeightMap extends HeightMap {
  /** The same terrain without the cut. */
  public readonly natural: HeightMap;
  private readonly minX: number;
  private readonly maxX: number;
  private readonly minZ: number;
  private readonly maxZ: number;

  constructor(natural: HeightMap, segments: number, private readonly cut: RoadCut, heights: ArrayLike<number>) {
    const grid = segments + 1;
    const cell = (natural.worldHalfSize * 2) / segments;
    super(natural.worldHalfSize, segments, (x, z) => {
      const ix = Math.round((x + natural.worldHalfSize) / cell);
      const iz = Math.round((z + natural.worldHalfSize) / cell);
      return heights[iz * grid + ix];
    });
    this.natural = natural;
    const all = [...cut.road, ...cut.path];
    // One grid cell further, because cells that straddle a wall are lowered as well.
    this.minX = Math.min(...all.map((p) => p[0])) - cell * 2;
    this.maxX = Math.max(...all.map((p) => p[0])) + cell * 2;
    this.minZ = Math.min(...all.map((p) => p[1])) - cell * 2;
    this.maxZ = Math.max(...all.map((p) => p[1])) + cell * 2;
  }

  override sample(x: number, z: number): number {
    if (x < this.minX || x > this.maxX || z < this.minZ || z > this.maxZ || contains(this.cut.road, x, z)) {
      return super.sample(x, z);
    }
    const ground = this.natural.sample(x, z);
    return contains(this.cut.path, x, z) ? ground - this.pathDrop(x, z) : ground;
  }

  private pathDrop(x: number, z: number): number {
    const dip = this.cut.dip;
    let best = Infinity;
    let drop = 0;
    for (let i = 0; i < dip.length - 1; i++) {
      const [ax, az, a] = dip[i];
      const [bx, bz, b] = dip[i + 1];
      const dx = bx - ax;
      const dz = bz - az;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
      const d = (x - ax - dx * t) ** 2 + (z - az - dz * t) ** 2;
      if (d < best) {
        best = d;
        drop = a + (b - a) * t;
      }
    }
    return drop;
  }
}
