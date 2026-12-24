import * as THREE from 'three';
import { CG } from '../../physics/collisionGroups';
import { PhysicsWorld, RAPIER } from '../../physics/PhysicsWorld';
import { ArcadeVehicle } from '../../vehicle/ArcadeVehicle';
import { buildPowerModel } from '../../vehicle/PowerModels';
import { ROAD_SURFACE_LIFT } from '../../vehicle/VehicleModels';
import { HeightMap } from '../../world/HeightMap';

export const RAMP_LENGTH = 6.5;
export const RAMP_RISE = 1.5;
const RAMP_WIDTH = 3.8;
const THICKNESS = 0.3;
const LIFETIME = 8;
const SLOPE = Math.atan2(RAMP_RISE, RAMP_LENGTH);

/** A folding ramp the taxi throws onto the road ahead of itself. */
export class PocketRamp {
  public readonly group = new THREE.Group();
  private collider: RAPIER.Collider | null = null;
  private age = 0;
  private x = 0;
  private z = 0;
  private dirX = 0;
  private dirZ = -1;
  private foot = 0;
  /** Metres up per metre along */
  private rise = 0;

  constructor(
    private readonly ground: HeightMap,
    private readonly physics: PhysicsWorld
  ) {
    this.group.add(buildPowerModel('road_ramp'));
    this.group.visible = false;
  }

  get standing(): boolean {
    return this.collider !== null;
  }

  /** Puts the foot of the ramp at (x, z), rising along (dirX, dirZ). */
  drop(x: number, z: number, dirX: number, dirZ: number): void {
    this.fold();
    this.x = x;
    this.z = z;
    this.dirX = dirX;
    this.dirZ = dirZ;
    this.age = 0;
    const foot = this.ground.sample(x, z);
    const top = this.ground.sample(x + dirX * RAMP_LENGTH, z + dirZ * RAMP_LENGTH) + RAMP_RISE;
    this.foot = foot;
    this.rise = (top - foot) / RAMP_LENGTH;
    const pitch = Math.atan2(top - foot, RAMP_LENGTH);
    const length = Math.hypot(top - foot, RAMP_LENGTH);
    const rotation = new THREE.Quaternion().setFromEuler(
      new THREE.Euler(pitch, Math.atan2(-dirX, -dirZ), 0, 'YXZ')
    );
    // The upper face of the box is the driving surface
    const centre = new THREE.Vector3(0, -THICKNESS * 0.5, -length * 0.5).applyQuaternion(rotation);
    this.collider = this.physics.createRamp(
      { x: x + centre.x, y: foot + centre.y, z: z + centre.z },
      rotation,
      { x: RAMP_WIDTH * 0.5, y: THICKNESS * 0.5, z: length * 0.5 },
      CG.POCKET_RAMP
    );
    this.group.position.set(x, foot + ROAD_SURFACE_LIFT, z);
    // The model already rises by SLOPE; lean it the rest of the way on a hill
    this.group.rotation.set(pitch - SLOPE, Math.atan2(-dirX, -dirZ), 0, 'YXZ');
    this.group.visible = true;
  }

  fold(): void {
    if (this.collider) this.physics.removeCollider(this.collider);
    this.collider = null;
    this.group.visible = false;
  }

  update(dt: number, vehicle: ArcadeVehicle): void {
    if (!this.standing) return;
    this.age += dt;
    const { x, z, dirX, dirZ } = vehicle.footprint();
    const past = (x - this.x) * this.dirX + (z - this.z) * this.dirZ;
    const aside = (z - this.z) * this.dirX - (x - this.x) * this.dirZ;
    const straight = dirX * this.dirX + dirZ * this.dirZ > 0.7;
    if (straight && past < RAMP_LENGTH && Math.abs(aside) < RAMP_WIDTH * 0.5) {
      const { x: vx, z: vz } = vehicle.velocity;
      this.carry(vehicle, past + (vx * this.dirX + vz * this.dirZ) * dt, dt);
    }
    // Folds up soon after the jump
    if (past > RAMP_LENGTH + 14) this.age = Math.max(this.age, LIFETIME - 0.3);
    if (this.age >= LIFETIME) this.fold();
  }

  /** Takes the taxi up, from the moment its front wheels reach the foot. */
  private carry(vehicle: ArcadeVehicle, past: number, dt: number): void {
    const axle = vehicle.vehicleStats.config.wheelBaseHalfZ;
    if (past + axle > 0) vehicle.climb(this.heightAt(past - axle), this.heightAt(past + axle), dt);
  }

  /** Height of the road before the foot, and of the ramp's slope behind it. */
  private heightAt(past: number): number {
    if (past > 0) return this.foot + past * this.rise;
    return this.ground.sample(this.x + this.dirX * past, this.z + this.dirZ * past);
  }

  draw(): void {
    if (!this.standing) return;
    // Unfolds with a bounce, folds without one
    const t = Math.min(1, this.age / 0.4);
    const open = 1 - Math.cos(t * 9) * (1 - t) ** 2;
    const close = Math.min(1, (LIFETIME - this.age) / 0.3);
    this.group.scale.set(1, Math.max(0.02, open * close), Math.max(0.1, Math.min(1, t * 2.2) * close));
  }
}
