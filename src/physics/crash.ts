/** How a body moves, seen from above. */
export interface Motion {
  x: number;
  z: number;
  vx: number;
  vz: number;
  /** Turning around the vertical axis, rad/s */
  spin: number;
  mass: number;
  /** Resistance against that turning, kg m² */
  inertia: number;
}

/** Where two bodies touch, and which way it is from the first one to the second. */
export interface Touch {
  x: number;
  y: number;
  z: number;
  nx: number;
  nz: number;
}

/** What a collision does to the two that are in it, all in m/s. */
export interface Blow {
  /** How fast they run into each other where they touch */
  closing: number;
  /** How fast they slide along each other there */
  sliding: number;
  /** How much the speed of each of them changes: this is what hurts */
  joltA: number;
  joltB: number;
}

/** Rapier averages the two surfaces. A wall has zero restitution. */
export const BOUNCE = 0.08;
/** Body panels can slide past one another and along masonry without locking together. */
export const BODY_FRICTION = 0.12;

/** Resistance of a box against turning around the vertical axis. */
export const yawInertia = (mass: number, width: number, length: number) =>
  (mass * (width * width + length * length)) / 12;

/**
 * How hard two bodies hit each other, from how they moved just before. The physics engine spreads one blow over
 * several steps and its forces also hold up what merely leans on something, so they do not tell.
 * @param b null for something that does not move, like a house
 */
export function measureBlow(a: Motion, b: Motion | null, { x, z, nx, nz }: Touch): Blow {
  const ax = x - a.x;
  const az = z - a.z;
  let vx = a.vx + a.spin * az;
  let vz = a.vz - a.spin * ax;
  const armA = az * nx - ax * nz;
  let give = 1 / a.mass + (armA * armA) / a.inertia;
  if (b) {
    const bx = x - b.x;
    const bz = z - b.z;
    vx -= b.vx + b.spin * bz;
    vz -= b.vz - b.spin * bx;
    const armB = bz * nx - bx * nz;
    give += 1 / b.mass + (armB * armB) / b.inertia;
  }
  const closing = Math.max(0, vx * nx + vz * nz);
  const rebound = b ? BOUNCE : BOUNCE / 2;
  const impulse = ((1 + rebound) * closing) / give;
  return {
    closing,
    sliding: Math.abs(vx * nz - vz * nx),
    joltA: impulse / a.mass,
    joltB: b ? impulse / b.mass : 0,
  };
}

/** From 0 to 1 while `value` goes from `from` to `to`, gently at both ends. */
export function ramp(value: number, from: number, to: number): number {
  const t = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return t * t * (3 - 2 * t);
}

/** The outline of a car as a list of points: a box whose four upright edges are cut off, so that cars glance off. */
export function carHull(halfWidth: number, halfHeight: number, halfLength: number, cut: number): Float32Array {
  const points: number[] = [];
  for (const y of [-halfHeight, halfHeight]) {
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        points.push(sx * (halfWidth - cut), y, sz * halfLength, sx * halfWidth, y, sz * (halfLength - cut * 1.4));
      }
    }
  }
  return new Float32Array(points);
}
