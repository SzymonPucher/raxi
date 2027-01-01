import { BALANCE } from '../core/config/balance';
import { Blow, Motion, Touch, measureBlow, ramp } from '../physics/crash';
import { CollisionContactEvent, PhysicsWorld, RAPIER } from '../physics/PhysicsWorld';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { PileUp, TrafficCar } from './TrafficCar';
import { TrafficManager } from './TrafficManager';

/** Someone ran into something, just now. */
export interface Collision extends Blow {
  /** Who ran into it: a car, or null for the taxi */
  by: TrafficCar | null;
  /** What was hit: a car, or null for a house, a fence and the like */
  car: TrafficCar | null;
  /** Where they touch */
  x: number;
  y: number;
  z: number;
  /** From `by` to what was hit */
  nx: number;
  nz: number;
  /** Velocity of `by` before the blow */
  vx: number;
  vz: number;
  /** How high and wildly the car that was hit flies, from 0 to 1 */
  show: number;
  /** More than 1 if the taxi gets paid for the car: how many are wrecked in the same pile-up by now */
  pileUp: number;
}

/** The taxi slides along something. */
export interface Scrape {
  x: number;
  y: number;
  z: number;
  /** m/s */
  pace: number;
  kind: 'traffic' | 'wall';
}

export interface CrashReport {
  collisions: Collision[];
  scrapes: Scrape[];
}

/** Two that have just hit each other cannot do so again for this long, in seconds: that is still the same blow. */
const SAME_BLOW = 0.25;
/** m/s by which a car has to be jolted by another wreck to be one as well */
const WRECKING_JOLT = 4;
/** Cars that a wreck can take with it for which the taxi still gets paid */
const PAID_CARS = 3;
/** A wreck hands on the blow to the next car, which hands it on again. Who comes after that stands like a wall. */
const MAX_GENERATION = 3;
/** With a Bulldozer Bumper even a nudge at this speed (m/s) sends a car off, and every hit pushes harder */
const BULLDOZER_CLOSING = 0.8;
const BULLDOZER_SHOVE = 0.6;
/** Someone on a bike weighs next to nothing, but is hit all the same from this many m/s */
const CYCLIST_CLOSING = 2.5;
const SCRAPE_PACE = 4;

/**
 * Finds out who has hit whom in a physics step and how hard, and makes the hard hits look the part. The physics
 * engine alone decides how everyone bounces off; only the car that was hit gets something on top.
 */
export class Crashes {
  private readonly before = new Map<TrafficCar, Motion>();
  private readonly lastBlow = new Map<string, number>();
  private time = 0;

  constructor(
    private readonly physics: PhysicsWorld,
    private readonly vehicle: ArcadeVehicle,
    private readonly traffic: TrafficManager
  ) {}

  reset(): void {
    this.before.clear();
    this.lastBlow.clear();
  }

  /** Call right before the physics step, after everything has got its velocity. */
  beforeStep(dt: number): void {
    this.time += dt;
    this.traffic.preparePlayerCollisions(this.vehicle, dt);
    this.traffic.preparePileUps(dt, MAX_GENERATION);
    this.vehicle.capturePreStepVelocity();
    this.before.clear();
    for (const car of this.traffic.everyone) if (car.active && car.knocked && !car.crushed) this.before.set(car, car.motion);
    for (const [pair, at] of this.lastBlow) if (this.time - at > SAME_BLOW) this.lastBlow.delete(pair);
  }

  /** Call right after the physics step with the contacts that came out of it. */
  afterStep(contacts: readonly CollisionContactEvent[], bulldozer = false): CrashReport {
    const collisions: Collision[] = [];
    const scrapes: Scrape[] = [];
    for (const { colliderA, colliderB, tagA, tagB } of contacts) {
      if (!tagA || !tagB) continue;
      const a = { tag: tagA, collider: colliderA };
      const b = { tag: tagB, collider: colliderB };
      const [one, other] = tagB.kind === 'player' || (tagA.kind !== 'player' && tagB.kind === 'traffic') ? [b, a] : [a, b];
      const hitsTraffic = other.tag.kind === 'traffic';
      if (!hitsTraffic && other.tag.kind !== 'building') continue;
      const car = other.tag.kind === 'traffic' ? this.traffic.getCarById(other.tag.id) : null;
      if (car === undefined) continue;
      if (one.tag.kind === 'player') {
        this.taxiTouches(one.collider, other.collider, car, bulldozer, collisions, scrapes);
      } else if (one.tag.kind === 'traffic') {
        const wreck = this.traffic.getCarById(one.tag.id);
        if (wreck) this.wreckTouches(wreck, one.collider, other.collider, car, collisions);
      }
    }
    return { collisions, scrapes };
  }

