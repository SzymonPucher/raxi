import { POLICE } from '../core/config/police';
import { FreeDriver, RIDE_CLEARANCE, TrafficCar } from '../traffic/TrafficCar';
import type { HeightMap } from '../world/HeightMap';

const GRAVITY = 9.81;
/** Metres above the road at which the wheels have lost it */
const IN_THE_AIR = 0.3;
/** Radius of the tightest bend, and of one taken with the handbrake */
const TIGHTEST = 5.4;
const TIGHTEST_SLIDE = 3.9;
/** Turning round with the handbrake: from and until which angle, how fast the car spins, below which speed, and its pace */
const TURN_ROUND = { from: 1.9, until: 0.7, spin: 3.3, below: 12, speed: 2.5 };
/** How fast the car leans with the road, per second */
const LEVELLING = 9;
/** Grip that is left to someone who was just hit */
const STUNNED_GRIP = 5;

const clamp = (v: number, least: number, most: number) => Math.max(least, Math.min(most, v));

/**
 * Keeps a police car on its wheels and drives it to wherever it is told, with no regard for lanes. It gives the
 * body a velocity before every physics step, and finds out from what has become of it that something was hit.
 */
export class Pursuit implements FreeDriver {
  /** Where to steer for */
  public aimX = 0;
  public aimZ = 0;
  /** How fast to go there, in m/s. Below zero: backwards */
  public wanted = 0;
  public topSpeed = 40;
  /** Share of the usual acceleration */
  public eager = 1;
  /** Share of grip and power the driver dares to use */
  public skill = 1;
  /** The side with more room to turn round: 1 is right, -1 left, and 0 either */
  public roomier = 0;
  /** Turning round on the spot, this way */
  private pivot = 0;
  /** Seconds until the driver has pulled himself together */
  public stunned = 0;
  /** Seconds on something slippery */
  public slipping = 0;
  /** What the car has taken so far */
  public battered = 0;
  /** Seconds on its side or its roof */
  public overturned = 0;
  /** Its own velocity. In bullet time the body moves slower than that */
  private vx = 0;
  private vy = 0;
  private vz = 0;
  private spin = 0;
  private sent = { x: 0, y: 0, z: 0, spin: 0 };

  constructor(
    public readonly car: TrafficCar,
    private readonly ground: HeightMap
  ) {
    const { vx, vz, spin } = car.motion;
    this.vx = vx;
    this.vz = vz;
    this.spin = spin;
    this.sent = { x: vx, y: 0, z: vz, spin };
    this.aimX = car.x + car.dirX * 10;
    this.aimZ = car.z + car.dirZ * 10;
    this.wanted = Math.hypot(vx, vz);
  }

  takesBlow(jolt: number): boolean {
    this.battered += Math.max(0, jolt - POLICE.toughnessFrom);
    this.stunned = Math.max(this.stunned, Math.min(1.3, jolt * 0.11));
    return this.battered < POLICE.toughness;
  }

  /** The rear tyres smoke */
  get slides(): boolean {
    return this.pivot !== 0 && this.speed > 2;
  }

  get speed(): number {
    return Math.hypot(this.vx, this.vz);
  }

  get velocity(): { x: number; z: number } {
    return { x: this.vx, z: this.vz };
  }

  /** Where to go, and how fast. */
  go(x: number, z: number, speed: number): void {
    this.aimX = x;
    this.aimZ = z;
    this.wanted = speed;
  }

  /**
   * Call before the physics step.
   * @param pace how fast the town runs compared to the taxi: below 1 in bullet time
   */
  drive(dt: number, pace = 1): void {
    const { car, sent } = this;
    const { body, spec } = car;
    const v = body.linvel();
    const turning = body.angvel().y;
    // What the last step did to it
    this.vx += v.x - sent.x;
    this.vy += v.y - sent.y;
    this.vz += v.z - sent.z;
    this.spin += turning - sent.spin;
    const own = dt * pace;
    this.stunned = Math.max(0, this.stunned - own);
    this.slipping = Math.max(0, this.slipping - own);

    const p = body.translation();
    const ride = spec.h * 0.5 + RIDE_CLEARANCE;
    const road = this.ground.sample(p.x, p.z) + ride;
    const { upright } = car;
    this.overturned = upright ? 0 : this.overturned + own;
    const onRoad = upright && p.y - road < IN_THE_AIR;

    if (car.frozenFor > 0) {
      car.frozenFor = Math.max(0, car.frozenFor - own);
      this.vx = this.vz = this.spin = 0;
    } else if (onRoad) {
      this.roll(own);
    }

    const next = this.ground.sample(p.x + this.vx * own, p.z + this.vz * own) + ride;
    const falling = this.vy - GRAVITY * own;
    // Follows the road, but where that drops away faster than the car can fall, it flies
    this.vy = onRoad && own > 0 ? Math.min(14, Math.max(falling, (next - road) / own + (road - p.y) * 9)) : falling;
    if (p.y < road) this.vy = Math.max(this.vy, (road - p.y) * 9);

    const tilt = this.tilt(p.x, p.z, onRoad);
    sent.x = this.vx * pace;
    sent.y = this.vy * pace;
    sent.z = this.vz * pace;
    sent.spin = this.spin * pace + tilt.y * pace;
    body.setLinvel({ x: sent.x, y: sent.y, z: sent.z }, true);
    if (upright) body.setAngvel({ x: tilt.x * pace, y: sent.spin, z: tilt.z * pace }, true);
    else sent.spin = turning;
  }

