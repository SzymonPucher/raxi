import * as THREE from 'three';
import { PhysicsWorld, RAPIER } from '../physics/PhysicsWorld';
import { Crowd, MAX_WOUNDS, Person } from '../people/Crowd';
import { LimpBody } from '../people/LimpBody';
import { PARTS, PART_NUMBERS, Ragdoll, ankleLooseness, figureOf, readPoses } from '../people/Ragdoll';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { TaxiShell } from '../vehicle/TaxiShell';

/** What hit a part of someone's body. */
export type Striker = 'taxi' | 'wheel' | 'ground' | 'wall' | 'traffic';

export interface Blow {
  casualty: Casualty;
  part: number;
  by: Striker;
  /** By how much the part changed its speed at once, in m/s. */
  force: number;
  at: THREE.Vector3;
  /** Which way the wall looks that was hit, if it is broad enough to show a stain. */
  normal?: THREE.Vector3;
  /** Where the part goes now. */
  velocity: THREE.Vector3;
  /** It tore the part off. */
  tore?: boolean;
}

/** An open wound: the part it is on, where on the skin at rest, and how far the blood has soaked. */
export interface Wound {
  part: number;
  at: THREE.Vector3;
  radius: number;
  age: number;
}

export interface Casualty {
  person: Person;
  /** Lower arms and legs that came off, and who draws them. */
  torn: Map<number, Person>;
  limp: LimpBody;
  /** Null while the body lies still. */
  doll: Ragdoll | null;
  /** Seconds since they were first hit, and since they last moved much. */
  age: number;
  still: number;
  /** Seconds since the taxi last touched them. */
  untouched: number;
  /** Speed of every part before the current step. */
  speeds: Float32Array;
  /** Seconds until a part can report the next blow, and the next wheel over it. */
  sore: Float32Array;
  crushed: Float32Array;
  /** Speed of the fastest part in m/s, and how fast the trunk slides over the ground. */
  pace: number;
  sliding: number;
  wounds: Wound[];
  /** How badly they bleed, from 0 to 1, and how much of their blood is left. */
  bleeding: number;
  blood: number;
}

/** So many bodies stay in town; then the one that is farthest away goes. */
const MAX_BODIES = 18;
const FORGET_DISTANCE = 170;
/** Changes of speed in m/s: below the first a blow is not worth a mention, above the second it bleeds. */
const HARMLESS = 2.2;
const BLEEDS = 4;
/** A blow like this tears off a lower arm or leg: once in six hits at 100 km/h, in every second at 120. */
const TEARS = 46;
const LIMBS = [PARTS.indexOf('shinL'), PARTS.indexOf('shinR'), PARTS.indexOf('foreArmL'), PARTS.indexOf('foreArmR')];
const GRAVITY = 9.81;
/** Air holds a falling body back by this much times its speed squared. */
const AIR_DRAG = 0.0045;
/** Bodies go over the roof but never sky-high: about a metre above where they were hit. */
const MAX_RISE = 4.4;
/** A part of a body gets this many times as fast as the taxi that hits it at most, or this fast in m/s. */
const MAX_WHIP = 1.7;
const SLOW = 8;
/** Half the length and width of the taxi, and how close it has to come to disturb a body. */
const TAXI_LENGTH = 2.43;
const TAXI_WIDTH = 0.93;
const WAKE_MARGIN = 0.7;
const WHEEL_RADIUS = 0.36;
const HALF_TYRE = 0.09;
/** Flesh and bone give way to this share of their thickness under a wheel. */
const SQUASHED = 0.6;
/** Parts higher above the ground than this are not under the wheels. */
const LYING = 0.34;
const COUNT = PARTS.length;
const TRUNK = [PARTS.indexOf('pelvis'), PARTS.indexOf('chest')];

/** Half the height a wall needs to show a stain, and how far from its edge that has to be. */
const WALL_HEIGHT = 1.2;
const WALL_EDGE = 0.5;

const nearest = new THREE.Vector3();
const from = new THREE.Vector3();
const to = new THREE.Vector3();
const turn = new THREE.Quaternion();

