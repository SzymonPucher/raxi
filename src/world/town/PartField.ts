import * as THREE from 'three';
import { KitPart, PartKind } from './townAssets';
import { TownMaterials } from './townMaterials';

/** Side of the squares in which copies are switched on and off together. */
const SQUARE = 40;
/** Half a square's diagonal plus the reach of a large tree or a fence panel. */
const SQUARE_REACH = SQUARE * 0.71 + 8;
/** The copies in view are gathered again after the camera moved or turned by this much. */
const MOVE_STEP = 6;
const TURN_STEP = Math.cos(THREE.MathUtils.degToRad(4));
/** The view is widened by this much, so that turning by one step shows no gap. */
const VIEW_MARGIN = 1.14;

export interface PartRule {
  /** Metres at which a part disappears, or changes to its next simpler version. */
  range: number;
  /** Simpler models that take over beyond `range`, nearest first. The last one stays up to the draw distance. */
  simpler?: Array<{ part: string; range: number }>;
  castShadow?: boolean;
  /** Solid part with fewer faces that casts the shadow instead. */
  shadowPart?: string;
  /** Buildings: always drawn up to the draw distance, even when their centre is out of view. */
  large?: boolean;
}

export interface PartCopies {
  matrices: Float32Array;
  /** Red, green and blue per copy. */
  tints: Uint8Array;
}

interface Square {
  x: number;
  z: number;
  distance: number;
  inView: boolean;
  castsIntoView: boolean;
}

interface Batch {
  meshes: THREE.InstancedMesh[];
  copies: PartCopies;
  /** Runs of copies that share a square. */
  runs: Array<{ square: Square; start: number; count: number }>;
  from: number;
  to: number;
  rule: PartRule;
  shown: number[];
  /** How many of the shown copies can cast a shadow into the view; they come first. */
  casters: number;
}

export interface FieldView {
  camera: THREE.Camera;
  drawDistance: number;
  /** Things this close to the sun's focus cast shadows even from outside the view. */
  shadowRange: number;
  focusX: number;
  focusZ: number;
}

/**
 * Draws many thousand copies of a few dozen parts. Each part has one instanced mesh per kind of
 * material, refilled with the copies that are near and in view, so the number of draw calls
 * depends on how many different parts a town uses and not on its size.
 */
export class PartField {
  public readonly group = new THREE.Group();
  private readonly squares = new Map<string, Square>();
  private readonly batches: Batch[] = [];
  private readonly lastPosition = new THREE.Vector3(Infinity, 0, 0);
  private readonly lastDirection = new THREE.Vector3();
  private lastSettings = '';
  private readonly frustum = new THREE.Frustum();
  private readonly matrix = new THREE.Matrix4();
  private readonly direction = new THREE.Vector3();
  private readonly sphere = new THREE.Sphere();

  constructor(private readonly materials: TownMaterials) {
    this.group.name = 'parts';
  }

  add(name: string, kit: Map<string, KitPart>, copies: PartCopies, rule: PartRule): void {
    const { sorted, runs } = this.sortIntoSquares(copies);
    let from = 0;
    for (const level of [{ part: name, range: rule.range }, ...(rule.simpler ?? [])]) {
      const part = kit.get(level.part);
      if (!part) throw new Error(`The town kit has no part "${level.part}"`);
      const castShadow = rule.castShadow && from === 0;
      const shadow = castShadow && rule.shadowPart ? kit.get(rule.shadowPart)?.solid : undefined;
      this.batches.push(this.createBatch(level.part, part, sorted, runs, from, level.range, { ...rule, castShadow }, shadow));
      from = level.range;
    }
  }

  private sortIntoSquares({ matrices, tints }: PartCopies): { sorted: PartCopies; runs: Batch['runs'] } {
    const members = new Map<string, number[]>();
    const count = matrices.length / 16;
    for (let i = 0; i < count; i++) {
      const key = `${Math.floor(matrices[i * 16 + 12] / SQUARE)}_${Math.floor(matrices[i * 16 + 14] / SQUARE)}`;
      const list = members.get(key);
      if (list) list.push(i);
      else members.set(key, [i]);
    }
    const sorted: PartCopies = { matrices: new Float32Array(matrices.length), tints: new Uint8Array(tints.length) };
    const runs: Batch['runs'] = [];
    let next = 0;
    for (const [key, list] of members) {
      runs.push({ square: this.square(key), start: next, count: list.length });
      for (const i of list) {
        sorted.matrices.set(matrices.subarray(i * 16, i * 16 + 16), next * 16);
        sorted.tints.set(tints.subarray(i * 3, i * 3 + 3), next * 3);
        next++;
      }
    }
    return { sorted, runs };
  }

  private square(key: string): Square {
    let square = this.squares.get(key);
    if (!square) {
      const [ix, iz] = key.split('_').map(Number);
      square = { x: (ix + 0.5) * SQUARE, z: (iz + 0.5) * SQUARE, distance: 0, inView: false, castsIntoView: false };
      this.squares.set(key, square);
    }
    return square;
  }

