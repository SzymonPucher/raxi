import * as THREE from 'three';
import { CG, makeCollisionGroups } from '../physics/collisionGroups';
import { PhysicsWorld, RAPIER } from '../physics/PhysicsWorld';
import { PersonModel, Rig } from './PeopleModels';

/**
 * A body that has gone limp: eleven rigid parts on joints that bend as far as those of a person, moved
 * by the physics. Everything here is worked out from the Blender skeleton and the girth of the model, so
 * a new person needs nothing extra.
 *
 * "At rest" is the pose the models were made in: upright, facing +Z, the left side towards +X.
 */
export const PARTS = [
  'pelvis',
  'chest',
  'head',
  'upperArmL',
  'foreArmL',
  'upperArmR',
  'foreArmR',
  'thighL',
  'shinL',
  'thighR',
  'shinR',
] as const;
export type PartName = (typeof PARTS)[number];

/** Flesh is about as heavy as water; clothes and lungs make it a little lighter. */
const DENSITY = 950;
const FRICTION = 0.6;
/** Solver rounds on top of the usual four, so that the joints hold in a hard hit. */
const EXTRA_ITERATIONS = 6;
/** Contacts are looked for this far ahead, or the bonnet would pass through a leg between two steps. */
const LOOK_AHEAD = 0.9;
/** Feet hang down by this angle once the ankles are loose, which takes this many seconds. */
const ANKLE = THREE.MathUtils.degToRad(38);
const ANKLE_SECONDS = 0.7;
/** Tendons slow every joint down by this share per second, so that limbs do not flail. */
const STIFFNESS = 9;
/** Pull of the muscles, in 1/s². Whoever is hit tenses up, and goes limp within about a second. */
const TENSE = 90;
const LIMP = 3;
const TENSE_SECONDS = 1;
/**
 * Once a body has nearly come to rest, arms and legs slide away from under it. With friction it could
 * stay propped up on them, which someone without any strength never does. In m/s: slower than the
 * first they begin to slide, and faster than the second they hold again.
 */
const SLUMPS_BELOW = 1.5;
const HOLDS_ABOVE = 4;
const SLUMP_FRICTION = 0.03;
const PROPS: ReadonlySet<PartName> = new Set(['foreArmL', 'foreArmR', 'thighL', 'shinL', 'thighR', 'shinR']);
/** Limbs do not whirl faster than this, in rad/s. */
const MAX_SPIN = 60;

const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);

interface Shape {
  /** Middle, at rest. */
  center: THREE.Vector3;
  turn: THREE.Quaternion;
  /** Half the size of a box inside its rounding, or null for a capsule along Y. */
  box: THREE.Vector3 | null;
  halfLength: number;
  radius: number;
  /** A foot turns about this point while the ankle gets loose; it is described the way it hangs then. */
  ankle?: THREE.Vector3;
}

interface Joint {
  /** Axis of the first limit, in the parent at rest: the axis of a hinge, or which way an arm points. */
  axis: THREE.Vector3;
  /** How far it turns either way from the middle: about the axis, and about two axes across it. */
  reach: [number] | [number, number, number];
  /** Where the muscles pull it, as a turn from rest: arms in, hips and knees a little bent. */
  ease: THREE.Quaternion;
}

interface Part {
  bone: number;
  parent: number;
  /** Where it hangs on its parent, at rest. */
  pivot: THREE.Vector3;
  /** Turn from rest to the middle of what the joints up to here allow. All bodies are straight there. */
  neutral: THREE.Quaternion;
  shapes: Shape[];
  /** The bones inside, more or less: a line at rest, and how thick the part is around it. */
  core: { from: THREE.Vector3; to: THREE.Vector3; radius: number };
  joint: Joint | null;
}

/** How to draw a bone: it goes along with a part, or half with each of two. */
interface Follower {
  part: number;
  other: number;
  /** A turn of its own about a point, for relaxed ankles. */
  bend: THREE.Quaternion | null;
  about: THREE.Vector3;
}

/** The parts of one model, before anyone wears it. */
export interface Figure {
  parts: Part[];
  followers: Follower[];
}

const figures = new WeakMap<PersonModel, Figure>();