/** The people who were run over, from the blow until long after. */
export class Casualties {
  readonly all: Casualty[] = [];
  /** Where those are who do not fly through the air any more; other drivers look out for them. */
  readonly lying: Array<{ x: number; z: number }> = [];
  private readonly shell: TaxiShell;
  private readonly blows: Blow[] = [];
  /** How fast the taxi went into the current step. */
  private taxiPace = 0;

  constructor(
    private readonly physics: PhysicsWorld,
    private readonly crowd: Crowd,
    private readonly groundAt: (x: number, z: number) => number
  ) {
    this.shell = new TaxiShell(physics);
  }

  /** Someone of the crowd loses their footing while moving at `velocity`. */
  knockDown(person: Person, velocity: THREE.Vector3): Casualty {
    const { model } = person;
    const figure = figureOf(model);
    const pose = this.crowd.worldPose(person);
    const limp = new LimpBody(figure, pose.scale);
    readPoses(figure, model.rig, pose, limp.now);
    person.scale = pose.scale;
    limp.settle();
    this.crowd.makeLimp(person, limp);
    const casualty: Casualty = {
      person,
      torn: new Map(),
      limp,
      doll: new Ragdoll(this.physics, figure, pose.scale, limp.now, velocity),
      age: 0,
      still: 0,
      untouched: 0,
      speeds: new Float32Array(COUNT * 3),
      sore: new Float32Array(COUNT),
      crushed: new Float32Array(COUNT),
      pace: 0,
      sliding: 0,
      wounds: [],
      bleeding: 0,
      blood: 1,
    };
    this.all.push(casualty);
    return casualty;
  }

  /** Call right before a physics step. */
  beforeStep(vehicle: ArcadeVehicle, dt: number): void {
    const { x, z } = vehicle.currPosition;
    this.taxiPace = vehicle.speed;
    let near = false;
    for (const casualty of this.all) {
      const { limp } = casualty;
      if (!casualty.doll) {
        if (vehicle.isGhost || vehicle.speed < 0.3 || !this.isUnder(vehicle, limp)) continue;
        const torn = new Set(casualty.torn.keys());
        casualty.doll = new Ragdoll(this.physics, limp.figure, limp.scale, limp.now, new THREE.Vector3(), torn);
        casualty.still = 0;
        casualty.untouched = 0;
      }
      limp.keep();
      limp.loosenAnkles(ankleLooseness(casualty.age));
      casualty.doll.relax(casualty.age, casualty.pace);
      casualty.doll.bodies.forEach((body, i) => {
        const v = body.linvel();
        casualty.speeds[i * 3] = v.x;
        casualty.speeds[i * 3 + 1] = v.y;
        casualty.speeds[i * 3 + 2] = v.z;
        body.setLinearDamping(AIR_DRAG * Math.hypot(v.x, v.y, v.z));
      });
      if (Math.hypot(limp.now[0] - x, limp.now[2] - z) < 9) near = true;
    }
    if (near && !vehicle.isGhost) this.shell.follow(vehicle, dt);
    else this.shell.rest();
  }

  /** Whether the taxi is about to reach any part of a body. */
  private isUnder(vehicle: ArcadeVehicle, limp: LimpBody): boolean {
    const { currPosition, forwardDir, rightDir, forwardSpeed } = vehicle;
    const { now } = limp;
    if (Math.hypot(now[0] - currPosition.x, now[2] - currPosition.z) > 7) return false;
    const ahead = Math.abs(forwardSpeed) * 0.05;
    for (let o = 0; o < now.length; o += PART_NUMBERS) {
      const dx = now[o] - currPosition.x;
      const dz = now[o + 2] - currPosition.z;
      if (
        Math.abs(dx * forwardDir.x + dz * forwardDir.z) < TAXI_LENGTH + WAKE_MARGIN + ahead &&
        Math.abs(dx * rightDir.x + dz * rightDir.z) < TAXI_WIDTH + WAKE_MARGIN &&
        Math.abs(now[o + 1] - currPosition.y) < 2.5
      ) {
        return true;
      }
    }
    return false;
  }

