import * as THREE from 'three';
import { MOVE_STEP, Sight } from './Sight';
import { KitPart, PartKind } from './townAssets';
import { TownMaterials } from './townMaterials';

/** Side of the squares that are looked at as a whole before their single copies are. */
const SQUARE = 40;
/** Half a square's diagonal, and a little for slopes. */
const SQUARE_REACH = SQUARE * 0.71 + 2;

export interface PartRule {
  /** Metres at which a part disappears, or changes to its next simpler version. */
  range: number;
  /** Simpler models that take over beyond `range`, nearest first. The last one stays up to the draw distance. */
  simpler?: Array<{ part: string; range: number }>;
  /** Up to how many metres the part casts a shadow, and which solid part with fewer faces does it instead. */
  shadow?: { range: number; part?: string };
  /** Buildings: shadows fall on them with soft edges, like on the streets. */
  large?: boolean;
  /** Windows and doors: nobody sees them from behind, through the wall. */
  front?: boolean;
  /**
   * Trees and shrubs. Their light and shade is painted on, so they take no shadows, and the nearest
   * are drawn first, because looking up a leaf picture costs more than sorting a few copies.
   */
  crown?: boolean;
}

export interface PartCopies {
  matrices: Float32Array;
  /** Red, green and blue per copy. */
  tints: Uint8Array;
}

interface Square {
  x: number;
  y: number;
  z: number;
  /** Metres from the camera to its middle, and from there to the edge of the view. */
  distance: number;
  outsideView: number;
}

/** All copies of one part, sorted by square. */
interface Placed extends PartCopies {
  runs: Array<{ square: Square; start: number; end: number }>;
  /** Middle and radius of the ball around each copy. */
  balls: Float32Array;
  largest: number;
}

/** One model of a part, for the copies between two distances: either for the picture or for the shadow map. */
interface Batch {
  meshes: THREE.InstancedMesh[];
  placed: Placed;
  from: number;
  to: number;
  casts: boolean;
  front: boolean;
  nearestFirst: boolean;
  /** Numbers of the copies in the instance buffers. */
  shown: Uint32Array;
  count: number;
}

/**
 * Draws many thousand copies of a few dozen parts. Each part has one instanced mesh per kind of
 * material, refilled with the copies that are near and in view, so the number of draw calls
 * depends on how many different parts a town uses and not on its size. Shadows have meshes of their
 * own, because other copies matter to them: those whose shadow falls into the view.
 */
export class PartField {
  public readonly group = new THREE.Group();
  private readonly squares = new Map<string, Square>();
  private readonly batches: Batch[] = [];
  private lastDrawDistance = 0;

  constructor(private readonly materials: TownMaterials) {
    this.group.name = 'parts';
  }

  add(name: string, kit: Map<string, KitPart>, copies: PartCopies, rule: PartRule): void {
    const model = (part: string): KitPart => {
      const found = kit.get(part);
      if (!found) throw new Error(`The town kit has no part "${part}"`);
      return found;
    };
    const placed = this.place(copies, model(name));
    let from = 0;
    for (const level of [{ part: name, range: rule.range }, ...(rule.simpler ?? [])]) {
      this.batches.push(this.createBatch(level.part, model(level.part), placed, from, level.range, rule, false));
      from = level.range;
    }
    if (!rule.shadow) return;
    const { solid, cutout } = model(name);
    const shape: KitPart = rule.shadow.part ? { solid: model(rule.shadow.part).solid } : { solid, cutout };
    this.batches.push(this.createBatch(`${name}:shadow`, shape, placed, 0, rule.shadow.range, rule, true));
  }

  private place({ matrices, tints }: PartCopies, part: KitPart): Placed {
    const members = new Map<string, number[]>();
    const count = matrices.length / 16;
    for (let i = 0; i < count; i++) {
      const key = `${Math.floor(matrices[i * 16 + 12] / SQUARE)}_${Math.floor(matrices[i * 16 + 14] / SQUARE)}`;
      const list = members.get(key);
      if (list) list.push(i);
      else members.set(key, [i]);
    }
    const placed: Placed = {
      matrices: new Float32Array(matrices.length),
      tints: new Uint8Array(tints.length),
      runs: [],
      balls: new Float32Array(count * 4),
      largest: 0,
    };
    const bounds = new THREE.Box3();
    for (const geometry of Object.values(part)) bounds.union(new THREE.Box3().setFromBufferAttribute(geometry.getAttribute('position') as THREE.BufferAttribute));
    const around = bounds.getBoundingSphere(new THREE.Sphere());
    const ball = new THREE.Sphere();
    const matrix = new THREE.Matrix4();
    let next = 0;
    for (const [key, list] of members) {
      placed.runs.push({ square: this.square(key, matrices[list[0] * 16 + 13]), start: next, end: next + list.length });
      for (const i of list) {
        placed.matrices.set(matrices.subarray(i * 16, i * 16 + 16), next * 16);
        placed.tints.set(tints.subarray(i * 3, i * 3 + 3), next * 3);
        ball.copy(around).applyMatrix4(matrix.fromArray(matrices, i * 16));
        ball.center.toArray(placed.balls, next * 4);
        placed.balls[next * 4 + 3] = ball.radius;
        placed.largest = Math.max(placed.largest, ball.radius);
        next++;
      }
    }
    return placed;
  }

  private square(key: string, y: number): Square {
    let square = this.squares.get(key);
    if (!square) {
      const [ix, iz] = key.split('_').map(Number);
      square = { x: (ix + 0.5) * SQUARE, y, z: (iz + 0.5) * SQUARE, distance: 0, outsideView: 0 };
      this.squares.set(key, square);
    }
    return square;
  }