export function figureOf(model: PersonModel): Figure {
  let figure = figures.get(model);
  if (!figure) figures.set(model, (figure = buildFigure(model)));
  return figure;
}

/** The bones of a part and of everything that hangs on it. */
export function bonesFrom(figure: Figure, rig: Rig, part: number): Set<number> {
  const bones = new Set([figure.parts[part].bone]);
  // Parents come first
  rig.parents.forEach((parent, i) => {
    if (bones.has(parent)) bones.add(i);
  });
  return bones;
}

/** Where a bone starts at rest. */
function restPlace(rig: Rig, bone: number): THREE.Vector3 {
  const turn = new THREE.Quaternion().fromArray(rig.unbindTurns, bone * 4).invert();
  return new THREE.Vector3().fromArray(rig.unbindShifts, bone * 3).applyQuaternion(turn).negate();
}

/** The skin that moves mainly with one of these bones, at rest. */
function skinOf(model: PersonModel, bones: number[]): THREE.Vector3[] {
  const { position, bone, boneWeight } = model.near.attributes;
  const out: THREE.Vector3[] = [];
  for (let i = 0; i < position.count; i++) {
    let main = 0;
    for (let k = 1; k < 4; k++) {
      if (boneWeight.getComponent(i, k) > boneWeight.getComponent(i, main)) main = k;
    }
    if (bones.includes(bone.getComponent(i, main))) {
      out.push(new THREE.Vector3().fromBufferAttribute(position, i));
    }
  }
  return out;
}

function percentile(values: number[], share: number): number {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.min(sorted.length - 1, Math.floor(share * sorted.length))];
}

const { clamp, degToRad } = THREE.MathUtils;

