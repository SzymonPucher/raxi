import * as THREE from 'three';
import { Collision, Scrape } from '../traffic/Crashes';
import { TrafficCar } from '../traffic/TrafficCar';
import { EffectsManager } from './EffectsManager';
import { PowerFx } from './PowerFx';

const TAXI_YELLOW = 0xffc400;
const PLASTIC = 0x23272c;
const GLASS = [0xd8f1f6, 0xb7dbe4];
const PLASTER = 0xb9aea0;
const WHEELS = 6;
const WHEEL_LIFE = 7;
/** Wrecks that smoke at the same time, the nearest ones first */
const SMOKING = 4;

interface LooseWheel {
  mesh: THREE.Mesh;
  radius: number;
  age: number;
  velocity: THREE.Vector3;
  heading: number;
  roll: number;
  lean: number;
}

const spread = (width: number) => (Math.random() - 0.5) * width;

/** Sparks, glass, bent metal, lost wheels and smoke: what a collision leaves behind. */
export class CrashFx {
  public readonly group = new THREE.Group();
  /** Share of the full number of particles, for slower graphics settings */
  public amount = 1;
  private readonly wheels: LooseWheel[] = [];
  private smokeTimer = 0;
  private sparkTimer = 0;

  constructor(
    private readonly effects: EffectsManager,
    private readonly fx: PowerFx,
    private readonly groundAt: (x: number, z: number) => number
  ) {}

  collision(hit: Collision): void {
    const { x, y, z, nx, nz, car } = hit;
    const strength = Math.min(1, (car?.isCyclist ? hit.joltA : Math.max(hit.joltA, hit.joltB)) / 16);
    // What breaks off flies on the way the faster one was going
    const vx = hit.vx * 0.55;
    const vz = hit.vz * 0.55;
    const { glow, debris } = this.fx;
    const many = (least: number, most: number) => Math.round((least + (most - least) * strength) * this.amount);

    glow.spawn(x, y, z, vx, 0, vz, { life: 0.13, size: 1 + 3.2 * strength, endSize: 0.5, color: 0xfff1c9, alpha: 0.75 });
    for (let i = many(7, 34); i > 0; i--) {
      // Mostly out to both sides, along the gap between the two
      const out = spread(2) * (5 + 9 * strength);
      const back = -Math.random() * 4;
      glow.spawn(x, y + spread(0.5), z, vx - nz * out + nx * back, 1 + Math.random() * (3 + 5 * strength), vz + nx * out + nz * back, {
        life: 0.3 + Math.random() * 0.45,
        size: 0.35 + Math.random() * 0.35,
        color: 0xfff4cf,
        endColor: 0xff6a00,
        gravity: 15,
        drag: 0.8,
        stretch: 5,
      });
    }

    const shower = (count: number, colors: readonly number[], size: number, life: number, up: number) => {
      for (let i = 0; i < count; i++) {
        const out = spread(7 + 7 * strength);
        debris.spawn(x + spread(0.9), y + spread(0.5), z + spread(0.9), vx * (0.6 + Math.random() * 0.8) - nz * out, up * (0.4 + Math.random()), vz * (0.6 + Math.random() * 0.8) + nx * out, {
          color: colors[i % colors.length],
          size: size * (0.6 + Math.random() * 0.8),
          life,
        });
      }
    };
    const paints = [hit.by ? hit.by.color : TAXI_YELLOW, car ? car.color : PLASTER, PLASTIC];
    if (strength > 0.2) shower(many(3, 20), GLASS, 0.075, 2, 4);
    if (strength > 0.3) shower(many(1, 9), paints, 0.3, 2.6, 5);

    for (let i = many(1, 6); i > 0; i--) {
      this.effects.puff(x + spread(1), y - 0.1, z + spread(1), vx * 0.4 + spread(3), 0.7 + Math.random(), vz * 0.4 + spread(3), {
        life: 0.7 + Math.random() * 0.5,
        from: 0.7,
        to: 2 + 1.8 * strength,
        color: car ? 0xaeb2b5 : 0xcfc6b8,
        rise: 0.5,
        opacity: 0.5,
      });
    }

    if (!car) return;
    if (strength > 0.45) car.smokeFor = Math.max(car.smokeFor, 2 + 7 * strength);
    if (hit.show > 0.5) this.throwWheel(car, hit);
  }

