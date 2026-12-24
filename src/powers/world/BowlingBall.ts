import * as THREE from 'three';
import { WORLD_WHEEL_RAY_FILTER } from '../../physics/collisionGroups';
import { PhysicsWorld } from '../../physics/PhysicsWorld';
import { TrafficCar } from '../../traffic/TrafficCar';
import { TrafficManager } from '../../traffic/TrafficManager';
import { buildPowerModel } from '../../vehicle/PowerModels';
import { MapDefinition } from '../../world/mapData';
import { RoadProjection } from '../../world/RoadGraph';

export const BALL_RADIUS = 1.15;
const LIFETIME = 5;
/** Radians per second the ball can turn to stay on the street */
const TURN_RATE = 0.9;

/** A ball as wide as the taxi that rolls down the street and takes every car with it. */
export class BowlingBall {
  public readonly group = new THREE.Group();
  public x = 0;
  public y = 0;
  public z = 0;
  public pins = 0;
  private dirX = 0;
  private dirZ = -1;
  private speed = 0;
  /** How far to the right of the middle of the street it was thrown */
  private lane = 0;
  private age = -1;
  /** Cars it has hit; one that it catches up with again is not another pin */
  private readonly bowled = new Set<TrafficCar>();
  private readonly before = new THREE.Vector3();
  private readonly spin = new THREE.Quaternion();
  private readonly axis = new THREE.Vector3();
  private readonly turn = new THREE.Quaternion();

  constructor(
    private readonly map: MapDefinition,
    private readonly physics: PhysicsWorld,
    private readonly traffic: TrafficManager
  ) {
    this.group.add(buildPowerModel('road_bowling_ball'));
    this.group.visible = false;
  }

  get rolling(): boolean {
    return this.age >= 0;
  }

  roll(x: number, z: number, dirX: number, dirZ: number, carSpeed: number): void {
    this.x = x + dirX * 4.2;
    this.z = z + dirZ * 4.2;
    this.dirX = dirX;
    this.dirZ = dirZ;
    this.speed = Math.max(27, carSpeed + 13);
    const road = this.street();
    this.lane = road ? road.signedLateral * Math.sign(road.headingDot) : 0;
    this.pins = 0;
    this.bowled.clear();
    this.age = 0;
    this.place(0);
    this.before.set(this.x, this.y, this.z);
  }

  stop(): void {
    this.age = -1;
    this.group.visible = false;
  }

  /** Returns what happened in this step: cars hit, and whether the ball came to its end. */
  update(dt: number): { hits: number; ended: boolean } {
    if (!this.rolling) return { hits: 0, ended: false };
    this.age += dt;
    this.before.set(this.x, this.y, this.z);
    this.followStreet(dt);
    const step = this.speed * dt;
    const wall = this.physics.castRay(
      { x: this.x, y: this.y, z: this.z },
      { x: this.dirX, y: 0, z: this.dirZ },
      step + BALL_RADIUS * 0.8,
      WORLD_WHEEL_RAY_FILTER
    );
    // Ramps are fine to roll over, walls are not
    if ((wall && Math.abs(wall.normal.y) < 0.5) || this.age > LIFETIME) {
      this.stop();
      return { hits: 0, ended: true };
    }
    this.x += this.dirX * step;
    this.z += this.dirZ * step;
    this.place(step);

    let hits = 0;
    const area = {
      x: this.x,
      z: this.z,
      dirX: this.dirX,
      dirZ: this.dirZ,
      halfWidth: BALL_RADIUS,
      halfLength: BALL_RADIUS,
    };
    for (const car of this.traffic.touching(area, 0.2)) {
      if (this.bowled.has(car)) continue;
      this.bowled.add(car);
      const side = Math.sign((car.z - this.z) * this.dirX - (car.x - this.x) * this.dirZ) || 1;
      const away = side * (6 + Math.random() * 5);
      car.launch(
        this.dirX * this.speed * 0.75 - this.dirZ * away,
        6 + Math.random() * 3,
        this.dirZ * this.speed * 0.75 + this.dirX * away,
        { x: this.dirZ * 4, y: (Math.random() - 0.5) * 6, z: -this.dirX * 4 }
      );
      hits++;
    }
    this.pins += hits;
    return { hits, ended: false };
  }

  /** The street it rolls along, or null in the open or at a crossing. */
  private street(): RoadProjection | null {
    const road = this.map.graph.projectPoint(this.x, this.z, this.dirX, this.dirZ, 10);
    return road && Math.abs(road.headingDot) >= 0.6 ? road : null;
  }

  /** Bends its way gently along the street, in the lane it was thrown into. */
  private followStreet(dt: number): void {
    const road = this.street();
    if (!road) return;
    const along = Math.sign(road.headingDot);
    const room = Math.max(0, road.halfWidth - BALL_RADIUS);
    const off = road.signedLateral - along * Math.max(-room, Math.min(room, this.lane));
    // Heads for its lane a little further on
    const aimX = road.dirX * along * 14 - road.rightX * off;
    const aimZ = road.dirZ * along * 14 - road.rightZ * off;
    const bend = Math.atan2(this.dirX * aimZ - this.dirZ * aimX, this.dirX * aimX + this.dirZ * aimZ);
    const a = Math.max(-TURN_RATE * dt, Math.min(TURN_RATE * dt, bend));
    const dirX = this.dirX * Math.cos(a) - this.dirZ * Math.sin(a);
    this.dirZ = this.dirX * Math.sin(a) + this.dirZ * Math.cos(a);
    this.dirX = dirX;
  }

  private place(step: number): void {
    this.y = this.map.heightMap.sample(this.x, this.z) + BALL_RADIUS;
    this.axis.set(this.dirZ, 0, -this.dirX);
    this.spin.premultiply(this.turn.setFromAxisAngle(this.axis, step / BALL_RADIUS));
  }

  draw(alpha: number): void {
    this.group.visible = this.rolling;
    if (!this.rolling) return;
    this.group.position.set(this.x, this.y, this.z).lerp(this.before, 1 - alpha);
    this.group.quaternion.copy(this.spin);
    this.group.scale.setScalar(Math.min(1, 0.3 + this.age * 5));
  }
}