  private createBatch(name: string, part: KitPart, placed: Placed, from: number, to: number, rule: PartRule, casts: boolean): Batch {
    const count = placed.balls.length / 4;
    const { front = false, crown = false } = rule;
    const batch: Batch = { meshes: [], placed, from, to, casts, front, nearestFirst: crown && !casts, shown: new Uint32Array(count), count: 0 };
    // All kinds of one part stand in the same places, so they share their instance buffers.
    const matrix = new THREE.InstancedBufferAttribute(new Float32Array(count * 16), 16);
    const tint = new THREE.InstancedBufferAttribute(new Uint8Array(count * 4), 4, true);
    matrix.setUsage(THREE.DynamicDrawUsage);
    tint.setUsage(THREE.DynamicDrawUsage);
    const { solid, part: small, cutout, sign, cutoutDepth, crown: leafy } = this.materials;
    const materials: Record<PartKind, THREE.Material> = { solid: rule.large ? solid : small, cutout, sign, ...(crown && leafy) };
    for (const kind of Object.keys(part) as PartKind[]) {
      if (!part[kind]) continue;
      const mesh = new THREE.InstancedMesh(part[kind], materials[kind], 0);
      mesh.instanceMatrix = matrix;
      mesh.instanceColor = tint;
      mesh.name = name;
      mesh.count = 0;
      mesh.visible = false;
      mesh.frustumCulled = false;
      mesh.castShadow = casts;
      mesh.receiveShadow = !casts;
      if (casts) {
        // Has no copies except while the shadow map is drawn, so the picture never shows it.
        mesh.onBeforeShadow = () => {
          mesh.count = batch.count;
        };
        mesh.onAfterShadow = () => {
          mesh.count = 0;
        };
        if (kind === 'cutout') mesh.customDepthMaterial = cutoutDepth;
      }
      batch.meshes.push(mesh);
      this.group.add(mesh);
    }
    return batch;
  }

  /** Gathers the copies again. Only needed when `sight` has changed or the draw distance is another one. */
  update(sight: Sight, sightChanged: boolean, drawDistance: number): void {
    if (!sightChanged && drawDistance === this.lastDrawDistance) return;
    this.lastDrawDistance = drawDistance;
    for (const square of this.squares.values()) {
      square.distance = Math.hypot(square.x - sight.eye.x, square.z - sight.eye.z);
      square.outsideView = sight.outsideView(square.x, square.y, square.z);
    }
    for (const batch of this.batches) if (this.gather(batch, sight, drawDistance)) this.refill(batch);
  }

  /** Lists the copies to draw. Returns whether they are others than before. */
  private gather(batch: Batch, sight: Sight, drawDistance: number): boolean {
    const { casts, front, shown } = batch;
    const { balls, matrices, largest } = batch.placed;
    const runs = casts && !sight.shadows ? [] : batch.placed.runs;
    // Ranges are chosen for the medium preset; the others see proportionally less or more.
    const scale = drawDistance / 620;
    const from = batch.from * scale;
    const to = Math.min(batch.to * scale, drawDistance + largest);
    const reach = SQUARE_REACH + largest * (casts ? 1 + 2 * sight.shadowLength : 1);
    if (batch.nearestFirst) runs.sort((a, b) => a.square.distance - b.square.distance);
    let count = 0;
    let same = true;
    for (const { square, start, end } of runs) {
      if (square.outsideView > reach || square.distance - SQUARE_REACH > to || square.distance + SQUARE_REACH < from) continue;
      for (let i = start; i < end; i++) {
        const x = balls[i * 4];
        const y = balls[i * 4 + 1];
        const z = balls[i * 4 + 2];
        const radius = balls[i * 4 + 3];
        const dx = sight.eye.x - x;
        const dz = sight.eye.z - z;
        const distance = Math.hypot(dx, dz);
        if (distance < from || distance >= to) continue;
        if (front && dx * matrices[i * 16 + 8] + dz * matrices[i * 16 + 10] < -MOVE_STEP) continue;
        if (casts ? !sight.castsIntoView(x, y, z, radius) : sight.outsideView(x, y, z) > radius) continue;
        if (shown[count] !== i) {
          shown[count] = i;
          same = false;
        }
        count++;
      }
    }
    if (same && count === batch.count) return false;
    batch.count = count;
    return true;
  }

  private refill({ meshes, placed, casts, shown, count }: Batch): void {
    const matrix = meshes[0].instanceMatrix;
    const tint = meshes[0].instanceColor!;
    for (let n = 0; n < count; n++) {
      const i = shown[n];
      for (let k = 0; k < 16; k++) matrix.array[n * 16 + k] = placed.matrices[i * 16 + k];
      for (let k = 0; k < 3; k++) tint.array[n * 4 + k] = placed.tints[i * 3 + k];
    }
    if (count > 0) {
      matrix.clearUpdateRanges();
      matrix.addUpdateRange(0, count * 16);
      matrix.needsUpdate = true;
      tint.clearUpdateRanges();
      tint.addUpdateRange(0, count * 4);
      tint.needsUpdate = !casts;
    }
    for (const mesh of meshes) {
      mesh.count = casts ? 0 : count;
      mesh.visible = count > 0;
    }
  }

  /** Copies and triangles drawn in the last frame, for the benchmark scripts. */
  stats(): { copies: number; triangles: number } {
    let copies = 0;
    let triangles = 0;
    for (const { meshes } of this.batches) {
      copies += meshes[0].count;
      for (const mesh of meshes) triangles += (mesh.geometry.index!.count / 3) * mesh.count;
    }
    return { copies, triangles };
  }
}