  /** Call right after a physics step. Returns the blows that people took in it. */
  afterStep(vehicle: ArcadeVehicle, dt: number): readonly Blow[] {
    this.blows.length = 0;
    for (const casualty of this.all) {
      casualty.age += dt;
      if (casualty.doll) {
        this.rollOver(casualty, casualty.doll, vehicle);
        this.follow(casualty, casualty.doll, vehicle, dt);
      }
      this.soak(casualty, dt);
    }
    for (const blow of this.blows) this.hurt(blow);
    this.forget(vehicle);
    this.lying.length = 0;
    for (const { pace, limp } of this.all) if (pace < 4) this.lying.push({ x: limp.now[0], z: limp.now[2] });
    return this.blows;
  }

  /** A hard blow opens a wound, or makes the one next to it worse. */
  private hurt(blow: Blow): void {
    const { casualty, part, by, force, at } = blow;
    if (force < BLEEDS) return;
    const hard = Math.min(1, (force - BLEEDS) / 18);
    this.wound(casualty, part, casualty.limp.toRest(part, at, new THREE.Vector3()), (by === 'wheel' ? 0.17 : 0.07) + hard * 0.12);
    casualty.bleeding = Math.min(1, casualty.bleeding + hard * 0.45 + 0.05);
    casualty.blood = Math.max(0, casualty.blood - 0.04 - hard * 0.08);
    if (force > TEARS && by !== 'ground' && LIMBS.includes(part)) blow.tore = this.tear(casualty, part);
  }

  /** Whether the limb came off: not if it had before. */
  private tear(casualty: Casualty, part: number): boolean {
    const { person, limp, doll, torn } = casualty;
    const other = doll && !torn.has(part) ? this.crowd.copy(person) : null;
    if (!other) return false;
    doll!.tear(part);
    this.crowd.makeLimp(other, limp.split(part, person.model.rig));
    torn.set(part, other);
    // The stump and the end of the limb are the same place on the skin
    this.wound(casualty, part, limp.figure.parts[part].pivot.clone(), 0.2);
    casualty.bleeding = 1;
    return true;
  }

  private wound(casualty: Casualty, part: number, place: THREE.Vector3, radius: number): void {
    const { wounds } = casualty;
    const close = wounds.find((w) => w.part === part && w.at.distanceTo(place) < 0.14);
    if (close) close.radius = Math.min(0.3, Math.max(close.radius, radius) + 0.02);
    else {
      // With no room for another the smallest one is forgotten
      if (wounds.length >= MAX_WOUNDS) {
        wounds.sort((a, b) => b.radius - a.radius);
        if (wounds[MAX_WOUNDS - 1].radius > radius) return;
        wounds.pop();
      }
      wounds.push({ part, at: place, radius, age: 0 });
    }
  }

  /** Blood soaks through the clothes for a while. */
  private soak(casualty: Casualty, dt: number): void {
    const { wounds, person, torn } = casualty;
    let fresh = false;
    for (const wound of wounds) {
      if (wound.age > 8) continue;
      wound.age += dt;
      fresh = true;
    }
    if (!fresh) return;
    const soaked = wounds.map(({ at, radius, age }) => ({ at, radius: radius * (1.75 - Math.exp(-age / 2.5)) }));
    for (const p of [person, ...torn.values()]) this.crowd.paintWounds(p, soaked);
  }

