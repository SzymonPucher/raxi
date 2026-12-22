import { HeightMap, WorldArea } from '../HeightMap';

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
  /** The surroundings of the cut. */
  private readonly near: WorldArea;

  constructor(natural: HeightMap, columns: number, private readonly cut: RoadCut, heights: ArrayLike<number>) {
    const { minX, maxX, minZ } = natural.area;
    const cell = (maxX - minX) / columns;
    super(natural.area, columns, (x, z) => {
      const ix = Math.round((x - minX) / cell);
      const iz = Math.round((z - minZ) / cell);
      return heights[iz * (columns + 1) + ix];
    });
    this.natural = natural;
    const all = [...cut.road, ...cut.path];
    // One grid cell further, because cells that straddle a wall are lowered as well.
    this.near = {
      minX: Math.min(...all.map((p) => p[0])) - cell * 2,
      maxX: Math.max(...all.map((p) => p[0])) + cell * 2,
      minZ: Math.min(...all.map((p) => p[1])) - cell * 2,
      maxZ: Math.max(...all.map((p) => p[1])) + cell * 2,
    };
  }

  override sample(x: number, z: number): number {
    const { minX, maxX, minZ, maxZ } = this.near;
    if (x < minX || x > maxX || z < minZ || z > maxZ || contains(this.cut.road, x, z)) {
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
