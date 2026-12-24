import * as THREE from 'three';
import { CG, makeCollisionGroups } from '../physics/collisionGroups';
import { PhysicsWorld, RAPIER } from '../physics/PhysicsWorld';
import { ArcadeVehicle } from './ArcadeVehicle';

/** The wheels stand this far below the middle of the car's body. */
const RIDE_HEIGHT = 0.6616;
/**
 * The visible body as three convex lumps: [half its width, height above the road, distance behind the
 * middle], measured on the Blender model. The floor is a bit higher than the real one and the chin leans
 * back, so that someone who is down goes under the car and is not pushed along in front of it.
 */
type Lump = ReadonlyArray<readonly [number, number, number]>;
const LUMPS: readonly Lump[] = [
  // Bumper and bonnet
  [
    [0.6, 0.4, -2.4],
    [0.72, 0.5, -2.41],
    [0.72, 0.65, -2.35],
    [0.68, 0.78, -2.26],
    [0.9, 0.42, -2.0],
    [0.92, 0.68, -1.95],
    [0.86, 0.78, -1.95],
    [0.5, 0.86, -2.02],
    [0.5, 0.95, -1.5],
    [0.86, 0.9, -1.0],
    [0.5, 1.0, -1.0],
    [0.6, 1.02, -0.72],
    [0.92, 0.7, -0.7],
    [0.9, 0.34, -0.7],
    [0.7, 0.34, -2.0],
  ],
  // Windscreen, roof and rear window
  [
    [0.8, 0.92, -0.95],
    [0.64, 1.19, -0.5],
    [0.58, 1.41, 0],
    [0.57, 1.45, 0.6],
    [0.57, 1.43, 1.2],
    [0.62, 1.3, 1.65],
    [0.7, 1.1, 2.1],
    [0.88, 0.92, 2.0],
    [0.88, 0.92, -0.7],
  ],
  // Doors and boot
  [
    [0.92, 0.34, -0.8],
    [0.92, 0.95, -0.8],
    [0.9, 0.34, 2.1],
    [0.88, 1.02, 2.2],
    [0.75, 0.42, 2.41],
    [0.75, 1.02, 2.41],
  ],
];
/** The Bulldozer Bumper and the Padded Bumper, up to where they meet the bonnet. */
const PLOUGH: Lump = [
  [0.3, 0.42, -2.93],
  [1.02, 0.42, -2.82],
  [0.3, 0.74, -3.02],
  [1.04, 0.74, -2.9],
  [0.5, 0.87, -2.05],
  [0.92, 0.76, -2],
  [0.86, 0.34, -2.1],
];
const PAD: Lump = [
  [0.4, 0.36, -2.72],
  [0.4, 0.54, -2.74],
  [0.84, 0.36, -2.56],
  [0.84, 0.54, -2.58],
  [1.06, 0.36, -2.2],
  [1.06, 0.54, -2.2],
  [0.9, 0.34, -1.95],
  [0.9, 0.6, -1.95],
  [0.5, 0.7, -2.36],
];
/** The body rises at this many metres per second when the taxi gets bigger wheels or longer springs. */
const RISING = 5;
/** Paint is slippery, and sheet metal springs back a little. */
const FRICTION = 0.12;
const BOUNCE = 0.18;

/**
 * What people feel of the taxi: its outline as a separate body that goes where the taxi goes and that
 * nothing can push back. The taxi itself drives on with its own simple box, so a body on the bonnet or
 * under the floor never upsets its handling; the speed it loses in a hit is taken off by hand.
 */
export class TaxiShell {
  private readonly body: RAPIER.RigidBody;
  private readonly handles = new Set<number>();
  private readonly plough: RAPIER.Collider;
  private readonly pad: RAPIER.Collider;
  private readonly place = new THREE.Vector3();
  /** How much higher than usual the body stands by now. */
  private lift = 0;
  private readonly turn = new THREE.Quaternion();
  private readonly spin = new THREE.Quaternion();

  constructor(private readonly physics: PhysicsWorld) {
    this.body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased());
    for (const lump of LUMPS) this.add(lump);
    this.plough = this.add(PLOUGH);
    this.pad = this.add(PAD);
    this.body.setEnabled(false);
  }

  private add(lump: Lump): RAPIER.Collider {
    const points = lump.flatMap(([x, y, z]) => [x, y - RIDE_HEIGHT, z, -x, y - RIDE_HEIGHT, z]);
    const collider = this.physics.world.createCollider(
      RAPIER.ColliderDesc.convexHull(new Float32Array(points))!
        .setFriction(FRICTION)
        .setFrictionCombineRule(RAPIER.CoefficientCombineRule.Min)
        .setRestitution(BOUNCE)
        .setCollisionGroups(makeCollisionGroups(CG.PLAYER_SHELL, CG.PEDESTRIAN)),
      this.body
    );
    this.handles.add(collider.handle);
    return collider;
  }

  owns(collider: RAPIER.Collider): boolean {
    return this.handles.has(collider.handle);
  }

  /** Moves along with the taxi during the coming step. */
  follow(vehicle: ArcadeVehicle, dt: number): void {
    const { currPosition, currQuaternion, upDir, bodyLift, body } = vehicle;
    if (!this.body.isEnabled()) {
      this.body.setEnabled(true);
      this.lift = bodyLift;
      this.body.setTranslation(this.place.copy(currPosition).addScaledVector(upDir, this.lift), false);
      this.body.setRotation(currQuaternion, false);
    }
    this.plough.setEnabled(vehicle.hasBulldozer);
    this.pad.setEnabled(vehicle.hasPaddedBumper);
    this.lift += THREE.MathUtils.clamp(bodyLift - this.lift, -RISING * dt, RISING * dt);
    const v = body.linvel();
    const w = body.angvel();
    this.place
      .set(currPosition.x + v.x * dt, currPosition.y + v.y * dt, currPosition.z + v.z * dt)
      .addScaledVector(upDir, this.lift);
    const angle = Math.hypot(w.x, w.y, w.z) * dt;
    this.turn.copy(currQuaternion);
    if (angle > 1e-6) {
      const s = Math.sin(angle / 2) / (angle / dt);
      this.turn.premultiply(this.spin.set(w.x * s, w.y * s, w.z * s, Math.cos(angle / 2))).normalize();
    }
    this.body.setNextKinematicTranslation(this.place);
    this.body.setNextKinematicRotation(this.turn);
  }

  /** Out of the way while nobody is near, and while the taxi is a ghost. */
  rest(): void {
    if (this.body.isEnabled()) this.body.setEnabled(false);
  }

  dispose(): void {
    this.physics.world.removeRigidBody(this.body);
  }
}