  private touch(a: number, b: number): Touch | null {
    const { world } = this.physics;
    const [one, other]: Array<RAPIER.Collider | null> = [world.getCollider(a), world.getCollider(b)];
    return one && other ? this.physics.touchBetween(one, other) : null;
  }

  private motionOf(car: TrafficCar): Motion {
    return this.before.get(car) ?? car.motion;
  }

  /** True once for every blow between two, however many steps it takes. */
  private isNew(pair: string): boolean {
    if (this.lastBlow.has(pair)) return false;
    this.lastBlow.set(pair, this.time);
    return true;
  }

  private taxiTouches(
    taxi: number,
    other: number,
    car: TrafficCar | null,
    bulldozer: boolean,
    collisions: Collision[],
    scrapes: Scrape[]
  ): void {
    const touch = this.touch(taxi, other);
    if (!touch) return;
    const motion = this.vehicle.preImpactMotion;
    const blow = measureBlow(motion, car && this.motionOf(car), touch);
    if (blow.sliding > SCRAPE_PACE) {
      scrapes.push({ x: touch.x, y: touch.y, z: touch.z, pace: blow.sliding, kind: car ? 'traffic' : 'wall' });
    }
    // Even a scratch makes the other driver stop
    if (car) car.struck = true;
    const nudge = car?.isCyclist ? CYCLIST_CLOSING : BULLDOZER_CLOSING;
    const hard = blow.joltA >= BALANCE.crashMinJolt || (car && (bulldozer || car.isCyclist) && blow.closing >= nudge);
    if (!hard || !this.isNew(car ? `taxi ${car.id}` : 'taxi wall')) return;
    const { nx, nz } = touch;
    let show = 0;
    if (car) {
      show = car.takeBlow(blow.joltB, nx, nz, bulldozer ? blow.joltB * BULLDOZER_SHOVE : 0);
      car.generation = 0;
      car.pileUp = { cars: 1 };
    }
    this.vehicle.takeBlow(ramp(blow.joltA, BALANCE.crashMinJolt, 11), -nx, -nz);
    collisions.push({ ...blow, ...touch, by: null, car, vx: motion.vx, vz: motion.vz, show, pileUp: 0 });
  }

  private wreckTouches(one: TrafficCar, a: number, b: number, other: TrafficCar | null, collisions: Collision[]): void {
    // A wreck that leans on another one does so for seconds
    const pair = other ? `${Math.min(one.id, other.id)} ${Math.max(one.id, other.id)}` : `${one.id} wall`;
    if (this.lastBlow.has(pair)) return;
    let touch = this.touch(a, b);
    if (!touch) return;
    let by = one;
    let car = other;
    // Whoever was hit first passes it on
    if (car && car.struck && (!by.struck || car.generation < by.generation)) {
      [by, car] = [car, by];
      touch = { ...touch, nx: -touch.nx, nz: -touch.nz };
    }
    const motion = this.motionOf(by);
    const blow = measureBlow(motion, car && this.motionOf(car), touch);
    if (Math.max(blow.joltA, blow.joltB) < BALANCE.crashMinJolt || !this.isNew(pair)) return;
    let show = 0;
    let pileUp = 0;
    if (car) {
      const first = !car.struck;
      show = car.takeBlow(blow.joltB, touch.nx, touch.nz) * 0.8;
      if (first) {
        car.generation = by.generation + 1;
        car.pileUp = by.pileUp;
        if (blow.joltB >= WRECKING_JOLT && !car.isCyclist) pileUp = this.pay(car.pileUp);
      }
    }
    collisions.push({ ...blow, ...touch, by, car, vx: motion.vx, vz: motion.vz, show, pileUp });
  }

  private pay(pileUp: PileUp | null): number {
    if (!pileUp || pileUp.cars > PAID_CARS) return 0;
    return ++pileUp.cars;
  }
}