  private createBatch(name: string, part: KitPart, copies: PartCopies, runs: Batch['runs'], from: number, to: number, rule: PartRule, shadow?: THREE.BufferGeometry): Batch {
    const count = copies.matrices.length / 16;
    const meshes: THREE.InstancedMesh[] = [];
    const batch: Batch = { meshes, copies, runs, from, to, rule, shown: [], casters: 0 };
    // All kinds of one part stand in the same places, so they share their instance buffers.
    let matrix: THREE.InstancedBufferAttribute | undefined;
    let tint: THREE.InstancedBufferAttribute | undefined;
    const { cutout, sign, shadowOnly } = this.materials;
    const solid = rule.large ? this.materials.solid : this.materials.part;
    const drawn = (Object.keys(part) as PartKind[]).map((kind) => ({ kind, geometry: part[kind], material: { solid, cutout, sign }[kind] }));
    for (const { kind, geometry, material } of shadow ? [...drawn, { kind: 'shadow', geometry: shadow, material: shadowOnly }] : drawn) {
      const mesh = new THREE.InstancedMesh(geometry, material, 0);
      if (!matrix || !tint) {
        matrix = new THREE.InstancedBufferAttribute(new Float32Array(count * 16), 16);
        tint = new THREE.InstancedBufferAttribute(new Uint8Array(count * 4), 4, true);
        matrix.setUsage(THREE.DynamicDrawUsage);
        tint.setUsage(THREE.DynamicDrawUsage);
      }
      mesh.instanceMatrix = matrix;
      mesh.instanceColor = tint;
      mesh.name = name;
      mesh.count = 0;
      mesh.visible = false;
      mesh.frustumCulled = false;
      mesh.castShadow = rule.castShadow === true && kind !== 'sign' && (kind === 'shadow') === (shadow !== undefined);
      mesh.receiveShadow = kind !== 'shadow';
      if (kind === 'cutout') mesh.customDepthMaterial = this.materials.cutoutDepth;
      if (mesh.castShadow) {
        // The copies near the sun's focus come first, and only those go into the shadow map.
        let all = 0;
        mesh.onBeforeShadow = () => {
          all = mesh.count;
          mesh.count = batch.casters;
        };
        mesh.onAfterShadow = () => {
          mesh.count = all;
        };
      }
      meshes.push(mesh);
      this.group.add(mesh);
    }
    return batch;
  }

  update(view: FieldView): void {
    const { camera } = view;
    camera.updateMatrixWorld();
    camera.getWorldDirection(this.direction);
    const settings = `${view.drawDistance}/${view.shadowRange}`;
    const position = this.sphere.center.setFromMatrixPosition(camera.matrixWorld);
    if (
      settings === this.lastSettings &&
      position.distanceTo(this.lastPosition) < MOVE_STEP &&
      this.direction.dot(this.lastDirection) > TURN_STEP
    ) {
      return;
    }
    this.lastSettings = settings;
    this.lastPosition.copy(position);
    this.lastDirection.copy(this.direction);
    this.lookAtSquares(view);
    for (const batch of this.batches) this.refill(batch, view.drawDistance);
  }

  private lookAtSquares({ camera, shadowRange, focusX, focusZ }: FieldView): void {
    this.matrix.copy(camera.projectionMatrix);
    this.matrix.elements[0] /= VIEW_MARGIN;
    this.matrix.elements[5] /= VIEW_MARGIN;
    this.matrix.multiply(camera.matrixWorldInverse);
    this.frustum.setFromProjectionMatrix(this.matrix);
    const { x, y, z } = this.lastPosition;
    for (const square of this.squares.values()) {
      square.distance = Math.max(0, Math.hypot(square.x - x, square.z - z) - SQUARE / 2);
      this.sphere.center.set(square.x, Math.min(y, 6), square.z);
      this.sphere.radius = SQUARE_REACH + MOVE_STEP;
      square.inView = this.frustum.intersectsSphere(this.sphere);
      square.castsIntoView = Math.hypot(square.x - focusX, square.z - focusZ) < shadowRange + SQUARE_REACH;
    }
  }

  private refill(batch: Batch, drawDistance: number): void {
    const { rule, runs, copies, meshes } = batch;
    // Ranges are chosen for the medium preset; the others see proportionally less or more.
    const scale = drawDistance / 620;
    const from = batch.from * scale;
    const to = rule.large ? drawDistance + 120 : Math.min(batch.to * scale, drawDistance);
    const casting: number[] = [];
    const others: number[] = [];
    let casters = 0;
    for (let i = 0; i < runs.length; i++) {
      const { square, count } = runs[i];
      if (square.distance < from || square.distance >= to) continue;
      if (rule.castShadow && square.castsIntoView) {
        casting.push(i);
        casters += count;
      } else if (rule.large || square.inView) others.push(i);
    }
    const shown = [...casting, ...others];
    batch.casters = casters;
    if (shown.length === batch.shown.length && shown.every((run, i) => run === batch.shown[i])) return;
    batch.shown = shown;

    const matrix = meshes[0].instanceMatrix;
    const tint = meshes[0].instanceColor!;
    let count = 0;
    for (const i of shown) {
      const run = runs[i];
      (matrix.array as Float32Array).set(copies.matrices.subarray(run.start * 16, (run.start + run.count) * 16), count * 16);
      for (let k = 0; k < run.count; k++) {
        for (let c = 0; c < 3; c++) tint.array[(count + k) * 4 + c] = copies.tints[(run.start + k) * 3 + c];
      }
      count += run.count;
    }
    if (count > 0) {
      matrix.clearUpdateRanges();
      matrix.addUpdateRange(0, count * 16);
      matrix.needsUpdate = true;
      tint.clearUpdateRanges();
      tint.addUpdateRange(0, count * 4);
      tint.needsUpdate = true;
    }
    for (const mesh of meshes) {
      mesh.count = count;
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