function buildFigure(model: PersonModel): Figure {
  const { rig } = model;
  const bone = (name: string): number => {
    const i = rig.names.indexOf(name);
    if (i < 0) throw new Error(`The skeleton has no "${name}"`);
    return i;
  };
  const place = (name: string) => restPlace(rig, bone(name));
  const size = place('head').y / 1.562;

  /** A capsule from one point to another, as thick as the skin around it within limits. */
  const limb = (bones: string[], from: THREE.Vector3, to: THREE.Vector3, thin: number, thick: number): Shape => {
    const along = to.clone().sub(from);
    const length = along.length();
    along.divideScalar(length);
    const around = skinOf(model, bones.map(bone)).map((p) => {
      const t = clamp(p.clone().sub(from).dot(along), 0, length);
      return p.distanceTo(from.clone().addScaledVector(along, t));
    });
    const radius = clamp(percentile(around, 0.65), thin, thick) * size;
    return {
      center: from.clone().add(to).multiplyScalar(0.5),
      turn: new THREE.Quaternion().setFromUnitVectors(Y, along),
      box: null,
      halfLength: Math.max(0.005, length / 2 - radius * 0.6),
      radius,
    };
  };

  /** A rounded box round the trunk between two heights. Bags on the back or the hip do not count. */
  const trunk = (bones: string[], low: number, high: number): Shape => {
    const skin = skinOf(model, bones.map(bone)).filter((p) => p.y > low && p.y < high);
    const xs = skin.map((p) => Math.abs(p.x));
    const zs = skin.map((p) => p.z);
    const halfX = clamp(percentile(xs, 0.8), 0.13 * size, 0.2 * size);
    const back = clamp(percentile(zs, 0.08), -0.14 * size, -0.08 * size);
    const front = clamp(percentile(zs, 0.92), 0.09 * size, 0.26 * size);
    const radius = 0.07 * size;
    return {
      center: new THREE.Vector3(0, (low + high) / 2, (back + front) / 2),
      turn: new THREE.Quaternion(),
      box: new THREE.Vector3(halfX - radius, (high - low) / 2 - radius, (front - back) / 2 - radius),
      halfLength: 0,
      radius,
    };
  };

  const waist = place('spine').lerp(place('chest'), 0.3);
  const neck = place('neck');
  const top = place('head').y + 0.215 * size;
  const hipHeight = place('thighL').y;

  const parts: Part[] = [];
  const add = (
    name: PartName,
    parent: PartName | null,
    boneName: string,
    pivot: THREE.Vector3,
    bend: THREE.Quaternion,
    joint: Joint | null,
    shapes: Shape[]
  ): void => {
    const up = parent ? parts[PARTS.indexOf(parent)] : null;
    const { center, turn, box, halfLength, radius } = shapes[0];
    const half = new THREE.Vector3(0, box ? box.y : halfLength, 0).applyQuaternion(turn);
    parts[PARTS.indexOf(name)] = {
      bone: bone(boneName),
      parent: parent ? PARTS.indexOf(parent) : -1,
      pivot,
      neutral: up ? up.neutral.clone().multiply(bend) : bend,
      shapes,
      core: {
        from: center.clone().sub(half),
        to: center.clone().add(half),
        radius: box ? radius + box.z : radius,
      },
      joint,
    };
  };
  const about = (axis: THREE.Vector3, degrees: number) =>
    new THREE.Quaternion().setFromAxisAngle(axis, degToRad(degrees));
  const reach = (...degrees: number[]) => degrees.map(degToRad) as Joint['reach'];

  // Bending forward is a turn about +X for the back and the neck, about -X for hips and elbows
  add('pelvis', null, 'hips', new THREE.Vector3(0, hipHeight + 0.03 * size, 0), new THREE.Quaternion(), null, [
    trunk(['hips', 'spine'], hipHeight - 0.09 * size, waist.y + 0.03 * size),
  ]);
  add('chest', 'pelvis', 'chest', waist, about(X, 25), { axis: X, reach: reach(48, 28, 32), ease: about(X, 14) }, [
    trunk(['spine', 'chest', 'shoulderL', 'shoulderR'], waist.y + 0.03 * size, neck.y + 0.01 * size),
  ]);
  const skull = { from: new THREE.Vector3(0, top - 0.15 * size, 0.01), to: new THREE.Vector3(0, top - 0.09 * size, 0.01) };
  add('head', 'chest', 'head', neck, about(X, -2), { axis: X, reach: reach(50, 36, 62), ease: about(X, 12) }, [
    { ...limb(['head'], skull.from, skull.to, 0.088, 0.1), halfLength: 0.03 * size },
  ]);
  for (const side of ['L', 'R'] as const) {
    const out = side === 'L' ? 1 : -1;
    const shoulder = place(`upperArm${side}`);
    const elbow = place(`foreArm${side}`);
    const wrist = place(`hand${side}`);
    const arm = elbow.clone().sub(shoulder).normalize();
    const knuckles = wrist.clone().addScaledVector(arm, 0.09 * size);
    // The middle of what an arm can reach is forwards and a bit outwards
    const forward = new THREE.Vector3(0.6 * out, 0, 0.8);
    const raised = new THREE.Quaternion().setFromUnitVectors(arm, forward);
    const hanging = new THREE.Quaternion().setFromUnitVectors(arm, new THREE.Vector3(0.22 * out, -0.93, 0.3).normalize());
    add(`upperArm${side}`, 'chest', `upperArm${side}`, shoulder, raised, { axis: forward, reach: reach(55, 96, 96), ease: hanging }, [
      limb([`upperArm${side}`], shoulder, elbow, 0.045, 0.066),
    ]);
    const hinge = new THREE.Vector3(Math.cos(Math.PI / 6), (Math.sin(Math.PI / 6) * out), 0);
    add(`foreArm${side}`, `upperArm${side}`, `foreArm${side}`, elbow, about(hinge, -72), { axis: hinge, reach: reach(73), ease: about(hinge, -45) }, [
      limb([`foreArm${side}`], elbow, knuckles, 0.036, 0.05),
    ]);
    const hip = place(`thigh${side}`);
    const knee = place(`shin${side}`);
    const ankle = place(`foot${side}`);
    const spread = about(X, -40).multiply(about(Z, 10 * out)).multiply(about(Y, 10 * out));
    add(`thigh${side}`, 'pelvis', `thigh${side}`, hip, spread, { axis: X, reach: reach(56, 24, 36), ease: about(X, -24) }, [
      limb([`thigh${side}`], hip, knee, 0.07, 0.094),
    ]);
    const foot = new THREE.Vector3(0, 0, 1).applyAxisAngle(X, ANKLE);
    const heel = ankle.clone().addScaledVector(foot, -0.02 * size).add(new THREE.Vector3(0, -0.035 * size, 0));
    add(`shin${side}`, `thigh${side}`, `shin${side}`, knee, about(X, 70), { axis: X, reach: reach(71), ease: about(X, 36) }, [
      limb([`shin${side}`], knee, ankle, 0.046, 0.066),
      { ...limb([`foot${side}`], heel, heel.clone().addScaledVector(foot, 0.17 * size), 0.036, 0.04), ankle },
    ]);
  }

  const straight = (part: PartName, other: PartName = part): Follower => ({
    part: PARTS.indexOf(part),
    other: PARTS.indexOf(other),
    bend: null,
    about: parts[PARTS.indexOf(other)].pivot,
  });
  const followers = rig.names.map((name): Follower => {
    const side = name.slice(-1) as 'L' | 'R';
    switch (name.replace(/[LR]$/, '')) {
      case 'hips':
        return straight('pelvis');
      case 'spine':
        return straight('pelvis', 'chest');
      case 'neck':
        return straight('chest', 'head');
      case 'head':
        return straight('head');
      case 'upperArm':
        return straight(`upperArm${side}`);
      case 'foreArm':
      case 'hand':
        return straight(`foreArm${side}`);
      case 'thigh':
        return straight(`thigh${side}`);
      case 'shin':
        return straight(`shin${side}`);
      case 'foot':
      case 'toe':
        return { ...straight(`shin${side}`), bend: about(X, THREE.MathUtils.radToDeg(ANKLE)), about: place(`foot${side}`) };
      default:
        return straight('chest');
    }
  });
  return { parts, followers };
}

