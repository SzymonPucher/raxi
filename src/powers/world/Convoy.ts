import * as THREE from 'three';
import { buildPowerModel } from '../../vehicle/PowerModels';
import { ArcadeVehicle } from '../../vehicle/ArcadeVehicle';
import { ROAD_SURFACE_LIFT } from '../../vehicle/VehicleModels';
import { HeightMap } from '../../world/HeightMap';

/** Height of the taxi's rigid body above the road when it stands on its wheels. */
export const RIDE_HEIGHT = 0.66;
const HITCH_BEHIND = 2.5;
const FALL = 22;
const MINI_GAP = 1.75;
const DUCK_GAP = 0.98;

interface Follower {
  kind: 'mini' | 'duck';
  mesh: THREE.Object3D;
  gap: number;
  x: number;
  z: number;
  /** Height above the ground, and how fast it changes */
  h: number;
  vh: number;
  yaw: number;
  /** Where it was one step ago, to draw it smoothly in between */
  before: { x: number; z: number; h: number };
  /** Seconds since it joined */
  age: number;
}

interface LooseDuck {
  mesh: THREE.Object3D;
  velocity: THREE.Vector3;
  age: number;
}

/** What follows the taxi on a string: the Mini Raxi first, then the ducks. */
export class Convoy {
  public readonly group = new THREE.Group();
  private readonly followers: Follower[] = [];
  private readonly loose: LooseDuck[] = [];
  private time = 0;

  constructor(private readonly ground: HeightMap) {}

  /** Brings the convoy to the given size. A duck that has to go flies off with a quack. */
  setSize(ducks: number, mini: boolean, vehicle: ArcadeVehicle): void {
    const hasMini = this.followers[0]?.kind === 'mini';
    if (mini && !hasMini) this.followers.unshift(this.join('mini', vehicle));
    if (!mini && hasMini) this.leave(0);
    const first = mini ? 1 : 0;
    while (this.followers.length - first < ducks) this.followers.push(this.join('duck', vehicle));
    while (this.followers.length - first > ducks) {
      const lost = this.followers[this.followers.length - 1];
      this.leave(this.followers.length - 1);
      const mesh = buildPowerModel('road_duck');
      mesh.position.copy(lost.mesh.position);
      this.group.add(mesh);
      const side = Math.random() < 0.5 ? -1 : 1;
      const velocity = vehicle.velocity.clone().multiplyScalar(0.45);
      velocity.addScaledVector(vehicle.rightDir, side * (3 + Math.random() * 3)).setY(8.5);
      this.loose.push({ mesh, velocity, age: 0 });
    }
  }

  private join(kind: Follower['kind'], vehicle: ArcadeVehicle): Follower {
    const mesh = buildPowerModel(kind === 'mini' ? 'road_mini_raxi' : 'road_duck');
    this.group.add(mesh);
    const last = kind === 'duck' ? this.followers[this.followers.length - 1] : undefined;
    const back = last ? 0.5 : HITCH_BEHIND;
    const from = last ?? vehicle.currPosition;
    const x = from.x - vehicle.forwardDir.x * back;
    const z = from.z - vehicle.forwardDir.z * back;
    const h = 2.2; // drops in from above
    const gap = kind === 'mini' ? MINI_GAP : DUCK_GAP;
    return { kind, mesh, gap, x, z, h, vh: 0, yaw: vehicle.getYaw(), before: { x, z, h }, age: 0 };
  }

  /** Where the followers are, the one right behind the taxi first. */
  get places(): ReadonlyArray<{ x: number; z: number }> {
    return this.followers;
  }

  private leave(index: number): void {
    this.group.remove(this.followers[index].mesh);
    this.followers.splice(index, 1);
  }

  clear(): void {
    this.group.clear();
    this.followers.length = 0;
    this.loose.length = 0;
  }

