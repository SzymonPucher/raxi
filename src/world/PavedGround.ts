import * as THREE from 'three';
import type { WorldArea } from './HeightMap';
import type { RoadGraph } from './RoadGraph';

/** Edge length of the squares the ground is divided into, in metres. */
const CELL = 0.5;
/** Squares whose middle lies this close to an edge belong to it, so that no seam stays open between two triangles. */
const SEAM = 1e-3;

/**
 * Where the ground is made for wheels or feet: streets, pavements, car parks, squares and drives.
 * Everywhere else is off-road. It is read off the surfaces that are drawn, so that the taxi feels
 * what the player sees.
 */
export class PavedGround {
  private readonly columns: number;
  private readonly rows: number;
  /** One bit for each square. */
  private readonly bits: Uint8Array;

  constructor(private readonly area: WorldArea) {
    this.columns = Math.ceil((area.maxX - area.minX) / CELL);
    this.rows = Math.ceil((area.maxZ - area.minZ) / CELL);
    this.bits = new Uint8Array(Math.ceil((this.columns * this.rows) / 8));
  }

  isPaved(x: number, z: number): boolean {
    const column = Math.floor((x - this.area.minX) / CELL);
    const row = Math.floor((z - this.area.minZ) / CELL);
    if (column < 0 || row < 0 || column >= this.columns || row >= this.rows) return false;
    const at = row * this.columns + column;
    return (this.bits[at >> 3] & (1 << (at & 7))) !== 0;
  }

  /** Marks a triangle as paved or, with `paved` false, as open ground again. */
  addTriangle(ax: number, az: number, bx: number, bz: number, cx: number, cz: number, paved = true): void {
    const { minZ } = this.area;
    const first = Math.max(0, Math.ceil((Math.min(az, bz, cz) - minZ - SEAM) / CELL - 0.5));
    const last = Math.min(this.rows - 1, Math.floor((Math.max(az, bz, cz) - minZ + SEAM) / CELL - 0.5));
    for (let row = first; row <= last; row++) {
      const z = minZ + (row + 0.5) * CELL;
      let from = Infinity;
      let to = -Infinity;
      const cross = (x0: number, z0: number, x1: number, z1: number) => {
        if (z < Math.min(z0, z1) - SEAM || z > Math.max(z0, z1) + SEAM) return;
        const t = z0 === z1 ? 0 : Math.max(0, Math.min(1, (z - z0) / (z1 - z0)));
        const x = x0 + (x1 - x0) * t;
        from = Math.min(from, x, z0 === z1 ? x1 : x);
        to = Math.max(to, x, z0 === z1 ? x1 : x);
      };
      cross(ax, az, bx, bz);
      cross(bx, bz, cx, cz);
      cross(cx, cz, ax, az);
      this.fillRow(row, from, to, paved);
    }
  }

  addBox(minX: number, minZ: number, maxX: number, maxZ: number): void {
    this.addTriangle(minX, minZ, maxX, minZ, maxX, maxZ);
    this.addTriangle(minX, minZ, maxX, maxZ, minX, maxZ);
  }

  /**
   * All streets at their full width, whatever they are drawn as: some lanes are bare earth, and drawn
   * roads leave small gaps in sharp bends. Roundabouts are left to their drawing, because they are round.
   */
  addStreets(graph: RoadGraph): void {
    for (const { from, to, width, isRoundabout } of graph.edges) {
      const [a, b] = [graph.getNode(from)!, graph.getNode(to)!];
      if (!isRoundabout) this.addRoad(a.x, a.z, b.x, b.z, width);
    }
  }

  /** A straight road with round ends, so that it joins the next one. */
  private addRoad(ax: number, az: number, bx: number, bz: number, width: number): void {
    const half = width / 2;
    const length = Math.hypot(bx - ax, bz - az);
    if (length > 0) {
      const [sx, sz] = [(-(bz - az) / length) * half, ((bx - ax) / length) * half];
      this.addTriangle(ax + sx, az + sz, bx + sx, bz + sz, bx - sx, bz - sz);
      this.addTriangle(ax + sx, az + sz, bx - sx, bz - sz, ax - sx, az - sz);
    }
    for (const [x, z] of [[ax, az], [bx, bz]]) {
      const sides = 12;
      for (let i = 0; i < sides; i++) {
        const [a, b] = [(i / sides) * Math.PI * 2, ((i + 1) / sides) * Math.PI * 2];
        this.addTriangle(x, z, x + Math.cos(a) * half, z + Math.sin(a) * half, x + Math.cos(b) * half, z + Math.sin(b) * half);
      }
    }
  }

  /**
   * Adds the triangles of a surface. `accepts` picks among them by their three vertices, for
   * geometry that also holds other things than paving.
   */
  addGeometry(geometry: THREE.BufferGeometry, matrix: THREE.Matrix4, accepts?: (corners: THREE.Vector3[], vertex: number) => boolean): void {
    const position = geometry.getAttribute('position');
    const index = geometry.getIndex();
    const corners = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
    const count = (index ?? position).count;
    for (let i = 0; i < count; i += 3) {
      corners.forEach((corner, k) => corner.fromBufferAttribute(position, index ? index.getX(i + k) : i + k).applyMatrix4(matrix));
      if (accepts && !accepts(corners, index ? index.getX(i) : i)) continue;
      const [a, b, c] = corners;
      this.addTriangle(a.x, a.z, b.x, b.z, c.x, c.z);
    }
  }

  /** Adds every mesh below `root` that was marked with `markPaved`. */
  addMarked(root: THREE.Object3D): void {
    root.updateMatrixWorld(true);
    root.traverse((object) => {
      if (object.userData.paved) this.addGeometry((object as THREE.Mesh).geometry, object.matrixWorld);
    });
  }

  private fillRow(row: number, from: number, to: number, paved: boolean): void {
    const start = row * this.columns;
    const first = Math.max(0, Math.ceil((from - this.area.minX - SEAM) / CELL - 0.5));
    const last = Math.min(this.columns - 1, Math.floor((to - this.area.minX + SEAM) / CELL - 0.5));
    for (let at = start + first; at <= start + last; at++) {
      if (paved) this.bits[at >> 3] |= 1 << (at & 7);
      else this.bits[at >> 3] &= ~(1 << (at & 7));
    }
  }
}

/** Marks a mesh that lies on the ground as paving, see `PavedGround.addMarked`. */
export function markPaved<T extends THREE.Object3D>(mesh: T): T {
  mesh.userData.paved = true;
  return mesh;
}