/** The two axes across a joint axis, as the physics library picks them. */
function across(axis: THREE.Vector3): [THREE.Vector3, THREE.Vector3] {
  const sign = axis.z < 0 ? -1 : 1;
  const a = -1 / (sign + axis.z);
  const b = axis.x * axis.y * a;
  return [
    new THREE.Vector3(1 + sign * axis.x * axis.x * a, sign * b, -sign * axis.x),
    new THREE.Vector3(b, sign + axis.y * axis.y * a, -axis.y),
  ];
}

/** The three turns of a joint, as the inner joint set numbers its axes. */
const ANGLES = [3, 4, 5] as const;
interface RawJoints {
  jointSetLimits(handle: number, axis: number, min: number, max: number): void;
  jointConfigureMotor(handle: number, axis: number, to: number, speed: number, stiffness: number, damping: number): void;
}

const GROUPS = makeCollisionGroups(
  CG.PEDESTRIAN,
  CG.GROUND | CG.STATIC_WORLD | CG.PROPS_BREAKABLE | CG.PEDESTRIAN | CG.TRAFFIC | CG.PLAYER_SHELL
);

const q1 = new THREE.Quaternion();
const q2 = new THREE.Quaternion();
const v1 = new THREE.Vector3();
const v2 = new THREE.Vector3();

/** How every bone of someone is turned and placed in the world, as the crowd draws them. */
export interface WorldPose {
  turns: Float32Array;
  places: Float32Array;
  position: THREE.Vector3;
  turn: THREE.Quaternion;
  scale: number;
}

/** How loose the ankles are `age` seconds after someone was hit, from 0 to 1. */
export const ankleLooseness = (age: number) => THREE.MathUtils.smoothstep(age, 0, ANKLE_SECONDS);

/** Numbers kept per part: place (3) and turn (4). */
export const PART_NUMBERS = 7;

export class Ragdoll {
  readonly bodies: RAPIER.RigidBody[] = [];
  readonly colliders: RAPIER.Collider[][] = [];
  /** By part: what it hangs on its parent with, and where the muscles pull that, an angle per axis. */
  private readonly joints = new Map<number, { joint: RAPIER.ImpulseJoint; ease: number[] }>();
  private tension = -1;
  /** How loose the ankles are, from 0 to 1. */
  private ankles = 1;
  private slumped = false;

