import { BALANCE } from '../core/config/balance';

/** Gap in seconds that still belongs to the same bend */
const BREATHER = 0.25;

/** Notices bends that are taken fast and close to the limit of the tires. */
export class CornerWatch {
  private lastX = 0;
  private lastZ = 0;
  private side = 0;
  private held = 0;
  private slack = 0;
  private counted = false;

  /** Forgets the bend the taxi is in, after a crash for example. */
  reset(): void {
    this.held = 0;
    this.slack = 0;
    this.counted = false;
  }

  /** Looks at the taxi's velocity once per step. Returns the speed in km/h once per bend that counts, else null. */
  tick(dt: number, vx: number, vz: number, onGround: boolean): number | null {
    const speed = Math.hypot(vx, vz);
    // Speed times the rate at which the direction turns
    const sideways = dt > 0 && speed > 1 ? (this.lastX * vz - this.lastZ * vx) / (speed * dt) : 0;
    this.lastX = vx;
    this.lastZ = vz;
    const side = Math.sign(sideways);
    const inBend = onGround && speed * 3.6 >= BALANCE.cornerMinKmh && Math.abs(sideways) >= BALANCE.cornerMinAccel;
    if (!inBend || (this.held > 0 && side !== this.side)) {
      this.slack += dt;
      if (this.slack > BREATHER) this.reset();
      return null;
    }
    this.side = side;
    this.slack = 0;
    this.held += dt;
    if (this.counted || this.held < BALANCE.cornerMinSeconds) return null;
    this.counted = true;
    return speed * 3.6;
  }
}