  /** Lines everyone up behind the taxi again after it jumped somewhere else. */
  regroup(vehicle: ArcadeVehicle): void {
    let back = HITCH_BEHIND;
    for (const f of this.followers) {
      back += f.gap;
      f.x = vehicle.currPosition.x - vehicle.forwardDir.x * back;
      f.z = vehicle.currPosition.z - vehicle.forwardDir.z * back;
      f.h = 0.5;
      f.vh = 0;
      f.before = { x: f.x, z: f.z, h: f.h };
    }
  }

  /** Everyone is pulled along by the one in front, like toys on a string. */
  update(dt: number, vehicle: ArcadeVehicle): void {
    const p = vehicle.currPosition;
    let leadX = p.x - vehicle.forwardDir.x * HITCH_BEHIND;
    let leadZ = p.z - vehicle.forwardDir.z * HITCH_BEHIND;
    let leadH = Math.max(0, p.y - RIDE_HEIGHT - this.ground.sample(p.x, p.z));
    for (const f of this.followers) {
      f.age += dt;
      f.before = { x: f.x, z: f.z, h: f.h };
      const dx = f.x - leadX;
      const dz = f.z - leadZ;
      const dist = Math.hypot(dx, dz);
      if (dist > 0.001) {
        f.x = leadX + (dx / dist) * f.gap;
        f.z = leadZ + (dz / dist) * f.gap;
        f.yaw = Math.atan2(dx, dz);
      }
      // The string lifts a follower when the one in front jumps, and gravity brings it back
      f.vh -= FALL * dt;
      f.h += f.vh * dt;
      const lowest = leadH - f.gap * 0.6;
      if (f.h < lowest) {
        f.vh = Math.max(f.vh, Math.min(11, (lowest - f.h) / Math.max(dt, 0.001)));
        f.h = lowest;
      }
      if (f.h <= 0) {
        f.h = 0;
        f.vh = f.vh < -2.5 ? -f.vh * 0.38 : 0;
      }
      leadX = f.x;
      leadZ = f.z;
      leadH = f.h;
    }
  }

  /** `alpha` is how far the picture lies between the last two steps. */
  draw(dt: number, alpha: number, speed: number): void {
    this.time += dt;
    this.followers.forEach((f, i) => {
      const x = f.before.x + (f.x - f.before.x) * alpha;
      const z = f.before.z + (f.z - f.before.z) * alpha;
      const h = f.before.h + (f.h - f.before.h) * alpha;
      f.mesh.position.set(x, this.ground.sample(x, z) + ROAD_SURFACE_LIFT + h, z);
      // Waddle: from side to side, a little behind the one in front
      const pace = Math.min(1, speed / 8);
      const swing = Math.sin(this.time * (7 + pace * 6) - i * 0.9);
      const waddle = f.kind === 'duck' ? 0.16 : 0.03;
      f.mesh.rotation.set(-f.vh * 0.035, f.yaw + swing * waddle * 0.4 * pace, swing * waddle * pace, 'YXZ');
      f.mesh.scale.setScalar(Math.min(1, 0.25 + f.age * 2.5));
    });
    for (let i = this.loose.length - 1; i >= 0; i--) {
      const d = this.loose[i];
      d.age += dt;
      d.velocity.y -= FALL * dt;
      d.mesh.position.addScaledVector(d.velocity, dt);
      const floor = this.ground.sample(d.mesh.position.x, d.mesh.position.z) + ROAD_SURFACE_LIFT;
      if (d.mesh.position.y < floor) {
        d.mesh.position.y = floor;
        d.velocity.multiplyScalar(0.55);
        d.velocity.y = Math.abs(d.velocity.y);
      }
      d.mesh.rotation.x += dt * 9;
      d.mesh.rotation.z += dt * 6;
      d.mesh.scale.setScalar(Math.max(0.01, Math.min(1, (2.6 - d.age) * 2)));
      if (d.age < 2.6) continue;
      this.group.remove(d.mesh);
      this.loose.splice(i, 1);
    }
  }
}