  /**
   * Takes over from an animated person: same pose, and moving at `velocity`.
   * @param poses place and turn of every part, as `readPoses` gives them
   * @param torn parts that are not attached to their parent any more
   */
  constructor(
    private readonly physics: PhysicsWorld,
    private readonly figure: Figure,
    private readonly scale: number,
    poses: Float32Array,
    velocity: THREE.Vector3,
    torn: ReadonlySet<number> = new Set()
  ) {
    const { world } = physics;
    figure.parts.forEach((part, i) => {
      const o = i * PART_NUMBERS;
      const body = world.createRigidBody(
        RAPIER.RigidBodyDesc.dynamic()
          .setTranslation(poses[o], poses[o + 1], poses[o + 2])
          .setRotation({ x: poses[o + 3], y: poses[o + 4], z: poses[o + 5], w: poses[o + 6] })
          .setLinvel(velocity.x, velocity.y, velocity.z)
          .setLinearDamping(0.08)
          .setAngularDamping(1.4)
          .setAdditionalSolverIterations(EXTRA_ITERATIONS)
          .setSoftCcdPrediction(LOOK_AHEAD)
          .setCanSleep(false)
      );
      this.bodies.push(body);
      this.colliders.push(
        part.shapes.map((shape) => {
          const { box, radius, halfLength } = shape;
          const desc = box
            ? RAPIER.ColliderDesc.roundCuboid(box.x * scale, box.y * scale, box.z * scale, radius * scale)
            : RAPIER.ColliderDesc.capsule(halfLength * scale, radius * scale);
          this.fit(part, shape);
          return world.createCollider(
            desc
              .setTranslation(v1.x, v1.y, v1.z)
              .setRotation(q1)
              .setDensity(DENSITY)
              .setFriction(FRICTION)
              .setRestitution(0.05)
              .setCollisionGroups(GROUPS),
            body
          );
        })
      );
      if (part.parent >= 0 && !torn.has(i)) this.connect(i);
    });
  }

  /** Leaves the place of a shape on its body in `v1`, and its turn in `q1`. */
  private fit(part: Part, shape: Shape): void {
    v1.copy(shape.center);
    q1.copy(shape.turn);
    if (shape.ankle) {
      q2.setFromAxisAngle(X, (this.ankles - 1) * ANKLE);
      v1.sub(shape.ankle).applyQuaternion(q2).add(shape.ankle);
      q1.premultiply(q2);
    }
    v1.sub(part.pivot).applyQuaternion(part.neutral).multiplyScalar(this.scale);
    q1.premultiply(part.neutral);
  }

  /** The library offers limits and motors of ball joints only on its inner set of joints. */
  private raw(joint: RAPIER.ImpulseJoint): RawJoints {
    return (joint as unknown as { rawSet: RawJoints }).rawSet;
  }

  /** Lets the muscles go slack, `age` seconds after the body was hit. Its fastest part moves at `pace` m/s. */
  relax(age: number, pace: number): void {
    const slumped = age > TENSE_SECONDS && pace < (this.slumped ? HOLDS_ABOVE : SLUMPS_BELOW);
    if (slumped !== this.slumped) this.slump(slumped);
    const ankles = ankleLooseness(age);
    if (ankles !== this.ankles) {
      this.ankles = ankles;
      this.figure.parts.forEach((part, i) => {
        part.shapes.forEach((shape, k) => {
          if (!shape.ankle) return;
          this.fit(part, shape);
          this.colliders[i][k].setTranslationWrtParent(v1);
          this.colliders[i][k].setRotationWrtParent(q1);
        });
      });
    }
    // In steps, because nobody sees a small difference
    const tension = Math.round(LIMP + (TENSE - LIMP) * Math.exp(-((age / TENSE_SECONDS) ** 2)));
    if (tension === this.tension) return;
    this.tension = tension;
    for (const { joint, ease } of this.joints.values()) {
      ease.forEach((to, k) => {
        this.raw(joint).jointConfigureMotor(joint.handle, ANGLES[k], to, 0, tension, STIFFNESS);
      });
    }
  }

  private slump(slumped: boolean): void {
    this.slumped = slumped;
    const { Min, Average } = RAPIER.CoefficientCombineRule;
    this.colliders.forEach((colliders, i) => {
      if (!PROPS.has(PARTS[i])) return;
      for (const collider of colliders) {
        collider.setFriction(slumped ? SLUMP_FRICTION : FRICTION);
        collider.setFrictionCombineRule(slumped ? Min : Average);
      }
    });
  }

