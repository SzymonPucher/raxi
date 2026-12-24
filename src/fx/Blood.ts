import * as THREE from 'three';
import { Rng } from '../core/Rng';
import { PARTS, PART_NUMBERS } from '../people/Ragdoll';
import type { Blow, Casualty } from '../traffic/Casualties';
import type { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { ROAD_SURFACE_LIFT } from '../vehicle/VehicleModels';
import type { HeightMap } from '../world/HeightMap';
import { BloodDecals, Stain } from './BloodDecals';
import { BloodDrops } from './BloodDrops';
import type { BloodShape } from './bloodShapes';
import { TaxiStains } from './TaxiStains';

/** Stains lie just above the paving, which itself is drawn a little above the physics ground. */
const STAIN_LIFT = ROAD_SURFACE_LIFT + 0.02;
/** The middle of the taxi's body is this far above the road. */
const RIDE_HEIGHT = 0.6616;
/** A pool has spread to two thirds after this many seconds. */
const POOL_SECONDS = 5;
/** A drag mark longer than this many metres, or one that bends, goes on as another one. */
const STROKE = 2.4;
const STROKE_BEND = Math.cos(0.3);
/** One turn of a wheel, in as many pieces as can be wet or dry by themselves. */
const SECTORS = 8;
const WHEEL_TURN = 2 * Math.PI * 0.36;
const TRUNK = ['pelvis', 'chest', 'head'].map((name) => PARTS.indexOf(name as (typeof PARTS)[number]));

/** Something wet on the road that a tyre can pick up. */
interface Puddle {
  x: number;
  z: number;
  radius: number;
  wet: number;
}

interface Pool {
  stain: number;
  x: number;
  z: number;
  age: number;
  /** How far it will spread. */
  size: number;
  pick: number;
  along: THREE.Vector3;
  puddle: Puddle;
}

/** What Blood remembers about somebody. */
interface Trail {
  pool: Pool | null;
  still: number;
  drip: number;
  /** What each part is drawing on the road as it slides, and on the taxi. */
  dragged: Stroke[];
  wiped: Stroke[];
}

/** A mark that is still getting longer. On the road seen from above, on the taxi seen from the taxi. */
interface Stroke {
  on: boolean;
  /** Where it began. */
  x: number;
  z: number;
  /** Where the part is now. */
  toX: number;
  toZ: number;
  /** How far the part has slid in all. A body wipes itself dry. */
  slid: number;
  stain: number;
  pick: number;
}

const local = new THREE.Vector3();
const speed = new THREE.Vector3();
const place = new THREE.Vector3();
const along = new THREE.Vector3();
const up = new THREE.Vector3();
const turn = new THREE.Quaternion();

/** Everything red: spray, stains and pools, tyre prints, and marks on the taxi. */
export class Blood {
  readonly group = new THREE.Group();
  readonly stains = new TaxiStains();
  private readonly decals = new BloodDecals();
  private readonly drops = new BloodDrops();
  private readonly rng = new Rng('spray');
  private readonly puddles: Puddle[] = [];
  private readonly pools = new Set<Pool>();
  private readonly trails = new Map<Casualty, Trail>();
  /** How wet each piece of each tyre is, and where the tyre was before. */
  private readonly tyres = Array.from({ length: 4 }, () => ({ wet: new Float32Array(SECTORS), rolled: 0, x: 0, z: 0, on: false }));

  private ground: Pick<HeightMap, 'sample' | 'sampleNormal'> = {
    sample: () => 0,
    sampleNormal: () => ({ x: 0, y: 1, z: 0 }),
  };

  constructor() {
    this.group.name = 'Gore';
    this.group.add(this.decals.mesh, this.drops.group);
  }

  /** Starts over on the ground of another map. */
  moveTo(ground: Pick<HeightMap, 'sample' | 'sampleNormal'>): void {
    this.ground = ground;
    this.clear();
  }

  clear(): void {
    this.decals.clear();
    this.drops.clear();
    this.stains.wash();
    this.puddles.length = 0;
    this.pools.clear();
    this.trails.clear();
    for (const tyre of this.tyres) {
      tyre.wet.fill(0);
      tyre.on = false;
    }
  }

  /** What a blow looks like. Light ones do not draw blood. */
  strike(blow: Blow, vehicle: ArcadeVehicle): void {
    const { by, at, velocity, casualty } = blow;
    const hard = THREE.MathUtils.clamp((blow.force - 4) / 18, 0, 1.3) * (0.4 + 0.6 * casualty.blood);
    if (hard <= 0.01) return;
    const { rng } = this;
    const pace = Math.hypot(velocity.x, velocity.z);
    if (blow.tore) {
      this.spray(at, velocity, 90, 0.8, 5);
      this.fling(at, velocity, 1);
    }
    if (by === 'wheel') {
      this.squirt(at, vehicle, hard);
      this.stain('splat', at.x, at.z, rng.range(0.55, 0.8) + hard * 0.35, 0.6 + hard * 0.25, 0.95);
      this.addPuddle(at.x, at.z, 0.35, 1);
      return;
    }
    if (by === 'ground') {
      this.spray(at, velocity, Math.round(6 + hard * 34), 0.35, 1.2 + hard * 2.5);
      this.stain('splat', at.x, at.z, 0.3 + hard * 0.75, 0.45 + hard * 0.35, 0.92);
      if (pace > 4) this.fling(at, velocity, hard);
      this.addPuddle(at.x, at.z, 0.15 + hard * 0.25, 0.7);
      return;
    }
    this.spray(at, velocity, Math.round(16 + hard * 110), 0.75, 1.5 + hard * 4.5);
    const puffs = Math.round(1 + hard * 6);
    for (let i = 0; i < puffs; i++) {
      speed.copy(velocity).multiplyScalar(rng.range(0.4, 0.9));
      speed.x += rng.range(-1, 1) * (1 + hard * 3);
      speed.y += rng.range(0, 1 + hard * 2);
      speed.z += rng.range(-1, 1) * (1 + hard * 3);
      this.drops.puff(at, speed, 0.12, 0.45 + hard * rng.range(0.4, 0.9), 0.32 + hard * 0.3, rng.range(0.25, 0.5));
    }
    if (by === 'taxi') {
      const size = 0.22 + hard * rng.range(0.3, 0.6);
      this.stains.mark(this.onTaxi(at, vehicle), 'splat', size, size * rng.range(1, 1.5), rng.range(-0.6, 0.6), 0.5 + hard * 0.3);
    } else if (blow.normal) {
      this.decals.add({
        shape: 'splat',
        x: at.x + blow.normal.x * 0.02,
        y: at.y + blow.normal.y * 0.02 + ROAD_SURFACE_LIFT,
        z: at.z + blow.normal.z * 0.02,
        normal: blow.normal,
        along: Math.abs(blow.normal.y) > 0.9 ? along.set(0, 0, 1) : along.set(0, 1, 0),
        width: 0.5 + hard * 0.8,
        length: 0.5 + hard * 0.9,
        amount: 0.5 + hard * 0.3,
        opacity: 0.95,
      });
    }
  }

  /** Someone slides over the taxi and wipes themselves off on it. */
  private wipe(casualty: Casualty, trail: Trail, vehicle: ArcadeVehicle): void {
    const { limp, bleeding } = casualty;
    const { currPosition } = vehicle;
    if (vehicle.isGhost || Math.hypot(limp.now[0] - currPosition.x, limp.now[2] - currPosition.z) > 3.6) return;
    for (const part of TRUNK) {
      const { core } = limp.figure.parts[part];
      const stroke = trail.wiped[part];
      limp.toWorld(part, place.lerpVectors(core.from, core.to, 0.5), speed);
      const at = this.onTaxi(speed, vehicle);
      const gap = at.y - roofline(at.z);
      if (Math.abs(at.x) > 0.95 || Math.abs(at.z) > 2.45 || gap > core.radius * limp.scale + 0.12 || at.y < 0.6) {
        stroke.on = false;
        continue;
      }
      if (!stroke.on) {
        Object.assign(stroke, { x: at.x, z: at.z, on: true });
        continue;
      }
      const dx = at.x - stroke.x;
      const dz = at.z - stroke.z;
      const length = Math.hypot(dx, dz);
      if (length < 0.2) continue;
      stroke.slid += length;
      const left = Math.max(0, 1 - stroke.slid / (1.5 + bleeding * 4));
      if (left > 0 && length < 1.5) {
        const z = stroke.z + dz / 2;
        at.set(stroke.x + dx / 2, roofline(z), z);
        // Longer than the way, because the ends are ragged
        this.stains.mark(at, 'smear', core.radius * 2.4, length * 1.7, Math.atan2(dx, dz), 0.42 + bleeding * 0.25 * left);
      }
      stroke.x += dx;
      stroke.z += dz;
    }
  }

  private onTaxi(at: THREE.Vector3, vehicle: ArcadeVehicle): THREE.Vector3 {
    turn.copy(vehicle.currQuaternion).invert();
    local.copy(at).sub(vehicle.currPosition).applyQuaternion(turn);
    local.y += RIDE_HEIGHT - vehicle.bodyLift;
    return local;
  }

  private spray(at: THREE.Vector3, velocity: THREE.Vector3, count: number, carry: number, burst: number): void {
    const { rng } = this;
    for (let i = 0; i < count; i++) {
      const share = carry * rng.range(0.25, 1.35);
      const angle = rng.range(0, Math.PI * 2);
      const out = burst * Math.sqrt(rng.next());
      speed.set(
        velocity.x * share + Math.cos(angle) * out,
        Math.max(0, velocity.y) * share + rng.range(0.1, 1) * burst * 0.6,
        velocity.z * share + Math.sin(angle) * out
      );
      place.set(at.x + rng.range(-0.08, 0.08), at.y + rng.range(-0.05, 0.12), at.z + rng.range(-0.08, 0.08));
      const radius = rng.chance(0.1) ? rng.range(0.008, 0.015) : rng.range(0.003, 0.008);
      this.drops.add(place, speed, radius, 0.009 / radius + 0.3);
    }
  }

  /** From under a tyre it goes out to both sides, low above the road. */
  private squirt(at: THREE.Vector3, vehicle: ArcadeVehicle, hard: number): void {
    const { rng } = this;
    const { rightDir, forwardDir } = vehicle;
    const count = Math.round(16 + hard * 40);
    for (let i = 0; i < count; i++) {
      const out = rng.range(0.8, 3 + hard * 4) * (i % 2 ? 1 : -1);
      const on = rng.range(-1, 0.6) * (1 + hard * 3);
      speed.set(
        rightDir.x * out + forwardDir.x * on,
        rng.range(0.3, 1.4 + hard * 1.4),
        rightDir.z * out + forwardDir.z * on
      );
      place.copy(at);
      this.drops.add(place, speed, rng.range(0.004, 0.012), 1.2);
    }
  }

  /** Drops that were thrown off a body in motion land in a row ahead of it. */
  private fling(at: THREE.Vector3, velocity: THREE.Vector3, hard: number): void {
    const { rng } = this;
    const pace = Math.hypot(velocity.x, velocity.z);
    const length = Math.min(3.2, 0.7 + pace * 0.13 + hard * 0.5);
    const ahead = length * 0.5 + 0.1;
    along.set(velocity.x / pace, 0, velocity.z / pace);
    this.lay('streak', at.x + along.x * ahead, at.z + along.z * ahead, along, 0.45 + hard * 0.5, length, rng.range(0.5, 0.62) + hard * 0.1, 0.9);
  }

  private stain(shape: 'splat' | 'drops', x: number, z: number, size: number, amount: number, opacity: number): void {
    const angle = this.rng.range(0, Math.PI * 2);
    this.lay(shape, x, z, along.set(Math.cos(angle), 0, Math.sin(angle)), size, size * this.rng.range(0.85, 1.2), amount, opacity);
  }

  /** A stain that lies on the road. */
  private onRoad(
    shape: BloodShape,
    x: number,
    z: number,
    direction: THREE.Vector3,
    width: number,
    length: number,
    amount: number,
    opacity: number
  ): Stain {
    const { x: nx, y: ny, z: nz } = this.ground.sampleNormal(x, z);
    return {
      shape,
      x,
      y: this.ground.sample(x, z) + STAIN_LIFT,
      z,
      normal: up.set(nx, ny, nz),
      along: direction,
      width,
      length,
      amount: Math.min(1, amount),
      opacity,
    };
  }

  private lay(...stain: Parameters<Blood['onRoad']>): void {
    this.decals.add(this.onRoad(...stain));
  }

  private addPuddle(x: number, z: number, radius: number, wet: number): Puddle {
    const puddle = { x, z, radius, wet };
    this.puddles.push(puddle);
    if (this.puddles.length > 70) this.puddles.shift();
    return puddle;
  }

  /** Moves everything on by one physics step. */
  update(dt: number, vehicle: ArcadeVehicle, casualties: readonly Casualty[]): void {
    this.drops.update(dt, (at, velocity, radius) => this.land(at, velocity, radius, vehicle));
    for (const casualty of this.trails.keys()) {
      if (!casualties.includes(casualty)) this.trails.delete(casualty);
    }
    for (const casualty of casualties) {
      if (casualty.bleeding <= 0) continue;
      let trail = this.trails.get(casualty);
      if (!trail) {
        const strokes = () =>
          PARTS.map((): Stroke => ({ on: false, x: 0, z: 0, toX: 0, toZ: 0, slid: 0, stain: -1, pick: 0 }));
        this.trails.set(casualty, (trail = { pool: null, still: 0, drip: 0, dragged: strokes(), wiped: strokes() }));
      }
      this.bleed(casualty, trail, dt);
      if (casualty.doll) this.wipe(casualty, trail, vehicle);
    }
    for (const pool of this.pools) {
      pool.age += dt;
      this.growPool(pool);
      if (pool.age > POOL_SECONDS * 4) this.pools.delete(pool);
    }
    for (const puddle of this.puddles) puddle.wet *= 1 - dt * 0.012;
    this.rollTyres(vehicle);
  }

  /** Whether a drop has landed on the road or on the taxi; it leaves its mark there. */
  private land(at: THREE.Vector3, velocity: THREE.Vector3, radius: number, vehicle: ArcadeVehicle): boolean {
    const { rng } = this;
    const floor = this.ground.sample(at.x, at.z) + ROAD_SURFACE_LIFT;
    if (at.y <= floor) {
      if (radius > 0.0055 && rng.chance(0.45)) {
        const pace = Math.hypot(velocity.x, velocity.z);
        const size = radius * rng.range(19, 36);
        if (pace > 3.5) {
          along.set(velocity.x / pace, 0, velocity.z / pace);
          this.lay('streak', at.x, at.z, along, size * 1.1, size * (1.2 + pace * 0.12), 0.5, 0.9);
        } else this.stain('drops', at.x, at.z, size, 0.5, 0.9);
      }
      return true;
    }
    const { currPosition } = vehicle;
    if (vehicle.isGhost || Math.abs(at.x - currPosition.x) > 2.6 || Math.abs(at.z - currPosition.z) > 2.6) return false;
    this.onTaxi(at, vehicle);
    if (Math.abs(local.x) > 0.9 || Math.abs(local.z) > 2.4 || local.y < 0 || local.y > roofline(local.z)) return false;
    const size = radius * rng.range(10, 19);
    this.stains.mark(local, 'drops', size, size * 1.3, rng.range(-0.3, 0.3), 0.55);
    return true;
  }

  /** What runs out of a body: drops while it flies, a trail while it slides, a pool once it lies. */
  private bleed(casualty: Casualty, trail: Trail, dt: number): void {
    const { rng } = this;
    const { limp, bleeding } = casualty;
    const { now, scale } = limp;
    const moving = casualty.doll !== null;
    const pace = casualty.pace;

    if (moving && pace > 2.5 && casualty.age < 4) {
      trail.drip += dt * bleeding * 46;
      while (trail.drip > 1) {
        trail.drip--;
        const wound = casualty.wounds.length ? rng.pick(casualty.wounds) : null;
        if (!wound) break;
        limp.toWorld(wound.part, wound.at, place);
        const s = casualty.speeds;
        speed.set(
          s[wound.part * 3] * 0.85 + rng.range(-0.7, 0.7),
          s[wound.part * 3 + 1] * 0.7 + rng.range(-0.3, 0.8),
          s[wound.part * 3 + 2] * 0.85 + rng.range(-0.7, 0.7)
        );
        this.drops.add(place, speed, rng.range(0.005, 0.011), 0.9);
      }
    }

    if (moving) this.drag(casualty, trail);

    const o = PARTS.indexOf('chest') * PART_NUMBERS;
    const low = now[o + 1] - this.ground.sample(now[o], now[o + 2]) < 0.45 * scale;
    trail.still = pace < 0.7 && low ? trail.still + dt : 0;
    if (pace > 1.4) trail.pool = null;
    if (!trail.pool && trail.still > 0.25) trail.pool = this.startPool(casualty);
    if (trail.pool) trail.pool.size = Math.max(trail.pool.size, poolSize(casualty));
  }

  /** Every wounded part that slides over the road draws a line on it. */
  private drag(casualty: Casualty, trail: Trail): void {
    const { limp, wounds, bleeding, speeds } = casualty;
    trail.dragged.forEach((stroke, part) => {
      const { core } = limp.figure.parts[part];
      const radius = core.radius * limp.scale;
      if (!TRUNK.includes(part) && !wounds.some((wound) => wound.part === part)) return;
      // The middle of the part rather than the joint it hangs on
      limp.toWorld(part, place.lerpVectors(core.from, core.to, 0.5), local);
      if (local.y - this.ground.sample(local.x, local.z) > radius + 0.05) {
        stroke.on = false;
        return;
      }
      if (!stroke.on) {
        Object.assign(stroke, { on: true, x: local.x, z: local.z, toX: local.x, toZ: local.z, stain: -1 });
        return;
      }
      const step = Math.hypot(local.x - stroke.toX, local.z - stroke.toZ);
      const vx = speeds[part * 3];
      const vz = speeds[part * 3 + 2];
      const pace = Math.hypot(vx, vz);
      const length = Math.hypot(local.x - stroke.x, local.z - stroke.z);
      const bent =
        length > 0.3 && pace > 0.5 && ((local.x - stroke.x) * vx + (local.z - stroke.z) * vz) / (length * pace) < STROKE_BEND;
      if (length > STROKE || bent) {
        // The next one starts a little before the end of this one, whose end is ragged
        const back = Math.min(0.3, length * 0.4) / length;
        const x = local.x + (stroke.x - local.x) * back;
        const z = local.z + (stroke.z - local.z) * back;
        Object.assign(stroke, { x, z, stain: -1 });
      }
      stroke.toX = local.x;
      stroke.toZ = local.z;
      stroke.slid += step;
      const left = 1 - stroke.slid / (3 + bleeding * 9);
      const dx = local.x - stroke.x;
      const dz = local.z - stroke.z;
      const drawn = Math.hypot(dx, dz);
      if (drawn < 0.16 || left <= 0) return;
      const stain = this.onRoad(
        'smear',
        stroke.x + dx / 2,
        stroke.z + dz / 2,
        along.set(dx / drawn, 0, dz / drawn),
        radius * 2.6,
        drawn * 1.15 + 0.1,
        (0.5 + bleeding * 0.24) * (0.6 + left * 0.4),
        0.42 + left * 0.42
      );
      if (stroke.stain < 0) {
        stroke.pick = this.rng.int(0, 99);
        stroke.stain = this.decals.add(stain);
      }
      this.decals.change(stroke.stain, stain, stroke.pick);
    });
  }

  private startPool(casualty: Casualty): Pool | null {
    const { limp } = casualty;
    // Under the wound that bleeds most of those near the ground
    let best: THREE.Vector3 | null = null;
    let most = 0;
    for (const wound of casualty.wounds) {
      limp.toWorld(wound.part, wound.at, place);
      const inTrunk = TRUNK.includes(wound.part) ? 2 : 1;
      if (wound.radius * inTrunk <= most) continue;
      most = wound.radius * inTrunk;
      best = place.clone();
    }
    if (!best) return null;
    const angle = this.rng.range(0, Math.PI * 2);
    const pool: Pool = {
      stain: -1,
      x: best.x,
      z: best.z,
      age: 0,
      size: poolSize(casualty),
      pick: this.rng.int(0, 99),
      along: new THREE.Vector3(Math.cos(angle), 0, Math.sin(angle)),
      puddle: this.addPuddle(best.x, best.z, 0.05, 1),
    };
    this.pools.add(pool);
    this.growPool(pool);
    return pool;
  }

  private growPool(pool: Pool): void {
    const full = Math.sqrt(1 - Math.exp(-pool.age / POOL_SECONDS));
    const width = pool.size * 2.6;
    const stain = this.onRoad('pool', pool.x, pool.z, pool.along, width, width, 0.12 + 0.68 * full, 0.97);
    if (pool.stain < 0) pool.stain = this.decals.add(stain);
    this.decals.change(pool.stain, stain, pool.pick);
    pool.puddle.radius = pool.size * (0.2 + 0.75 * full);
    pool.puddle.wet = 1;
  }

  /** Tyres pick up what they roll through and print it on the road, once per turn and weaker each time. */
  private rollTyres(vehicle: ArcadeVehicle): void {
    vehicle.wheels.forEach((wheel, i) => {
      const tyre = this.tyres[i];
      const { x, z, halfWidth } = vehicle.tyrePrint(wheel);
      if (!wheel.grounded || vehicle.isGhost) {
        tyre.on = false;
        return;
      }
      const dx = x - tyre.x;
      const dz = z - tyre.z;
      const length = Math.hypot(dx, dz);
      if (!tyre.on || length > 4) {
        Object.assign(tyre, { x, z, on: true });
        return;
      }
      const piece = WHEEL_TURN / SECTORS;
      if (length < piece) return;
      const pieces = Math.floor(length / piece);
      along.set(dx / length, 0, dz / length);
      for (let k = 0; k < pieces; k++) {
        const px = tyre.x + along.x * piece * (k + 0.5);
        const pz = tyre.z + along.z * piece * (k + 0.5);
        const sector = (tyre.rolled + k) % SECTORS;
        for (const puddle of this.puddles) {
          if (Math.hypot(puddle.x - px, puddle.z - pz) < puddle.radius + halfWidth + 0.03) {
            tyre.wet[sector] = Math.max(tyre.wet[sector], puddle.wet);
          }
        }
        const wet = tyre.wet[sector];
        if (wet > 0.06) {
          this.lay('tread', px, pz, along.clone(), halfWidth * 2.33, piece * 1.02, 0.42 + wet * 0.3, Math.min(0.9, wet * 0.95));
          tyre.wet[sector] = wet * 0.68;
        }
      }
      tyre.rolled += pieces;
      tyre.x += along.x * piece * pieces;
      tyre.z += along.z * piece * pieces;
    });
  }
}

/** How far the pool under somebody spreads, in metres. */
const poolSize = ({ bleeding, limp }: Casualty) => (0.35 + bleeding * 0.65) * limp.scale;

/** Height of the taxi's body above the road at a place along it. */
function roofline(z: number): number {
  if (z < -2.2) return 0.8;
  if (z < -0.7) return 0.86 + (z + 2.2) * 0.12;
  if (z < 0) return 1.05 + (z + 0.7) * 0.52;
  if (z < 1.3) return 1.44;
  return Math.max(1.06, 1.44 - (z - 1.3) * 0.45);
}
