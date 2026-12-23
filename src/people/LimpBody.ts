import * as THREE from 'three';
import { ROAD_SURFACE_LIFT } from '../vehicle/VehicleModels';
import type { Rig } from './PeopleModels';
import { Figure, PARTS, PART_NUMBERS, bonesFrom } from './Ragdoll';

const COUNT = PARTS.length;

const turns = Array.from({ length: COUNT }, () => new THREE.Quaternion());
const shifts = Array.from({ length: COUNT }, () => new THREE.Vector3());
const turn = new THREE.Quaternion();
const ankle = new THREE.Quaternion();
const shift = new THREE.Vector3();
const point = new THREE.Vector3();

/** What is not drawn because something came off: the bones that go, and the joint they went from. */
interface Cut {
  bones: ReadonlySet<number>;
  /** The part that stays and the place on it, at rest, that closes the wound. */
  part: number;
  at: THREE.Vector3;
}

/**
 * Where every part of a limp body is, now and one step before, and how that moves its bones. The physics
 * may have let go of it already: a body that lies still costs nothing.
 */
export class LimpBody {
  /** Bones are counted from here. */
  readonly root = new THREE.Vector3();
  /** Place and turn of every part, as Ragdoll.read gives them. */
  readonly now: Float32Array;
  private readonly before: Float32Array;
  private readonly drawn = new Float32Array(COUNT * PART_NUMBERS);
  private readonly cuts: Cut[] = [];
  /** Parts that do not hang on their parent any more. */
  private readonly loose: Set<number>;
  /** Limbs that came off. They go by the numbers of this body and are drawn as bodies of their own. */
  private readonly pieces: LimpBody[] = [];
  /** How loose the ankles are, from 0 to 1. */
  private ankles = 0;
  private changed = true;

  constructor(
    readonly figure: Figure,
    readonly scale: number,
    /** The part that `root` follows. */
    private readonly middle = 0,
    whole?: LimpBody
  ) {
    this.now = whole?.now ?? new Float32Array(COUNT * PART_NUMBERS);
    this.before = whole?.before ?? new Float32Array(COUNT * PART_NUMBERS);
    this.loose = whole?.loose ?? new Set();
  }

  /** Call with the pose in `now` before the next step changes it. */
  keep(): void {
    this.before.set(this.now);
    this.changed = true;
    for (const piece of this.pieces) piece.changed = true;
  }

  /** Lets the feet hang down. The ankles are no joints of the physics, so it has to be told as well. */
  loosenAnkles(ankles: number): void {
    for (const body of [this, ...this.pieces]) body.ankles = ankles;
  }

  /** Call when the pose has jumped or will not change any more, so that nothing is blended in. */
  settle(): void {
    this.keep();
    for (const body of [this, ...this.pieces]) body.root.fromArray(this.now, body.middle * PART_NUMBERS);
  }

  /** Takes a lower arm or leg off at its joint, and returns it. */
  split(part: number, rig: Rig): LimpBody {
    const { parent } = this.figure.parts[part];
    this.loose.add(part);
    const gone = bonesFrom(this.figure, rig, part);
    this.cuts.push({ bones: gone, part: parent, at: this.stumpOf(parent, part) });
    const piece = new LimpBody(this.figure, this.scale, part, this);
    piece.ankles = this.ankles;
    const rest = new Set(rig.names.keys());
    for (const bone of gone) rest.delete(bone);
    piece.cuts.push({ bones: rest, part, at: this.stumpOf(part, part) });
    this.pieces.push(piece);
    this.settle();
    return piece;
  }

  /** Where the skin of `part` closes at the joint of `torn`: a little inside, or the end would be pointed. */
  private stumpOf(part: number, torn: number): THREE.Vector3 {
    const { from, to } = this.figure.parts[part].core;
    return new THREE.Vector3().addVectors(from, to).divideScalar(2).lerp(this.figure.parts[torn].pivot, 0.4);
  }

  placeOf(part: number, out: THREE.Vector3): THREE.Vector3 {
    return out.fromArray(this.now, part * PART_NUMBERS);
  }

  /** A point on the skin at rest, where it is in the world now. */
  toWorld(part: number, at: THREE.Vector3, out: THREE.Vector3): THREE.Vector3 {
    const { pivot, neutral } = this.figure.parts[part];
    const o = part * PART_NUMBERS;
    return out
      .copy(at)
      .sub(pivot)
      .multiplyScalar(this.scale)
      .applyQuaternion(neutral)
      .applyQuaternion(turn.fromArray(this.now, o + 3))
      .add(point.fromArray(this.now, o));
  }

