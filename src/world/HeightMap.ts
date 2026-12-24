/** A rectangle of the world, in metres. */
export interface WorldArea {
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
}

/**
 * Single authoritative heightmap for the entire world.
 * Guarantees there is strictly ONE ground height at any (x, z) coordinate,
 * matching Three.js PlaneGeometry triangulation (rotated -PI/2 around X) identically.
 */
export class HeightMap {
  public readonly area: WorldArea;
  /** Square grid cells along x and along z. */
  public readonly columns: number;
  public readonly rows: number;
  public readonly cellSize: number;
  public readonly gridWidth: number;
  public readonly heights: Float32Array;

  /**
   * @param area a rectangle, or half the side of a square around the origin
   * @param columns number of grid cells along x
   */
  constructor(area: WorldArea | number, columns: number, heightFn: (x: number, z: number) => number) {
    this.area = typeof area === 'number' ? { minX: -area, maxX: area, minZ: -area, maxZ: area } : area;
    const { minX, maxX, minZ, maxZ } = this.area;
    this.columns = columns;
    this.cellSize = (maxX - minX) / columns;
    this.rows = Math.round((maxZ - minZ) / this.cellSize);
    this.gridWidth = columns + 1;
    this.heights = new Float32Array(this.gridWidth * (this.rows + 1));

    for (let iz = 0; iz <= this.rows; iz++) {
      const z = minZ + iz * this.cellSize;
      for (let ix = 0; ix <= columns; ix++) {
        const x = minX + ix * this.cellSize;
        this.heights[iz * this.gridWidth + ix] = heightFn(x, z);
      }
    }
  }

  /** Levels the grid points inside a rectangle to their mean height, for things that must not tilt. */
  levelArea(minX: number, minZ: number, maxX: number, maxZ: number): void {
    const inside: number[] = [];
    for (let iz = 0; iz <= this.rows; iz++) {
      const z = this.area.minZ + iz * this.cellSize;
      if (z < minZ || z > maxZ) continue;
      for (let ix = 0; ix <= this.columns; ix++) {
        const x = this.area.minX + ix * this.cellSize;
        if (x >= minX && x <= maxX) inside.push(iz * this.gridWidth + ix);
      }
    }
    const mean = inside.reduce((sum, i) => sum + this.heights[i], 0) / inside.length;
    for (const i of inside) this.heights[i] = mean;
  }

  /** Lowers the ground around a point: by `depth` in the middle, and less and less towards `radius`. */
  hollow(x: number, z: number, radius: number, depth: number): void {
    for (let iz = 0; iz <= this.rows; iz++) {
      const dz = this.area.minZ + iz * this.cellSize - z;
      if (Math.abs(dz) >= radius) continue;
      for (let ix = 0; ix <= this.columns; ix++) {
        const away = Math.hypot(this.area.minX + ix * this.cellSize - x, dz);
        if (away < radius) this.heights[iz * this.gridWidth + ix] -= (depth * (1 + Math.cos((Math.PI * away) / radius))) / 2;
      }
    }
  }

  /**
   * Exact barycentric height sample matching Three.js PlaneGeometry triangles (a,b,d) and (b,c,d).
   */
  sample(x: number, z: number): number {
    const gx = (x - this.area.minX) / this.cellSize;
    const gz = (z - this.area.minZ) / this.cellSize;

    const ix = Math.max(0, Math.min(this.columns - 1, Math.floor(gx)));
    const iz = Math.max(0, Math.min(this.rows - 1, Math.floor(gz)));
    const fx = Math.max(0, Math.min(1, gx - ix));
    const fz = Math.max(0, Math.min(1, gz - iz));

    const gw = this.gridWidth;
    const hA = this.heights[iz * gw + ix]; // (0, 0)
    const hD = this.heights[iz * gw + (ix + 1)]; // (1, 0)
    const hB = this.heights[(iz + 1) * gw + ix]; // (0, 1)
    const hC = this.heights[(iz + 1) * gw + (ix + 1)]; // (1, 1)

    // Diagonal connects B (0,1) to D (1,0): fx + fz <= 1 is triangle (A, B, D)
    if (fx + fz <= 1) {
      return hA + fx * (hD - hA) + fz * (hB - hA);
    }
    return hC + (1 - fx) * (hB - hC) + (1 - fz) * (hD - hC);
  }

  /**
   * Returns approximate surface slope pitch along (dirX, dirZ) for orienting vehicles on hills.
   */
  sampleSlope(x: number, z: number, dirX: number, dirZ: number): number {
    const step = 1.5;
    const hAhead = this.sample(x + dirX * step, z + dirZ * step);
    const hBehind = this.sample(x - dirX * step, z - dirZ * step);
    return Math.atan2(hAhead - hBehind, step * 2);
  }

  /**
   * Returns unit surface normal at (x, z) via central differences.
   */
  sampleNormal(x: number, z: number): { x: number; y: number; z: number } {
    const eps = 1.0;
    const hx = (this.sample(x + eps, z) - this.sample(x - eps, z)) / (2 * eps);
    const hz = (this.sample(x, z + eps) - this.sample(x, z - eps)) / (2 * eps);
    const invLen = 1 / Math.hypot(hx, 1, hz);
    return { x: -hx * invLen, y: invLen, z: -hz * invLen };
  }
}