  /** Cuts a part, and whatever hangs on it, off its parent. */
  tear(part: number): void {
    const cut = this.joints.get(part);
    if (!cut) return;
    this.physics.world.removeImpulseJoint(cut.joint, true);
    this.joints.delete(part);
  }

  private connect(i: number): void {
    const { parts } = this.figure;
    const part = parts[i];
    const parent = parts[part.parent];
    const { axis, reach, ease } = part.joint!;
    const anchor = v1.copy(part.pivot).sub(parent.pivot).applyQuaternion(parent.neutral).multiplyScalar(this.scale);
    const along = v2.copy(axis).applyQuaternion(parent.neutral).normalize();
    const zero = { x: 0, y: 0, z: 0 };
    const data =
      reach.length === 1
        ? RAPIER.JointData.revolute(anchor, zero, along)
        : RAPIER.JointData.generic(
            anchor,
            zero,
            along,
            RAPIER.JointAxesMask.LinX | RAPIER.JointAxesMask.LinY | RAPIER.JointAxesMask.LinZ
          );
    const { world } = this.physics;
    const joint = world.createImpulseJoint(data, this.bodies[part.parent], this.bodies[i], true);
    joint.setContactsEnabled(false);
    const [b, c] = across(along);
    // From the middle of what the joint allows to where the muscles pull it, seen from the parent
    const pull = parent.neutral.clone().multiply(ease).multiply(part.neutral.clone().invert());
    if (pull.w < 0) pull.set(-pull.x, -pull.y, -pull.z, -pull.w);
    const bend = new THREE.Vector3(pull.x, pull.y, pull.z);
    this.joints.set(i, {
      joint,
      ease: reach.map((most, k) =>
        clamp(2 * Math.asin(clamp(bend.dot([along, b, c][k]), -1, 1)), -0.9 * most, 0.9 * most)
      ),
    });
    reach.forEach((most, k) => this.raw(joint).jointSetLimits(joint.handle, ANGLES[k], -most, most));
  }

  /** Mean speed upwards of the whole body. */
  rise(): number {
    let mass = 0;
    let sum = 0;
    for (const body of this.bodies) {
      mass += body.mass();
      sum += body.mass() * body.linvel().y;
    }
    return sum / mass;
  }

  /** Takes `speed` off the upward speed of every part. */
  holdDown(speed: number): void {
    for (const body of this.bodies) {
      const v = body.linvel();
      body.setLinvel({ x: v.x, y: v.y - speed, z: v.z }, true);
    }
  }

  /**
   * Holds parts back that got faster than `fastest`. A body that is squeezed between the taxi and a wall
   * would otherwise shoot out like a bar of soap.
   * @param before place and turn of every part before the last step of `dt` seconds
   */
  calm(fastest: number, before: Float32Array, dt: number): void {
    this.bodies.forEach((body, i) => {
      const w = body.angvel();
      const spin = Math.hypot(w.x, w.y, w.z) / MAX_SPIN;
      if (spin > 1) body.setAngvel({ x: w.x / spin, y: w.y / spin, z: w.z / spin }, true);
      const v = body.linvel();
      const over = Math.hypot(v.x, v.y, v.z) / fastest;
      if (over <= 1) return;
      const [x, y, z] = [v.x / over, v.y / over, v.z / over];
      const o = i * PART_NUMBERS;
      body.setLinvel({ x, y, z }, true);
      body.setTranslation({ x: before[o] + x * dt, y: before[o + 1] + y * dt, z: before[o + 2] + z * dt }, true);
    });
  }

  /**
   * Puts every part that slipped through the ground back on top of it. The ground is a thin sheet and
   * would hold on to a foot from below. Says whether there was one.
   */
  liftOut(groundAt: (x: number, z: number) => number): boolean {
    let any = false;
    this.figure.parts.forEach(({ shapes }, i) => {
      let sunk = 0;
      shapes.forEach(({ halfLength }, k) => {
        const collider = this.colliders[i][k];
        const { x, y, z } = collider.translation();
        v1.set(0, halfLength * this.scale, 0).applyQuaternion(q1.copy(collider.rotation()));
        if (v1.y > 0) v1.negate();
        // The lower end of its middle line
        sunk = Math.max(sunk, groundAt(x + v1.x, z + v1.z) - y - v1.y);
      });
      if (sunk <= 0) return;
      any = true;
      const body = this.bodies[i];
      const p = body.translation();
      const v = body.linvel();
      body.setTranslation({ x: p.x, y: p.y + Math.min(sunk + 0.02, 0.04), z: p.z }, true);
      body.setLinvel({ x: v.x, y: Math.max(0, v.y), z: v.z }, true);
    });
    return any;
  }

