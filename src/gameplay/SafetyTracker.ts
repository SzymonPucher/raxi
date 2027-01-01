import { BALANCE } from '../core/config/balance';

/**
 * Safety penalties tracker (§9.5).
 * Only collisions (traffic, walls, pedestrians) reduce safety score;
 * accident penalties are scaled by (1 + 1.5 * strictness) for strict passengers.
 */
export class SafetyTracker {
  public farePenalties = 0;
  public fareAccidents = 0;
  public totalAccidents = 0;
  private collisionCooldown = 0;

  resetShift(): void {
    this.farePenalties = 0;
    this.fareAccidents = 0;
    this.totalAccidents = 0;
    this.collisionCooldown = 0;
  }

  resetFare(): void {
    this.farePenalties = 0;
    this.fareAccidents = 0;
  }

  tick(dt: number): void {
    if (this.collisionCooldown > 0) {
      this.collisionCooldown = Math.max(0, this.collisionCooldown - dt);
    }
  }

  getAccidentStrictnessMult(ruleStrictness: number): number {
    return 1 + BALANCE.strictAccidentMultSlope * Math.max(0, ruleStrictness);
  }

  /** 0 for the gentlest crash that counts, 1 for the hardest. `jolt` is by how many m/s it changes the taxi's speed. */
  private hardness(jolt: number): number {
    const { crashMinJolt: from, crashMaxJolt: to } = BALANCE;
    return Math.max(0, Math.min(1, (jolt - from) / (to - from)));
  }

  recordTrafficHit(
    jolt: number,
    ruleStrictness: number,
    bulldozerOwned: boolean
  ): { penalty: number; carDamage: number } | null {
    if (this.collisionCooldown > 0) return null;
    this.collisionCooldown = 0.45;
    const norm = this.hardness(jolt);
    let basePen = BALANCE.safetyTrafficHitBase + norm * (BALANCE.safetyTrafficHitMax - BALANCE.safetyTrafficHitBase);
    if (bulldozerOwned) basePen *= 0.5; // Bulldozer Bumper #14
    const penalty = basePen * this.getAccidentStrictnessMult(ruleStrictness);
    const carDamage = BALANCE.damageTrafficMin + norm * (BALANCE.damageTrafficMax - BALANCE.damageTrafficMin);
    this.farePenalties += penalty;
    this.fareAccidents += 1;
    this.totalAccidents += 1;
    return { penalty, carDamage };
  }

  recordWallHit(jolt: number, ruleStrictness: number): { penalty: number; carDamage: number } | null {
    if (this.collisionCooldown > 0) return null;
    this.collisionCooldown = 0.45;
    const norm = this.hardness(jolt);
    const basePen = BALANCE.safetyWallHitMin + norm * (BALANCE.safetyWallHitMax - BALANCE.safetyWallHitMin);
    const penalty = basePen * this.getAccidentStrictnessMult(ruleStrictness);
    const carDamage = BALANCE.damageWallMin + norm * (BALANCE.damageWallMax - BALANCE.damageWallMin);
    this.farePenalties += penalty;
    this.fareAccidents += 1;
    this.totalAccidents += 1;
    return { penalty, carDamage };
  }

  recordPedestrianHit(ruleStrictness: number): number {
    const penalty = BALANCE.safetyPedestrianHit * this.getAccidentStrictnessMult(ruleStrictness);
    this.farePenalties += penalty;
    this.fareAccidents += 1;
    this.totalAccidents += 1;
    return penalty;
  }
}
