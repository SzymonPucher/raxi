import { CAMERA_RAY_FILTER, CG } from '../physics/collisionGroups';
import { PhysicsWorld } from '../physics/PhysicsWorld';
import type { TrafficCar } from '../traffic/TrafficCar';
import type { HeightMap } from '../world/HeightMap';

/** Something nobody can look through */
export interface Cloud {
  x: number;
  z: number;
  radius: number;
}

interface Spot {
  x: number;
  y: number;
  z: number;
}

/** Height of a driver's eyes and of a bumper above the road */
const EYE = 1.35;
const BUMPER = 0.6;
/** Half the width a police car needs */
const HALF_WIDTH = 1;
/** Metres from which they also see something in the thickest smoke */
const RIGHT_BEHIND = 8;
/** What stands this close to the far end does not hide it: that is the thing itself */
const AT_THE_END = 1.2;

/** What can be seen from a car, and where it could drive. */
export class Eyes {
  /** Kept up to date by whoever makes the smoke */
  clouds: readonly Cloud[] = [];

  constructor(
    private readonly physics: PhysicsWorld,
    private readonly ground: HeightMap
  ) {}

  /** Whether nothing stands between two places. */
  clear(a: Spot, b: Spot, clouds = this.clouds): boolean {
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const dz = b.z - a.z;
    const length = Math.hypot(dx, dy, dz);
    if (length < 0.5) return true;
    for (const { x, z, radius } of clouds) {
      // How close the line of sight passes to the middle of the smoke
      const along = Math.max(0, Math.min(1, ((x - a.x) * dx + (z - a.z) * dz) / (dx * dx + dz * dz || 1)));
      if ((a.x + dx * along - x) ** 2 + (a.z + dz * along - z) ** 2 < radius * radius) return false;
    }
    const way = { x: dx / length, y: dy / length, z: dz / length };
    return !this.physics.castRay(a, way, Math.max(0.1, length - AT_THE_END), CAMERA_RAY_FILTER);
  }

  /**
   * Whether the officers in a car see a place.
   * @param around how far they see to all sides
   * @param ahead how far through the windscreen
   * @param cos of half the angle that they see through it
   */
  sees(car: TrafficCar, to: Spot, around: number, ahead: number, cos: number): boolean {
    const dx = to.x - car.x;
    const dz = to.z - car.z;
    const distance = Math.hypot(dx, dz);
    if (distance > Math.max(ahead, around)) return false;
    if (distance > around && dx * car.dirX + dz * car.dirZ < distance * cos) return false;
    const eye = { x: car.x, y: car.y - car.spec.h * 0.5 + EYE, z: car.z };
    return this.clear(eye, to, distance < RIGHT_BEHIND ? [] : this.clouds);
  }

  /** How many metres a car could drive that way before it hits a wall, at most `length`. */
  freeWay(from: { x: number; z: number }, dirX: number, dirZ: number, length: number): number {
    const here = this.ground.sample(from.x, from.z);
    const there = this.ground.sample(from.x + dirX * length, from.z + dirZ * length);
    const rise = (there - here) / Math.max(1, length);
    const k = 1 / Math.hypot(1, rise);
    const way = { x: dirX * k, y: rise * k, z: dirZ * k };
    let free = length;
    for (const side of [-HALF_WIDTH, HALF_WIDTH]) {
      const origin = { x: from.x - dirZ * side, y: here + BUMPER, z: from.z + dirX * side };
      const hit = this.physics.castRay(origin, way, free, CG.STATIC_WORLD);
      if (hit) free = Math.min(free, hit.toi);
    }
    return free;
  }
}