  private follow(casualty: Casualty, doll: Ragdoll, vehicle: ArcadeVehicle, dt: number): void {
    const { limp, speeds, sore, crushed } = casualty;
    const { x, z } = vehicle.currPosition;
    const near = Math.hypot(limp.now[0] - x, limp.now[2] - z) < 6;
    const whip = near ? this.taxiPace * MAX_WHIP : 0;
    doll.calm(Math.max(SLOW, casualty.pace + GRAVITY * dt, whip), limp.now, dt);
    const rise = doll.rise();
    if (rise > MAX_RISE) doll.holdDown(rise - MAX_RISE);
    doll.read(limp.now);
    if (doll.liftOut(this.groundAt)) doll.read(limp.now);
    casualty.untouched += dt;
    let fastest = 0;
    doll.bodies.forEach((body, i) => {
      const v = body.linvel();
      const force = Math.hypot(
        v.x - speeds[i * 3],
        v.y - speeds[i * 3 + 1] + GRAVITY * dt,
        v.z - speeds[i * 3 + 2]
      );
      fastest = Math.max(fastest, Math.hypot(v.x, v.y, v.z));
      sore[i] -= dt;
      crushed[i] -= dt;
      if (force < HARMLESS || sore[i] > 0) return;
      const touch = this.touchOf(doll.colliders[i]);
      if (!touch) return;
      sore[i] = 0.12;
      if (touch.by === 'taxi') casualty.untouched = 0;
      this.blows.push({ casualty, part: i, force, ...touch, velocity: new THREE.Vector3(v.x, v.y, v.z) });
    });
    casualty.pace = fastest;
    casualty.sliding = this.slidingPace(limp, doll);
    casualty.still = fastest < 0.3 ? casualty.still + dt : 0;
    // A heap that never quite settles is stopped too, once it has had its time
    if (casualty.still > 0.4 || (casualty.untouched > 7 && fastest < 1) || casualty.untouched > 14) {
      doll.dispose();
      casualty.doll = null;
      casualty.pace = casualty.sliding = 0;
      limp.settle();
    }
  }

  /** Along the ground, if the pelvis or the chest is down on it. */
  private slidingPace(limp: LimpBody, doll: Ragdoll): number {
    let pace = 0;
    for (const part of TRUNK) {
      const { from: a, to: b, radius } = limp.figure.parts[part].core;
      limp.toWorld(part, to.lerpVectors(a, b, 0.5), from);
      if (from.y - this.groundAt(from.x, from.z) > radius * limp.scale + 0.06) continue;
      const v = doll.bodies[part].linvel();
      pace = Math.max(pace, Math.hypot(v.x, v.z));
    }
    return pace;
  }

  /**
   * How far a wheel at (x, z) is lifted by the bodies it rolls over. It climbs a rounded thing before it
   * is right above it, which is what makes the taxi bump instead of jump.
   */
  liftAt(x: number, z: number): number {
    let lift = 0;
    for (const { limp } of this.all) {
      if (Math.hypot(limp.now[0] - x, limp.now[2] - z) > 1.7) continue;
      for (let i = 0; i < COUNT; i++) {
        const { away, radius } = this.partNear(limp, i, x, z);
        const bump = radius * SQUASHED;
        const reach = (WHEEL_RADIUS + bump) ** 2 - away ** 2;
        if (reach > 0) lift = Math.max(lift, bump + Math.sqrt(reach) - WHEEL_RADIUS);
      }
    }
    return lift;
  }

  /** How far a lying part is from a wheel at (x, z), seen from above; `nearest` is where. */
  private partNear(
    limp: LimpBody,
    part: number,
    x: number,
    z: number,
    halfTyre = HALF_TYRE
  ): { away: number; radius: number } {
    const { core } = limp.figure.parts[part];
    limp.toWorld(part, core.from, from);
    limp.toWorld(part, core.to, to);
    const dx = to.x - from.x;
    const dz = to.z - from.z;
    const t = THREE.MathUtils.clamp(((x - from.x) * dx + (z - from.z) * dz) / (dx * dx + dz * dz + 1e-6), 0, 1);
    nearest.lerpVectors(from, to, t);
    const radius = core.radius * limp.scale;
    const lying = nearest.y - this.groundAt(nearest.x, nearest.z) < LYING;
    return { away: lying ? Math.max(0, Math.hypot(nearest.x - x, nearest.z - z) - halfTyre) : Infinity, radius };
  }

