import * as THREE from 'three';
import type { Treat, Unit } from '../../police/Unit';
import { buildPowerModel, getPowerPiece } from '../../vehicle/PowerModels';
import { ROAD_SURFACE_LIFT } from '../../vehicle/VehicleModels';

/** Seconds that an officer needs for a box */
export const EATING_SECONDS = 5;
const SIZE = 1.9;
const GRAVITY = 18;
/** How fast the box comes to rest on the road, in m/s² */
const FRICTION = 15;
/** Radians from the open lid to the closed one */
export const LID_SHUT = 1.83;
/** How fast a car that has stopped on top of it pushes it out, in m/s */
const PUSH = 7;
/** Seconds after which a box that nobody wanted is gone */
const LIFE = 12;

/** A pink box that slides along the road behind the taxi, and the police car that cannot resist it. */
export class DoughnutBox {
  public readonly group = new THREE.Group();
  private readonly lid = buildPowerModel('doughnut_box__lid');
  private readonly velocity = new THREE.Vector3();
  private friction = FRICTION;
  private guest: Unit | null = null;
  private treat: Treat | null = null;
  private age = 0;
  private open = 0;

  constructor(private readonly groundAt: (x: number, z: number) => number) {
    const pivot = getPowerPiece('doughnut_box__lid')?.pivot;
    if (pivot) this.lid.position.copy(pivot);
    this.group.add(buildPowerModel('doughnut_box'), this.lid);
    this.group.scale.setScalar(SIZE);
    this.group.visible = false;
  }

  /** Where it lies, or null */
  get place(): THREE.Vector3 | null {
    return this.treat && this.group.position;
  }

  /**
   * @param velocity of the taxi that throws it
   * @param room metres until something would be in its way
   */
  throw(from: THREE.Vector3, velocity: THREE.Vector3, room: number, guest: Unit): void {
    this.clear();
    const speed = Math.hypot(velocity.x, velocity.z);
    this.group.position.copy(from);
    this.velocity.set(velocity.x, 3.2, velocity.z);
    this.friction = Math.max(FRICTION, (speed * speed) / (2 * Math.max(1, room - 2)));
    this.treat = { x: from.x, z: from.z, seconds: EATING_SECONDS };
    this.foresee();
    this.guest = guest;
    this.age = 0;
    this.open = 0;
    this.group.visible = true;
    guest.tempt(this.treat);
  }

  /** The police car heads for the place where the box is going to come to rest. */
  private foresee(): void {
    const { treat, velocity: v, friction } = this;
    if (!treat) return;
    const speed = Math.hypot(v.x, v.z);
    treat.x = this.group.position.x + (v.x * speed) / (2 * friction);
    treat.z = this.group.position.z + (v.z * speed) / (2 * friction);
  }

  /** Nobody can eat what is under the engine: the bumper pushes the box ahead. */
  private pushOut({ car }: Unit, dt: number): void {
    const p = this.group.position;
    const dx = p.x - car.x;
    const dz = p.z - car.z;
    const ahead = dx * car.dirX + dz * car.dirZ;
    const aside = dz * car.dirX - dx * car.dirZ;
    if (Math.abs(ahead) > car.spec.l / 2 + 0.6 || Math.abs(aside) > car.spec.w / 2 + 0.4) return;
    p.x += car.dirX * PUSH * dt;
    p.z += car.dirZ * PUSH * dt;
  }

  clear(): void {
    this.guest = null;
    this.treat = null;
    this.group.visible = false;
  }

  /** Returns true when somebody has just finished the box. */
  update(dt: number): boolean {
    const { guest, group, velocity: v } = this;
    if (!this.treat || !guest) return false;
    this.age += dt;
    const p = group.position;
    const speed = Math.hypot(v.x, v.z);
    const slower = Math.max(0, speed - this.friction * dt) / Math.max(0.01, speed);
    v.x *= slower;
    v.z *= slower;
    v.y -= GRAVITY * dt;
    p.addScaledVector(v, dt);
    const ground = this.groundAt(p.x, p.z) + ROAD_SURFACE_LIFT;
    if (p.y < ground) {
      p.y = ground;
      v.y = v.y < -2.5 ? v.y * -0.35 : 0;
    }
    group.rotation.y += speed * 0.16 * dt;
    this.foresee();

    const eats = guest.fit && guest.eating > 0;
    if (eats) this.pushOut(guest, dt);
    this.open += ((eats ? 1 : 0) - this.open) * (1 - Math.exp(-9 * dt));
    const waits = guest.fit && guest.treat === this.treat;
    if (eats || (waits && this.age < LIFE)) return false;
    this.clear();
    return guest.fit && !waits;
  }

  draw(): void {
    this.lid.rotation.x = LID_SHUT * (1 - this.open);
  }
}