  /** Call for every step in which the taxi slides along something. */
  scrape({ x, y, z, pace, kind }: Scrape, vx: number, vz: number, dt: number): void {
    this.sparkTimer -= dt;
    if (this.sparkTimer > 0) return;
    this.sparkTimer = 0.028 / this.amount;
    for (let i = 0; i < 2; i++) {
      this.fx.glow.spawn(x + spread(0.3), y + spread(0.5), z + spread(0.3), vx * 0.35 + spread(3), 1 + Math.random() * 3, vz * 0.35 + spread(3), {
        life: 0.25 + Math.random() * 0.3,
        size: 0.22 + Math.min(0.25, pace * 0.008),
        color: 0xfff0bd,
        endColor: 0xff7a1a,
        gravity: 13,
        stretch: 5,
      });
    }
    if (kind === 'wall' && Math.random() < 0.3) {
      this.effects.puff(x, y, z, spread(1.5), 0.5, spread(1.5), { life: 0.6, from: 0.3, to: 1.3, color: 0xcfc6b8, opacity: 0.4 });
    }
  }

  private throwWheel(car: TrafficCar, { x, y, z, nx, nz, vx, vz }: Collision): void {
    const wheel = car.loseWheel(x, y, z);
    if (!wheel) return;
    let loose = this.wheels.length < WHEELS ? null : this.wheels.reduce((a, b) => (b.age > a.age ? b : a));
    if (!loose) {
      loose = { mesh: new THREE.Mesh(), radius: 0, age: 0, velocity: new THREE.Vector3(), heading: 0, roll: 0, lean: 0 };
      loose.mesh.castShadow = true;
      loose.mesh.rotation.order = 'YZX';
      this.wheels.push(loose);
      this.group.add(loose.mesh);
    }
    const side = Math.random() < 0.5 ? -1 : 1;
    loose.mesh.geometry = wheel.geometry;
    loose.mesh.material = wheel.material;
    loose.mesh.position.copy(wheel.at);
    loose.mesh.visible = true;
    loose.radius = wheel.radius;
    loose.age = 0;
    loose.velocity.set(vx * 0.8 + nx * 3 - nz * side * 5, 5 + Math.random() * 3, vz * 0.8 + nz * 3 + nx * side * 5);
    loose.heading = Math.atan2(-loose.velocity.x, -loose.velocity.z);
    loose.lean = 0;
  }

  private rollWheels(dt: number): void {
    for (const wheel of this.wheels) {
      if (!wheel.mesh.visible) continue;
      wheel.age += dt;
      const { position, rotation } = wheel.mesh;
      const { velocity: v } = wheel;
      v.y -= 14 * dt;
      position.addScaledVector(v, dt);
      const pace = Math.hypot(v.x, v.z);
      // Upright as long as it rolls, then it falls over on its side
      const falls = pace < 2.5 || wheel.age > WHEEL_LIFE * 0.6 ? 1 : 0;
      wheel.lean += (falls * Math.PI * 0.5 - wheel.lean) * (1 - Math.exp(-4 * dt));
      const floor = this.groundAt(position.x, position.z) + 0.05 + Math.max(0.11, wheel.radius * Math.cos(wheel.lean));
      if (position.y < floor) {
        position.y = floor;
        v.y = v.y < -1.5 ? -v.y * 0.5 : 0;
        const slow = Math.exp(-(0.35 + falls * 3) * dt);
        v.x *= slow;
        v.z *= slow;
      }
      wheel.roll -= (pace / wheel.radius) * dt;
      rotation.set(wheel.roll, wheel.heading, wheel.lean);
      const left = WHEEL_LIFE - wheel.age;
      wheel.mesh.scale.setScalar(Math.min(1, Math.max(0.01, left * 3)));
      if (left <= 0) wheel.mesh.visible = false;
    }
  }

  private smoke(dt: number, cars: readonly TrafficCar[], x: number, z: number): void {
    for (const car of cars) if (car.smokeFor > 0) car.smokeFor -= dt;
    this.smokeTimer -= dt;
    if (this.smokeTimer > 0) return;
    this.smokeTimer = 0.14 / this.amount;
    const away = (car: TrafficCar) => (car.x - x) ** 2 + (car.z - z) ** 2;
    const smoking = cars.filter((car) => car.active && car.knocked && !car.crushed && car.smokeFor > 0 && away(car) < 90 * 90);
    if (smoking.length > SMOKING) smoking.sort((a, b) => away(a) - away(b)).length = SMOKING;
    for (const car of smoking) {
      const bonnet = car.spec.l * 0.36;
      this.effects.puff(car.x + car.dirX * bonnet + spread(0.5), car.y + 0.3, car.z + car.dirZ * bonnet + spread(0.5), spread(0.6), 1.3 + Math.random(), spread(0.6), {
        life: 1.3,
        from: 0.5,
        to: 2.3,
        color: car.smokeFor > 4 ? 0x3a3a3c : 0x8b9095,
        rise: 0.5,
        opacity: 0.55,
      });
    }
  }

  update(dt: number, cars: readonly TrafficCar[], x: number, z: number): void {
    this.rollWheels(dt);
    this.smoke(dt, cars, x, z);
  }

  clear(): void {
    for (const wheel of this.wheels) wheel.mesh.visible = false;
  }
}