  /** Copies place and turn of every part. */
  read(out: Float32Array): void {
    this.bodies.forEach((body, i) => {
      const o = i * PART_NUMBERS;
      const p = body.translation();
      const r = body.rotation();
      out[o] = p.x;
      out[o + 1] = p.y;
      out[o + 2] = p.z;
      out[o + 3] = r.x;
      out[o + 4] = r.y;
      out[o + 5] = r.z;
      out[o + 6] = r.w;
    });
  }

  dispose(): void {
    for (const body of this.bodies) this.physics.world.removeRigidBody(body);
    this.bodies.length = this.colliders.length = 0;
    this.joints.clear();
  }
}

/**
 * Place and turn of every part for someone in this pose. Parts are lined up from the pelvis outwards so
 * that every joint fits, and none is bent further than it can go.
 */
export function readPoses(figure: Figure, rig: Rig, pose: WorldPose, out: Float32Array): void {
  const { parts } = figure;
  const turns = parts.map((part) => {
    // From the skin at rest to the bone where it is now
    const now = new THREE.Quaternion().fromArray(pose.turns, part.bone * 4);
    const unbind = new THREE.Quaternion().fromArray(rig.unbindTurns, part.bone * 4);
    return pose.turn.clone().multiply(now).multiply(unbind).multiply(part.neutral.clone().invert());
  });
  const places: THREE.Vector3[] = [];
  parts.forEach((part, i) => {
    const place = new THREE.Vector3();
    if (part.parent < 0) {
      // The skin at the middle of the pelvis goes along with the hip bone
      const skin = turns[i].clone().multiply(part.neutral);
      place
        .copy(part.pivot)
        .sub(restPlace(rig, part.bone))
        .multiplyScalar(pose.scale)
        .applyQuaternion(skin)
        .add(
          v1
            .fromArray(pose.places, part.bone * 3)
            .multiplyScalar(pose.scale)
            .applyQuaternion(pose.turn)
        )
        .add(pose.position);
    } else {
      const parent = parts[part.parent];
      clampTurn(turns[part.parent], turns[i], part, parent);
      place
        .copy(part.pivot)
        .sub(parent.pivot)
        .multiplyScalar(pose.scale)
        .applyQuaternion(parent.neutral)
        .applyQuaternion(turns[part.parent])
        .add(places[part.parent]);
    }
    places.push(place);
    place.toArray(out, i * PART_NUMBERS);
    turns[i].toArray(out, i * PART_NUMBERS + 3);
  });
}

/** Brings the turn of a part within reach of its joint. */
function clampTurn(parentTurn: THREE.Quaternion, turn: THREE.Quaternion, part: Part, parent: Part): void {
  const { axis, reach } = part.joint!;
  const rel = q1.copy(parentTurn).invert().multiply(turn);
  if (rel.w < 0) rel.set(-rel.x, -rel.y, -rel.z, -rel.w);
  const main = v1.copy(axis).applyQuaternion(parent.neutral).normalize();
  const bend = v2.set(rel.x, rel.y, rel.z);
  const within = (value: number, limit: number) => {
    const most = Math.sin((limit * 0.96) / 2);
    return clamp(value, -most, most);
  };
  const [b, c] = across(main);
  const x = within(bend.dot(main), reach[0]);
  const y = reach.length === 3 ? within(bend.dot(b), reach[1]) : 0;
  const z = reach.length === 3 ? within(bend.dot(c), reach[2]) : 0;
  const bent = main.multiplyScalar(x).addScaledVector(b, y).addScaledVector(c, z);
  const w = Math.sqrt(Math.max(0.01, 1 - bent.lengthSq()));
  turn.copy(parentTurn).multiply(q2.set(bent.x, bent.y, bent.z, w).normalize());
}