  /** Wheels hold down what they roll over, and crush it. */
  private rollOver(casualty: Casualty, doll: Ragdoll, vehicle: ArcadeVehicle): void {
    if (vehicle.isGhost || vehicle.speed < 0.5) return;
    const { limp, crushed } = casualty;
    for (const wheel of vehicle.wheels) {
      const { x, z, halfWidth } = vehicle.tyrePrint(wheel);
      if (!wheel.grounded || Math.hypot(limp.now[0] - x, limp.now[2] - z) > 1.7) continue;
      for (let i = 0; i < COUNT; i++) {
        const { away, radius } = this.partNear(limp, i, x, z, halfWidth);
        if (away > radius + 0.05) continue;
        casualty.untouched = 0;
        const body = doll.bodies[i];
        const v = body.linvel();
        body.setLinvel({ x: v.x * 0.6, y: Math.min(v.y, -0.4), z: v.z * 0.6 }, true);
        if (crushed[i] > 0) continue;
        crushed[i] = 0.25;
        this.blows.push({
          casualty,
          part: i,
          by: 'wheel',
          force: 7 + vehicle.speed * 0.35,
          at: nearest.clone(),
          velocity: new THREE.Vector3(v.x, v.y, v.z),
        });
      }
    }
  }

  /** What a part leans against right now, and where. */
  private touchOf(colliders: RAPIER.Collider[]): Pick<Blow, 'by' | 'at' | 'normal'> | null {
    const { world } = this.physics;
    let best: Pick<Blow, 'by' | 'at' | 'normal'> | null = null;
    for (const collider of colliders) {
      const others: RAPIER.Collider[] = [];
      world.contactPairsWith(collider, (other) => others.push(other));
      for (const other of others) {
        const by = this.strikerOf(other);
        if (!by || (best && by !== 'taxi')) continue;
        world.contactPair(collider, other, (manifold, flipped) => {
          if (manifold.numSolverContacts() === 0) return;
          const p = manifold.solverContactPoint(0);
          const n = manifold.normal();
          const at = new THREE.Vector3(p.x, p.y, p.z);
          // From what was hit towards the person
          const normal = new THREE.Vector3(n.x, n.y, n.z).multiplyScalar(flipped ? 1 : -1);
          best = by === 'wall' && this.showsStains(other, at, normal) ? { by, at, normal } : { by, at };
        });
      }
    }
    return best;
  }

  /** Not on fences, posts and parked cars, which have gaps, and not where it would stick out over an edge. */
  private showsStains(wall: RAPIER.Collider, at: THREE.Vector3, normal: THREE.Vector3): boolean {
    if (this.physics.getTag(wall.handle)?.kind !== 'building') return false;
    // Houses with an outline of their own
    if (wall.shapeType() !== RAPIER.ShapeType.Cuboid) return true;
    const half = wall.halfExtents();
    turn.copy(wall.rotation()).invert();
    from.copy(at).sub(wall.translation()).applyQuaternion(turn);
    to.copy(normal).applyQuaternion(turn);
    const room = Math.abs(to.x) > Math.abs(to.z) ? half.z - Math.abs(from.z) : half.x - Math.abs(from.x);
    return half.y > WALL_HEIGHT && Math.abs(to.y) < 0.5 && room > WALL_EDGE;
  }

  private strikerOf(collider: RAPIER.Collider): Striker | null {
    if (this.shell.owns(collider)) return 'taxi';
    switch (this.physics.getTag(collider.handle)?.kind) {
      case 'ground':
        return 'ground';
      case 'building':
      case 'prop':
        return 'wall';
      case 'traffic':
        return 'traffic';
      default:
        return null;
    }
  }

  private forget(vehicle: ArcadeVehicle): void {
    const { x, z } = vehicle.currPosition;
    const distance = (c: Casualty) => Math.hypot(c.limp.root.x - x, c.limp.root.z - z);
    for (let i = this.all.length - 1; i >= 0; i--) {
      if (distance(this.all[i]) > FORGET_DISTANCE) this.remove(i);
    }
    while (this.all.length > MAX_BODIES) {
      let farthest = 0;
      this.all.forEach((c, i) => {
        if (distance(c) > distance(this.all[farthest])) farthest = i;
      });
      this.remove(farthest);
    }
  }

  private remove(index: number): void {
    const [casualty] = this.all.splice(index, 1);
    casualty.doll?.dispose();
    for (const p of [casualty.person, ...casualty.torn.values()]) this.crowd.remove(p);
  }

  clear(): void {
    while (this.all.length > 0) this.remove(this.all.length - 1);
    this.lying.length = 0;
    this.shell.rest();
  }
}
