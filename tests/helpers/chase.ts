import * as THREE from 'three';
import { Rng } from '../../src/core/Rng';
import { InputState, createEmptyInputState } from '../../src/input/Actions';
import { CG } from '../../src/physics/collisionGroups';
import { CollisionContactEvent, PhysicsWorld } from '../../src/physics/PhysicsWorld';
import { Police, PoliceNews, PoliceOptions } from '../../src/police/Police';
import { StatSystem } from '../../src/powers/StatSystem';
import { Collision, Crashes } from '../../src/traffic/Crashes';
import { TrafficCar, TrafficVehicleKind } from '../../src/traffic/TrafficCar';
import { TrafficLights } from '../../src/traffic/TrafficLights';
import { TrafficManager } from '../../src/traffic/TrafficManager';
import { ArcadeVehicle } from '../../src/vehicle/ArcadeVehicle';
import { VehicleStats } from '../../src/vehicle/VehicleStats';
import { HeightMap } from '../../src/world/HeightMap';
import { createMapDefinition } from '../../src/world/mapData';

export const DT = 1 / 60;

export const EVERYDAY: PoliceOptions = { pace: 1, disguised: false, traits: { fine: 1, patience: 1, notice: 1 } };

/** The taxi and the police on a flat square with the streets of the test town drawn on it, and nobody else. */
export class ChaseScene {
  readonly map = createMapDefinition();
  readonly physics = new PhysicsWorld();
  readonly traffic: TrafficManager;
  readonly taxi: ArcadeVehicle;
  readonly crashes: Crashes;
  readonly police: Police;
  readonly input: InputState = createEmptyInputState();
  readonly collisions: Collision[] = [];
  readonly news: PoliceNews[] = [];
  options: PoliceOptions = EVERYDAY;
  private gone = false;

  /** @param ground height of the ground */
  constructor(x = 0, z = 0, yaw = 0, ground: (x: number, z: number) => number = () => 0) {
    this.map.heightMap = new HeightMap(1200, 240, ground);
    const corners = new Float32Array([-1200, 0, -1200, 1200, 0, -1200, 1200, 0, 1200, -1200, 0, 1200]);
    this.physics.createStaticTrimesh(corners, new Uint32Array([0, 2, 1, 0, 3, 2]), { kind: 'ground' }, CG.GROUND);
    this.traffic = new TrafficManager(this.map, this.physics, new TrafficLights(this.map));
    const at = new THREE.Vector3(x, ground(x, z) + 0.66, z);
    this.taxi = new ArcadeVehicle(this.physics, new VehicleStats(new StatSystem()), this.map.heightMap, at, yaw);
    this.crashes = new Crashes(this.physics, this.taxi, this.traffic);
    this.police = new Police(this.map, this.physics, this.traffic, this.taxi, new Rng(7));
  }

  wall(x: number, z: number, halfX: number, halfZ: number, halfY = 3): void {
    this.physics.createStaticBox(x, halfY, z, halfX, halfY, halfZ, { kind: 'building' });
  }

  place(kind: TrafficVehicleKind, x: number, z: number, yaw = 0, speed = 0): TrafficCar {
    const car = this.traffic.cars.find((c) => !c.active && c.spec.kind === kind)!;
    const y = this.map.heightMap.sample(x, z) + car.spec.h / 2 + 0.04;
    car.spawnOnEdge(this.map.graph.edges[0], true, 0, 0, x, y, z, yaw);
    car.speed = speed;
    return car;
  }

  /** Gives the taxi a speed in m/s, the way it points. */
  roll(speed: number): void {
    const { forwardDir } = this.taxi;
    this.taxi.body.setLinvel({ x: forwardDir.x * speed, y: 0, z: forwardDir.z * speed }, true);
    this.taxi.syncFromBody();
  }

  /** Everything but the traffic, whose cars stand or roll straight on. */
  step(seconds: number, each?: (time: number) => void): void {
    for (let i = 0; i < Math.round(seconds / DT); i++) {
      each?.(i * DT);
      for (const car of this.traffic.everyone) {
        if (!car.active || car.driver) continue;
        if (car.knocked) car.updateWreck(DT);
        else car.setKinematicPose(car.x + car.dirX * car.speed * DT, car.y, car.z + car.dirZ * car.speed * DT, car.yaw);
      }
      this.taxi.step(DT, this.input, { allowControl: true, boost: null });
      this.news.push(...this.police.update(DT, this.options));
      this.crashes.beforeStep(DT);
      const contacts: CollisionContactEvent[] = [];
      this.physics.step(DT, (contact) => contacts.push(contact));
      this.taxi.clampPostStepVelocity(contacts);
      this.taxi.syncFromBody();
      this.police.afterStep(DT);
      const { collisions } = this.crashes.afterStep(contacts);
      this.collisions.push(...collisions);
      for (const hit of collisions) if (!hit.by) this.police.hit(hit);
    }
  }

  /** While the officer writes the ticket nobody is at the wheel. */
  wait(seconds: number): void {
    for (let i = 0; i < Math.round(seconds / DT); i++) {
      this.taxi.step(DT, this.input, { allowControl: false, boost: null });
      this.police.hold(DT);
      this.physics.step(DT);
      this.taxi.syncFromBody();
      this.police.afterStep(DT);
    }
  }

  heard(kind: PoliceNews['kind']): boolean {
    return this.news.some((n) => n.kind === kind);
  }

  dispose(): void {
    if (!this.gone) this.physics.dispose();
    this.gone = true;
  }
}