  /** Call after it. */
  follow(dt: number): void {
    const { car } = this;
    car.followBody();
    car.speed = this.vx * car.dirX + this.vz * car.dirZ;
    car.updateAnimation(dt);
  }

  /** Throttle, brakes and steering on tyres that only hold so much. */
  private roll(dt: number): void {
    const { dirX, dirZ, x, z } = this.car;
    const grip = POLICE.grip * this.skill;
    const inControl = this.stunned <= 0 && this.slipping <= 0;
    let along = this.vx * dirX + this.vz * dirZ;
    let across = this.vz * dirX - this.vx * dirZ;

    const ahead = (this.aimX - x) * dirX + (this.aimZ - z) * dirZ;
    const right = (this.aimZ - z) * dirX - (this.aimX - x) * dirZ;
    const distance = Math.max(0.5, Math.hypot(ahead, right));
    const backwards = this.wanted < 0;
    const angle = backwards ? Math.atan2(right, -ahead) : Math.atan2(right, ahead);
    if (backwards || !inControl || Math.abs(angle) < TURN_ROUND.until) this.pivot = 0;
    else if (this.pivot === 0 && Math.abs(angle) > TURN_ROUND.from) this.pivot = this.roomier || Math.sign(angle);
    const sharp = Math.abs(angle) > 0.95;
    // The circle through here and there
    const bend = sharp ? Math.sign(angle) / TIGHTEST_SLIDE : (2 * Math.sin(angle)) / Math.max(6, distance);
    const tightest = sharp ? TIGHTEST_SLIDE : TIGHTEST;
    const pace = Math.abs(along);

    let wanted = clamp(this.wanted, -9, this.topSpeed);
    if (!backwards) {
      const comfortable = Math.sqrt(grip / Math.max(0.002, Math.abs(bend)));
      // Brakes in time for the bend, and turns round where there is nothing else for it
      wanted = Math.min(wanted, Math.max(comfortable, sharp ? 7 : 9));
      if (this.pivot !== 0) wanted = Math.min(wanted, TURN_ROUND.speed);
    }

    if (inControl) {
      const push = POLICE.accel * this.skill * this.eager * clamp(1.2 - Math.max(0, along) / this.topSpeed, 0.12, 1);
      const slower = Math.abs(wanted) < pace || wanted * along < 0;
      const most = (slower ? POLICE.brake : push) * dt;
      along += clamp(wanted - along, -most, most);
      const limit = Math.min(Math.max(pace, sharp ? 4 : 0) / tightest, (grip * 1.15) / Math.max(4, pace));
      const side = this.pivot || Math.sign(angle);
      const steered = -Math.sign(along || 1) * clamp(Math.abs(bend) * Math.max(pace, 2), 0, limit) * side;
      const turn = this.pivot !== 0 && pace < TURN_ROUND.below ? -side * TURN_ROUND.spin : steered;
      this.spin += clamp(turn - this.spin, -16 * dt, 16 * dt);
    } else {
      along -= clamp(along, -3 * dt, 3 * dt);
      this.spin -= this.spin * Math.min(1, (this.slipping > 0 ? 0.4 : 2.2) * dt);
    }
    const hold = (this.slipping > 0 ? 1.5 : this.stunned > 0 ? STUNNED_GRIP : sharp ? grip * 0.8 : grip) * dt;
    across -= clamp(across, -hold, hold);

    this.vx = dirX * along - dirZ * across;
    this.vz = dirZ * along + dirX * across;
  }

  /** Turning that brings the car level with the road, or with the horizon while it flies. */
  private tilt(x: number, z: number, onRoad: boolean): { x: number; y: number; z: number } {
    const q = this.car.body.rotation();
    const ux = 2 * (q.x * q.y - q.w * q.z);
    const uy = 1 - 2 * (q.x * q.x + q.z * q.z);
    const uz = 2 * (q.y * q.z + q.w * q.x);
    const n = onRoad ? this.ground.sampleNormal(x, z) : { x: 0, y: 1, z: 0 };
    const k = onRoad ? LEVELLING : 1.5;
    return { x: (uy * n.z - uz * n.y) * k, y: (uz * n.x - ux * n.z) * k, z: (ux * n.y - uy * n.x) * k };
  }

  /** Something slippery under the wheels: the car turns on itself. */
  slip(seconds: number): void {
    if (this.slipping > 0) return;
    this.slipping = seconds;
    const way = Math.random() < 0.5 ? -1 : 1;
    this.spin += way * (2.5 + Math.random() * 2);
  }
}