  /** The place on the skin at rest that is now at a point in the world. */
  toRest(part: number, at: THREE.Vector3, out: THREE.Vector3): THREE.Vector3 {
    const { pivot, neutral } = this.figure.parts[part];
    const o = part * PART_NUMBERS;
    return out
      .copy(at)
      .sub(point.fromArray(this.now, o))
      .applyQuaternion(turn.fromArray(this.now, o + 3).invert())
      .applyQuaternion(turn.copy(neutral).invert())
      .divideScalar(this.scale)
      .add(pivot);
  }

  /** Works out the pose `alpha` of the way through the last step. False if it is drawn already. */
  pose(alpha: number): boolean {
    if (!this.changed) return false;
    const { before, now, drawn } = this;
    let still = true;
    for (let o = 0; o < drawn.length; o += PART_NUMBERS) {
      for (let k = 0; k < 3; k++) {
        if (before[o + k] !== now[o + k]) still = false;
        drawn[o + k] = before[o + k] + (now[o + k] - before[o + k]) * alpha;
      }
      let dot = 0;
      for (let k = 3; k < 7; k++) dot += before[o + k] * now[o + k];
      const sign = dot < 0 ? -1 : 1;
      for (let k = 3; k < 7; k++) {
        drawn[o + k] = before[o + k] + (now[o + k] * sign - before[o + k]) * alpha;
      }
      // Roads are drawn a little above the physics ground, and so is the taxi
      drawn[o + 1] += ROAD_SURFACE_LIFT;
    }
    this.root.fromArray(drawn, this.middle * PART_NUMBERS);
    // Once the last two steps are the same, this picture stays true until something moves it again
    this.changed = !still;
    return true;
  }

  /** Writes the way from the skin at rest to every bone, as the crowd's shader wants it. */
  writeBones(rig: Rig, out: Float32Array, at: number): void {
    const { figure, scale, drawn, root } = this;
    figure.parts.forEach((part, i) => {
      const o = i * PART_NUMBERS;
      turns[i].fromArray(drawn, o + 3).normalize().multiply(part.neutral);
      // A hard blow pulls the joints apart for a moment. Skin would stretch, so parts are drawn where
      // they hang on their parent, which comes earlier in the list
      if (part.parent < 0 || this.loose.has(i)) shifts[i].fromArray(drawn, o).sub(root).divideScalar(scale);
      else shifts[i].copy(part.pivot).applyQuaternion(turns[part.parent]).add(shifts[part.parent]);
      shifts[i].sub(point.copy(part.pivot).applyQuaternion(turns[i]));
    });
    for (let i = 0; i < rig.names.length; i++) {
      const { part, other, bend, about } = figure.followers[i];
      let size = 1;
      turn.copy(turns[part]);
      shift.copy(shifts[part]);
      if (other !== part || bend) {
        // Keep the joint where it is and turn the bone about it
        shift.add(point.copy(about).applyQuaternion(turn));
        if (bend) turn.multiply(ankle.identity().slerp(bend, this.ankles));
        else turn.slerp(turns[other], 0.5);
        shift.sub(point.copy(about).applyQuaternion(turn));
      }
      for (const cut of this.cuts) {
        if (!cut.bones.has(i)) continue;
        // Everything that is gone shrinks into the joint, which closes the skin over it
        size = 1e-3;
        shift.copy(cut.at).applyQuaternion(turns[cut.part]).add(shifts[cut.part]);
      }
      const { x, y, z, w } = turn;
      const o = at + i * 12;
      out[o] = (1 - 2 * (y * y + z * z)) * size;
      out[o + 1] = 2 * (x * y - w * z) * size;
      out[o + 2] = 2 * (x * z + w * y) * size;
      out[o + 3] = shift.x;
      out[o + 4] = 2 * (x * y + w * z) * size;
      out[o + 5] = (1 - 2 * (x * x + z * z)) * size;
      out[o + 6] = 2 * (y * z - w * x) * size;
      out[o + 7] = shift.y;
      out[o + 8] = 2 * (x * z - w * y) * size;
      out[o + 9] = 2 * (y * z + w * x) * size;
      out[o + 10] = (1 - 2 * (x * x + y * y)) * size;
      out[o + 11] = shift.z;
    }
  }
}
