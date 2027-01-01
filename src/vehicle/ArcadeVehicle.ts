import * as THREE from 'three';
import { BALANCE } from '../core/config/balance';
import { Boost, VehicleConfig } from '../core/config/vehicle';
import { InputState } from '../input/Actions';
import {
  CG,
  PLAYER_ABOVE_TRAFFIC_FILTER,
  PLAYER_GHOST_FILTER,
  PLAYER_NORMAL_FILTER,
  WORLD_WHEEL_RAY_FILTER,
  makeCollisionGroups,
} from '../physics/collisionGroups';
import { BODY_FRICTION, BOUNCE, Motion, carHull, yawInertia } from '../physics/crash';
import { CollisionContactEvent, PhysicsWorld, RAPIER } from '../physics/PhysicsWorld';
import { Footprint } from '../traffic/footprint';
import { HeightMap } from '../world/HeightMap';
import { DriftDetector, DriftEventsOut } from './DriftDetector';
import { VehicleStats } from './VehicleStats';

export interface WheelRuntime {
  name: 'FL' | 'FR' | 'RL' | 'RR';
  isFront: boolean;
  isLeft: boolean;
  localMount: THREE.Vector3;
  grounded: boolean;
  compression: number;
  prevCompression: number;
  contactPoint: THREE.Vector3;
  contactNormal: THREE.Vector3;
  steerAngle: number;
  spinAngle: number;
  slipAmount: number;
  /** Rolling on grass, soil or a field. */
  offRoad: boolean;
}

export type BlinkerSide = 'off' | 'left' | 'right';

export const TURN_AROUND_MAX_SPEED_KMH = 10;

/** Seconds a barrel roll takes. */
export const BARREL_ROLL_TIME = 0.7;

/** Fastest a ramp throws the car up, about as fast as the Hydraulics do. */
const MAX_RAMP_LIFT = 11;

/** Returns true when speed (m/s) is strictly below 10 km/h so instant 180° turnaround is allowed. */
export function canTurnAround180(speedMs: number): boolean {
  return Math.abs(speedMs) * 3.6 < TURN_AROUND_MAX_SPEED_KMH;
}

/** Computes yaw rotated by 180° (π radians) around world Y, normalized to [-π, π]. */
export function computeTurnAround180Yaw(yaw: number): number {
  const next = yaw + Math.PI;
  return Math.atan2(Math.sin(next), Math.cos(next));
}

/** Builds an upright quaternion rotated 180° around world Y from the given yaw. */
export function computeTurnAround180Quat(yaw: number): { x: number; y: number; z: number; w: number } {
  const nextYaw = computeTurnAround180Yaw(yaw);
  return {
    x: 0,
    y: Math.sin(nextYaw * 0.5),
    z: 0,
    w: Math.cos(nextYaw * 0.5),
  };
}

const _v1 = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _v3 = new THREE.Vector3();
const _rMount = new THREE.Vector3();
const _omega = new THREE.Vector3();
const _mountVel = new THREE.Vector3();
const _groundRight = new THREE.Vector3();
const _wheelFwd = new THREE.Vector3();
const _wheelRight = new THREE.Vector3();
const _rVec = new THREE.Vector3();
const _ptVel = new THREE.Vector3();
const _latImpulse = new THREE.Vector3();
const _gripPoint = new THREE.Vector3();
const _imp = new THREE.Vector3();
const _rollVec = new THREE.Vector3();
const _torque = new THREE.Vector3();
const _axis = new THREE.Vector3();
const _avgNormal = new THREE.Vector3();
const _carveImp = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0);
const _fwd = new THREE.Vector3(0, 0, -1);
const _right = new THREE.Vector3(1, 0, 0);

/**
 * Principal moments of inertia of a cuboid of the tuned length. Set explicitly because the collision
 * box follows the visible body, and a longer body must not make the car slower to turn.
 */
function chassisInertia(cfg: VehicleConfig, mass: number): { x: number; y: number; z: number } {
  const w2 = cfg.chassisWidth * cfg.chassisWidth;
  const h2 = cfg.chassisHeight * cfg.chassisHeight;
  const l2 = cfg.inertiaLength * cfg.inertiaLength;
  return { x: (mass * (h2 + l2)) / 12, y: (mass * (w2 + l2)) / 12, z: (mass * (w2 + h2)) / 12 };
}

/** The taxi on monster wheels: how far its body rises, how far out the wheels stand and what they measure, in metres. */
export const MONSTER = { lift: 0.98, wheelX: 1.07, wheelRadius: 0.78, halfTyre: 0.3 };
/** Half the width of an ordinary tyre's print. */
const HALF_TYRE = 0.09;

/**
 * Above this speed (m/s) Rapier checks the way between two steps for walls (CCD), which doubles the cost of a
 * step. Below it the taxi moves about half its width per step, so it cannot get past even a thin wall. Just above
 * the top speed without powers, so that ordinary driving never pays for it.
 */
export const SWEEP_SPEED = 62;

/**
 * How far ahead (m) Rapier looks for what the taxi is about to run into. Without it the taxi is already deep inside
 * another car by the time they touch, gets pushed out sideways and drives on as if nothing had been there.
 */
const LOOK_AHEAD = 3;
/** How much of the corners of the collision box is cut off, in metres */
const CORNER_CUT = 0.32;
/** Seconds until the driver has the car fully under control again after a hard blow */
const STAGGER_TIME = 0.45;

/**
 * Custom raycast-wheel arcade vehicle controller (§5).
 * Local coordinate convention: +Z = back, -Z = forward, +X = right, +Y = up.
 */
export class ArcadeVehicle {
  public readonly body: RAPIER.RigidBody;
  public readonly collider: RAPIER.Collider;
  public readonly wheels: WheelRuntime[];
  public readonly drift = new DriftDetector();

  public readonly prevPosition = new THREE.Vector3();
  public readonly currPosition = new THREE.Vector3();
  public readonly prevQuaternion = new THREE.Quaternion();
  public readonly currQuaternion = new THREE.Quaternion();
  public readonly velocity = new THREE.Vector3();
  public readonly forwardDir = new THREE.Vector3(0, 0, -1);
  public readonly rightDir = new THREE.Vector3(1, 0, 0);
  public readonly upDir = new THREE.Vector3(0, 1, 0);

  public speed = 0; // m/s scalar
  public forwardSpeed = 0; // signed (+ forward, - reverse)
  public lateralSpeed = 0;
  public steerAngle = 0;
  public visualWheelSteerAngle = 0;
  public isReversing = false;
  public reverseDuration = 0;
  public isBraking = false;
  public isDriftMode = false;
  public driftBlend = 0;
  public driftSlipRad = 0;
  public driftExitBoostTimer = 0;
  public boost: Boost | null = null;
  public isGhost = false;
  /** On giant wheels: rolls over cars instead of into them */
  public isMonster = false;
  /** How much higher than usual the body stands on longer springs or rams, in metres */
  public stance = 0;
  /** Direction of the barrel roll (1 = right) and how far it has got (0..1); 0 = not rolling */
  public rollDirection = 0;
  public rollProgress = 0;
  public hasRollCage = false;
  public hasBulldozer = false;
  public hasPaddedBumper = false;
  /** How far the wheels are lifted at a place by what lies on the ground there. */
  public liftAt: (x: number, z: number) => number = () => 0;
  /** Whether the ground at a place is paved. Everywhere else the car is slower. */
  /** Local Knowledge: drives over a field as if it were a street */
  public isOffRoadCar = false;
  public isPavedAt: (x: number, z: number) => boolean = () => true;

  // Blinker state (§9.5)
  public blinker: BlinkerSide = 'off';
  public blinkerOnTime = 0;

  // Flip / reset tracking
  public upsideDownTimer = 0;
  public resetHoldTimer = 0;
  public distanceDriven = 0;

  /** Where the car stands with its parking brake on, or null while it is free to roll */
  private parkedAt: { x: number; z: number } | null = null;

  // Visual helpers
  public visualRoll = 0;
  public visualPitch = 0;
  private prevForwardSpeed = 0;
  private currentMass = 1200;
  private readonly preStepVel = new THREE.Vector3();
  private preStepSpin = 0;
  /** 1 right after a hard blow, 0 once the tires hold again */
  private stagger = 0;
  private hopGraceTimer = 0;
  private driftHeldTime = 0;
  private driftDirection = 0;

  constructor(
    private readonly physics: PhysicsWorld,
    public readonly vehicleStats: VehicleStats,
    private readonly heightMap: HeightMap,
    spawnPos = new THREE.Vector3(0, 1.5, 0),
    spawnYaw = 0
  ) {
    const cfg = vehicleStats.config;
    const bodyDesc = RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(spawnPos.x, spawnPos.y, spawnPos.z)
      .setRotation({ x: 0, y: Math.sin(spawnYaw * 0.5), z: 0, w: Math.cos(spawnYaw * 0.5) })
      .setLinearDamping(cfg.linearDamping)
      .setAngularDamping(cfg.angularDamping)
      .setSoftCcdPrediction(LOOK_AHEAD);

    this.body = physics.world.createRigidBody(bodyDesc);

    // Offset collider up slightly relative to rigid body center of mass -> lowers COM by ~0.4m
    const hull = carHull(cfg.chassisWidth * 0.5, cfg.chassisHeight * 0.5, cfg.chassisLength * 0.5, CORNER_CUT);
    const colDesc = RAPIER.ColliderDesc.convexHull(hull)!
      .setTranslation(0, -cfg.comOffsetY * 0.65, 0)
      .setMassProperties(cfg.mass, { x: 0, y: 0, z: 0 }, chassisInertia(cfg, cfg.mass), { x: 0, y: 0, z: 0, w: 1 })
      .setFriction(BODY_FRICTION)
      .setRestitution(BOUNCE)
      .setActiveEvents(RAPIER.ActiveEvents.CONTACT_FORCE_EVENTS)
      .setCollisionGroups(makeCollisionGroups(CG.PLAYER, PLAYER_NORMAL_FILTER));

    this.collider = physics.world.createCollider(colDesc, this.body);
    this.physics.registerTag(this.collider, { kind: 'player' });
    this.currentMass = cfg.mass;

    const zf = -cfg.wheelBaseHalfZ;
    const zr = cfg.wheelBaseHalfZ;
    const xl = -cfg.trackHalfX;
    const xr = cfg.trackHalfX;
    const ym = cfg.wheelMountY;

    this.wheels = [
      this.makeWheel('FL', true, true, xl, ym, zf),
      this.makeWheel('FR', true, false, xr, ym, zf),
      this.makeWheel('RL', false, true, xl, ym, zr),
      this.makeWheel('RR', false, false, xr, ym, zr),
    ];

    this.syncFromBody();
    this.prevPosition.copy(this.currPosition);
    this.prevQuaternion.copy(this.currQuaternion);
  }

  private makeWheel(
    name: WheelRuntime['name'],
    isFront: boolean,
    isLeft: boolean,
    x: number,
    y: number,
    z: number
  ): WheelRuntime {
    return {
      name,
      isFront,
      isLeft,
      localMount: new THREE.Vector3(x, y, z),
      grounded: false,
      compression: 0,
      prevCompression: 0,
      contactPoint: new THREE.Vector3(),
      contactNormal: new THREE.Vector3(0, 1, 0),
      steerAngle: 0,
      spinAngle: 0,
      slipAmount: 0,
      offRoad: false,
    };
  }

  get isBoosting(): boolean {
    return this.boost !== null;
  }

  setGhost(ghost: boolean): void {
    if (this.isGhost === ghost) return;
    this.isGhost = ghost;
    this.syncCollisions();
  }

  setMonster(monster: boolean): void {
    if (this.isMonster === monster) return;
    this.isMonster = monster;
    this.syncCollisions();
  }

  /** How much higher than usual the body stands above the road, in metres. */
  get bodyLift(): number {
    return this.stance + (this.isMonster ? MONSTER.lift : 0);
  }

  /** What a tyre covers of the road as the player sees it: its middle, and half its width in metres. */
  tyrePrint({ contactPoint: { x, z }, localMount }: WheelRuntime): { x: number; z: number; halfWidth: number } {
    if (!this.isMonster) return { x, z, halfWidth: HALF_TYRE };
    const out = Math.sign(localMount.x) * MONSTER.wheelX - localMount.x;
    return { x: x + this.rightDir.x * out, z: z + this.rightDir.z * out, halfWidth: MONSTER.halfTyre };
  }

  get isRolling(): boolean {
    return this.rollDirection !== 0;
  }

  /** Out of reach of other cars, but still solid to walls and lamp posts. */
  get isAboveTraffic(): boolean {
    return this.isMonster || this.rollDirection !== 0;
  }

  private syncCollisions(): void {
    const filter = this.isGhost
      ? PLAYER_GHOST_FILTER
      : this.isAboveTraffic
        ? PLAYER_ABOVE_TRAFFIC_FILTER
        : PLAYER_NORMAL_FILTER;
    this.collider.setCollisionGroups(makeCollisionGroups(CG.PLAYER, filter));
  }

  /** Throws the car sideways (1 = right, -1 = left) with a full turn around its long axis. */
  barrelRoll(direction: number): void {
    const v = this.body.linvel();
    const across = 9.5 * direction;
    this.hopGraceTimer = 0.25;
    this.body.setLinvel(
      { x: v.x + this.rightDir.x * across, y: Math.max(v.y, 4.6), z: v.z + this.rightDir.z * across },
      true
    );
    this.rollDirection = direction;
    this.rollProgress = 0;
    this.syncCollisions();
  }

  private tickBarrelRoll(dt: number): void {
    if (this.rollDirection === 0) return;
    this.rollProgress += dt / BARREL_ROLL_TIME;
    if (this.rollProgress < 1) return;
    this.rollDirection = 0;
    this.rollProgress = 0;
    this.syncCollisions();
  }

  cancelStunts(): void {
    this.rollDirection = 0;
    this.rollProgress = 0;
    this.isMonster = false;
    this.isGhost = false;
    this.syncCollisions();
  }

  /**
   * Throws the car back from what it has just hit: the wall took away part of its velocity, and
   * the bumper gives most of that back in the other direction.
   */
  bounceOff(): void {
    const v = this.body.linvel();
    const back = 0.75;
    const x = v.x + (v.x - this.preStepVel.x) * back;
    const z = v.z + (v.z - this.preStepVel.z) * back;
    this.body.setLinvel({ x, y: Math.max(v.y, 1.5), z }, true);
    this.syncFromBody();
  }

  /** Drives on after a hit, straight ahead and with this share of the speed it had before. */
  driveOn(share: number): void {
    const { x, z } = this.preStepVel;
    this.body.setLinvel({ x: x * share, y: this.body.linvel().y, z: z * share }, true);
    this.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
    this.syncFromBody();
  }

  /** Puts the car somewhere else, facing along (dirX, dirZ), without losing speed. */
  teleport(x: number, y: number, z: number, dirX: number, dirZ: number): void {
    const speed = Math.max(12, Math.hypot(this.velocity.x, this.velocity.z));
    this.setPositionAndYaw(x, y, z, Math.atan2(-dirX, -dirZ));
    this.body.setLinvel({ x: dirX * speed, y: 0, z: dirZ * speed }, true);
    this.syncFromBody();
  }

  /** The ground the car covers. `grow` widens it for giant wheels and close calls. */
  footprint(grow = 0): Footprint {
    const cfg = this.vehicleStats.config;
    const len = Math.max(0.001, Math.hypot(this.forwardDir.x, this.forwardDir.z));
    return {
      x: this.currPosition.x,
      z: this.currPosition.z,
      dirX: this.forwardDir.x / len,
      dirZ: this.forwardDir.z / len,
      halfWidth: cfg.chassisWidth * 0.5 + grow,
      halfLength: cfg.chassisLength * 0.5 + grow,
    };
  }

  /** Keeps the car from rolling downhill until the player first drives off or something pushes it. */
  park(): void {
    const p = this.body.translation();
    this.parkedAt = { x: p.x, z: p.z };
  }

  private holdWhileParked(throttle: number, brake: number): void {
    if (!this.parkedAt) return;
    const p = this.body.translation();
    if (throttle > 0.05 || brake > 0.05 || Math.hypot(p.x - this.parkedAt.x, p.z - this.parkedAt.z) > 0.15) {
      this.parkedAt = null;
      return;
    }
    const v = this.body.linvel();
    const w = this.body.angvel();
    this.body.setTranslation({ x: this.parkedAt.x, y: p.y, z: this.parkedAt.z }, true);
    this.body.setLinvel({ x: 0, y: v.y, z: 0 }, true);
    this.body.setAngvel({ x: w.x, y: 0, z: w.z }, true);
    this.velocity.set(0, v.y, 0);
  }

  setPositionAndYaw(x: number, y: number, z: number, yaw = 0): void {
    this.parkedAt = null;
    this.stagger = 0;
    this.body.setTranslation({ x, y, z }, true);
    this.body.setRotation(
      { x: 0, y: Math.sin(yaw * 0.5), z: 0, w: Math.cos(yaw * 0.5) },
      true
    );
    this.body.setLinvel({ x: 0, y: 0, z: 0 }, true);
    this.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
    this.upsideDownTimer = 0;
    this.resetHoldTimer = 0;
    this.isDriftMode = false;
    this.driftBlend = 0;
    this.driftSlipRad = 0;
    this.driftExitBoostTimer = 0;
    this.driftHeldTime = 0;
    this.driftDirection = 0;
    this.visualWheelSteerAngle = 0;
    this.syncFromBody();
    this.prevPosition.copy(this.currPosition);
    this.prevQuaternion.copy(this.currQuaternion);
  }

  resetUpright(): void {
    const pos = this.body.translation();
    const yaw = this.getYaw();
    this.setPositionAndYaw(pos.x, pos.y + 1.4, pos.z, yaw);
  }

  /**
   * Instantly turns the vehicle 180° around the world Y axis when moving slower than 10 km/h.
   * Returns true if the turnaround was executed, false if moving too fast.
   */
  turnAround180(): boolean {
    if (!canTurnAround180(this.speed)) {
      return false;
    }
    const rot = computeTurnAround180Quat(this.getYaw());
    const vel = this.body.linvel();
    this.body.setRotation(rot, true);
    this.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
    this.body.setLinvel({ x: 0, y: vel.y, z: 0 }, true);
    this.syncFromBody();
    this.prevQuaternion.copy(this.currQuaternion);
    this.forwardSpeed = this.velocity.dot(this.forwardDir);
    this.lateralSpeed = this.velocity.dot(this.rightDir);
    this.speed = this.velocity.length();
    return true;
  }

  /** Hydraulics hop (§10.3 #13: jump ~4m up). */
  hop(heightMeters = 4.0): void {
    const g = 9.81 * this.vehicleStats.config.airGravityMult;
    const vy = Math.sqrt(2 * g * heightMeters);
    const vel = this.body.linvel();
    this.hopGraceTimer = 0.25;
    this.body.setLinvel({ x: vel.x, y: Math.max(vel.y, vy), z: vel.z }, true);
  }

  /**
   * Keeps the car on a slope that is `rear` and `front` metres high under its axles at the end of
   * the step. The springs alone are too slow for a steep ramp: at speed the car would drive
   * straight through it.
   */
  climb(rear: number, front: number, dt: number): void {
    const cfg = this.vehicleStats.config;
    const sag = (cfg.mass * 9.81) / this.wheels.length / cfg.suspensionStiffness;
    const rideHeight = cfg.suspensionRestLength + cfg.wheelRadius - cfg.wheelMountY - sag;
    const below = (rear + front) * 0.5 + rideHeight - this.currPosition.y;
    // Flies over it, or comes from the side and drives underneath
    if (below < -0.3 || below > 0.8) return;
    const slope = (front - rear) / (cfg.wheelBaseHalfZ * 2);
    // Takes a third of what is missing with every step, so that the car does not jerk
    const catchUp = 0.33 / dt;
    const v = this.body.linvel();
    const lift = slope * this.velocity.dot(this.forwardDir) + below * catchUp;
    this.body.setLinvel({ x: v.x, y: Math.max(v.y, Math.min(lift, MAX_RAMP_LIFT)), z: v.z }, true);

    const spin = this.body.angvel();
    const noseUp = (Math.atan(slope) - Math.asin(this.forwardDir.y)) * catchUp;
    _omega.set(spin.x, spin.y, spin.z);
    _omega.addScaledVector(this.rightDir, noseUp - _omega.dot(this.rightDir));
    this.body.setAngvel({ x: _omega.x, y: _omega.y, z: _omega.z }, true);
  }

  get mass(): number {
    return this.currentMass;
  }

  /** Velocity captured right before the last physics step (the impact speed for contacts). */
  get preImpactVelocity(): THREE.Vector3 {
    return this.preStepVel;
  }

  /** Capture velocity right before Rapier steps so collision catapult spikes can be clamped. */
  capturePreStepVelocity(): void {
    const v = this.body.linvel();
    this.preStepVel.set(v.x, v.y, v.z);
    this.preStepSpin = this.body.angvel().y;
  }

  /** How the car moved right before the last physics step. */
  get preImpactMotion(): Motion {
    const { chassisWidth, inertiaLength } = this.vehicleStats.config;
    return {
      x: this.currPosition.x,
      z: this.currPosition.z,
      vx: this.preStepVel.x,
      vz: this.preStepVel.z,
      spin: this.preStepSpin,
      mass: this.currentMass,
      inertia: yawInertia(this.currentMass, chassisWidth, inertiaLength),
    };
  }

  /**
   * A blow that the driver feels: the tires let go for a moment and the body dips on its springs.
   * @param strength 0..1
   * @param dirX which way the blow pushes the car
   */
  takeBlow(strength: number, dirX: number, dirZ: number): void {
    this.stagger = Math.max(this.stagger, strength);
    const along = dirX * this.forwardDir.x + dirZ * this.forwardDir.z;
    const across = dirX * this.rightDir.x + dirZ * this.rightDir.z;
    // Stopped from the front the nose goes down; pushed to the right the car leans to the left
    this.visualPitch = THREE.MathUtils.clamp(this.visualPitch + along * strength * 0.17, -0.2, 0.2);
    this.visualRoll = THREE.MathUtils.clamp(this.visualRoll + across * strength * 0.17, -0.2, 0.2);
  }

  /**
   * Prevents Rapier depenetration or high-speed glancing impacts from catapulting the taxi
   * sky-high or flinging it far across the map.
   */
  clampPostStepVelocity(contacts: readonly CollisionContactEvent[] = []): void {
    const v = this.body.linvel();
    const eff = this.vehicleStats.getEffective(this.boost);

    const preHoriz = Math.hypot(this.preStepVel.x, this.preStepVel.z);
    let vx = v.x;
    let vy = v.y;
    let vz = v.z;
    let changed = false;

    // 1. However hard it stops, the car is not thrown back or aside any faster than this (depenetration catapult).
    // The stop itself stays as it is: part of the old speed would only drive the car into the wall again.
    if (preHoriz > 0.001) {
      const dirX = this.preStepVel.x / preHoriz;
      const dirZ = this.preStepVel.z / preHoriz;
      const along = vx * dirX + vz * dirZ;
      const across = vz * dirX - vx * dirZ;
      const limit = Math.max(16, preHoriz * 0.3);
      const newAlong = Math.max(along, -limit);
      const newAcross = THREE.MathUtils.clamp(across, -20, 20);
      if (newAlong !== along || newAcross !== across) {
        vx = dirX * newAlong - dirZ * newAcross;
        vz = dirZ * newAlong + dirX * newAcross;
        changed = true;
      }
    }

    // 2. A collision must never fling the car faster than its pre-impact speed (or topSpeed)
    const postHoriz = Math.hypot(vx, vz);
    const maxAllowedHoriz = Math.min(eff.topSpeed * 1.25, Math.max(preHoriz + 2.5, 16.0));
    if (postHoriz > maxAllowedHoriz && postHoriz > 0.001) {
      const s = maxAllowedHoriz / postHoriz;
      vx *= s;
      vz *= s;
      changed = true;
    }

    // 3. Cap sudden upward vertical launch from collisions (while still permitting ramp jumps & Hydraulics)
    let maxUpVel = this.hopGraceTimer <= 0 ? Math.min(14.5, Math.max(this.preStepVel.y + 3.0, 4.2)) : 16.5;
    // A vertical face must not launch the taxi. Leave landings on roofs and ramps alone.
    const sideHit = contacts.some(({ tagA, tagB, direction }) => {
      const other = tagA?.kind === 'player' ? tagB : tagB?.kind === 'player' ? tagA : null;
      return (other?.kind === 'traffic' || other?.kind === 'building') && Math.abs(direction.y) < 0.5;
    });
    if (sideHit) maxUpVel = Math.min(maxUpVel, Math.max(this.preStepVel.y, 0) + 0.8);
    if (vy > maxUpVel) {
      vy = maxUpVel;
      changed = true;
    }

    if (changed) {
      this.body.setLinvel({ x: vx, y: vy, z: vz }, true);
    }

    // 4. Clamp post-collision spin immediately
    const ang = this.body.angvel();
    const maxAng = this.vehicleStats.config.maxCollisionAngVel;
    const angMag = Math.hypot(ang.x, ang.y, ang.z);
    if (angMag > maxAng) {
      const s = maxAng / angMag;
      this.body.setAngvel({ x: ang.x * s, y: ang.y * s, z: ang.z * s }, true);
    }
  }

  /** Hitting someone takes a little speed off: they are carried along from now on (§7.2). */
  loseMomentumTo(mass: number): void {
    const vel = this.body.linvel();
    const keep = this.currentMass / (this.currentMass + mass);
    this.body.setLinvel({ x: vel.x * keep, y: vel.y, z: vel.z * keep }, true);
  }

  getYaw(): number {
    this.syncBasis();
    return Math.atan2(-this.forwardDir.x, -this.forwardDir.z);
  }

  toggleBlinker(side: 'left' | 'right'): BlinkerSide {
    if (this.blinker === side) {
      this.blinker = 'off';
      this.blinkerOnTime = 0;
    } else {
      this.blinker = side;
      this.blinkerOnTime = 0;
    }
    return this.blinker;
  }

  cancelBlinker(): void {
    this.blinker = 'off';
    this.blinkerOnTime = 0;
  }

  syncFromBody(): void {
    const t = this.body.translation();
    const r = this.body.rotation();
    const v = this.body.linvel();
    this.currPosition.set(t.x, t.y, t.z);
    this.currQuaternion.set(r.x, r.y, r.z, r.w);
    this.velocity.set(v.x, v.y, v.z);
    this.syncBasis();
  }

  private syncBasis(): void {
    this.forwardDir.copy(_fwd).applyQuaternion(this.currQuaternion).normalize();
    this.rightDir.copy(_right).applyQuaternion(this.currQuaternion).normalize();
    this.upDir.copy(_up).applyQuaternion(this.currQuaternion).normalize();
  }

  /** Share of the wheels on the ground that are off-road, 0 to 1. In the air it is 0. */
  get offRoadShare(): number {
    const grounded = this.wheels.filter((w) => w.grounded).length;
    return grounded === 0 ? 0 : this.wheels.filter((w) => w.offRoad).length / grounded;
  }

  /**
   * Share of top speed and acceleration that the ground leaves the car: two wheels on the verge cost
   * half as much as driving over a field. All wheels get the same share, or the car would pull
   * towards the verge.
   */
  private offRoadPull(): number {
    if (this.isOffRoadCar) return 1;
    return 1 - (1 - this.vehicleStats.config.offRoadMult) * this.offRoadShare;
  }

  /**
   * Run one fixed physics step before `physics.step()`.
   * Returns drift/airtime info + whether auto/manual reset occurred.
   */
  step(
    dt: number,
    input: InputState,
    options: { allowControl: boolean; boost: Boost | null }
  ): { driftOut: DriftEventsOut; autoReset: boolean; manualReset: boolean } {
    this.prevPosition.copy(this.currPosition);
    this.prevQuaternion.copy(this.currQuaternion);
    this.syncFromBody();

    const cfg = this.vehicleStats.config;
    const eff = this.vehicleStats.getEffective(options.boost);
    this.boost = options.boost;

    // Update dynamic mass if changed by powers (e.g. Bulldozer Bumper)
    if (Math.abs(eff.mass - this.currentMass) > 1) {
      this.collider.setMassProperties(
        eff.mass,
        { x: 0, y: 0, z: 0 },
        chassisInertia(cfg, eff.mass),
        { x: 0, y: 0, z: 0, w: 1 }
      );
      this.currentMass = eff.mass;
    }

    const needsSweep = this.velocity.length() > SWEEP_SPEED;
    if (needsSweep !== this.body.isCcdEnabled()) this.body.enableCcd(needsSweep);

    // Clamp excessive angular velocity from collisions (§5.1)
    const ang = this.body.angvel();
    const angMag = Math.hypot(ang.x, ang.y, ang.z);
    if (angMag > cfg.maxCollisionAngVel) {
      const s = cfg.maxCollisionAngVel / angMag;
      this.body.setAngvel({ x: ang.x * s, y: ang.y * s, z: ang.z * s }, true);
    }

    // Blinker auto-cancel timer
    if (this.hopGraceTimer > 0) this.hopGraceTimer = Math.max(0, this.hopGraceTimer - dt);
    this.stagger = Math.max(0, this.stagger - dt / STAGGER_TIME);
    this.tickBarrelRoll(dt);
    if (this.blinker !== 'off') {
      this.blinkerOnTime += dt;
      if (this.blinkerOnTime >= BALANCE.ruleBlinkerAutoCancelTime) {
        this.cancelBlinker();
      }
    }

    const throttle = options.allowControl ? input.throttle : 0;
    const brake = options.allowControl ? input.brake : 0;
    const steerInput = options.allowControl ? input.steer : 0;
    const handbrake = options.allowControl ? input.handbrake : false;
    this.holdWhileParked(throttle, brake);

    this.forwardSpeed = this.velocity.dot(this.forwardDir);
    this.lateralSpeed = this.velocity.dot(this.rightDir);
    this.speed = this.velocity.length();
    this.distanceDriven += this.speed * dt;

    // Reverse & brake logic (§5.1: below ~1 m/s with brake held -> reverse)
    if (brake > 0.1 && this.forwardSpeed <= 1.2) {
      this.isReversing = true;
      this.isBraking = false;
    } else if (throttle > 0.1 || this.forwardSpeed > 2.0) {
      this.isReversing = false;
      this.isBraking = brake > 0.1 && this.forwardSpeed > 0.5;
    } else {
      this.isBraking = brake > 0.1;
    }

    if (this.isReversing && this.forwardSpeed < -0.5) {
      this.reverseDuration += dt;
    } else {
      this.reverseDuration = 0;
    }

    // Drift Mode (Space): active when holding Space while driving forward (or kicking out a slide)
    const driftRequested = options.allowControl && handbrake && !this.isReversing;
    this.isDriftMode =
      driftRequested &&
      (this.forwardSpeed > 2.2 || (throttle > 0.1 && Math.abs(steerInput) > 0.1));

    // Smooth blend into/out of Drift Mode so grip & stance transitions feel silky
    const blendTarget = this.isDriftMode ? 1 : 0;
    const blendRate = this.isDriftMode ? 12 : 7.5;
    this.driftBlend = THREE.MathUtils.lerp(this.driftBlend, blendTarget, Math.min(1, dt * blendRate));

    // Signed slip angle: positive when tail is swung left (drifting right), matching steerInput > 0
    this.driftSlipRad =
      this.speed > 2.2
        ? Math.atan2(-this.lateralSpeed, Math.max(2.0, this.forwardSpeed))
        : 0;
    const absSlipDeg = Math.abs(THREE.MathUtils.radToDeg(this.driftSlipRad));

    if (this.isDriftMode && this.speed > 4.0) {
      if (Math.abs(steerInput) > 0.08) {
        this.driftDirection = Math.sign(steerInput);
      } else if (absSlipDeg < 6) {
        this.driftDirection = 0;
      }
      if (absSlipDeg >= 10) {
        this.driftHeldTime += dt;
      }
    } else {
      // Crisp arcade exit traction surge after releasing a clean sustained drift
      if (this.driftHeldTime >= 0.55 && this.forwardSpeed > 7 && brake < 0.1) {
        const bonusFrac = Math.min(1, (this.driftHeldTime - 0.55) / 1.2);
        this.driftExitBoostTimer = Math.max(
          this.driftExitBoostTimer,
          cfg.driftExitBoostDuration * (0.65 + 0.35 * bonusFrac)
        );
      }
      this.driftHeldTime = 0;
      if (this.driftBlend < 0.1) {
        this.driftDirection = 0;
      }
    }
    if (this.driftExitBoostTimer > 0) {
      this.driftExitBoostTimer = Math.max(0, this.driftExitBoostTimer - dt);
    }

    // Speed-dependent steering (generous lock in Drift Mode for tighter cornering)
    const speedFrac = Math.min(1, this.speed / cfg.steerFadeSpeed);
    // Beyond that speed the tires hold less and less steering, and too much of it would throw the car over
    const beyond = Math.min(1, cfg.steerFadeSpeed / Math.max(1, this.speed)) ** 2;
    const normalMaxSteerDeg =
      THREE.MathUtils.lerp(cfg.maxSteerDegLow, cfg.maxSteerDegHigh, Math.pow(speedFrac, 0.72)) *
      beyond *
      eff.steerMult;
    const driftMaxSteerDeg =
      THREE.MathUtils.lerp(cfg.driftMaxSteerDegLow, cfg.driftMaxSteerDegHigh, Math.pow(speedFrac, 0.62)) *
      eff.steerMult;
    const maxSteerDeg = THREE.MathUtils.lerp(normalMaxSteerDeg, driftMaxSteerDeg, this.driftBlend);
    const targetSteerRad = THREE.MathUtils.degToRad(-steerInput * maxSteerDeg);
    const steerStep = (this.isDriftMode ? cfg.steerSpeed * 1.35 : cfg.steerSpeed) * dt;
    this.steerAngle = THREE.MathUtils.lerp(this.steerAngle, targetSteerRad, Math.min(1, steerStep));

    // Visual front wheel steer: realistic counter-steer look during a sideways drift
    let targetVisualSteer = this.steerAngle;
    if (this.driftBlend > 0.15 && absSlipDeg > 10 && this.forwardSpeed > 4) {
      const counterSteer = THREE.MathUtils.clamp(this.driftSlipRad * 0.85, -0.68, 0.68);
      targetVisualSteer = THREE.MathUtils.lerp(
        this.steerAngle,
        counterSteer,
        this.driftBlend * Math.min(1, (absSlipDeg - 8) / 18)
      );
    }
    this.visualWheelSteerAngle = THREE.MathUtils.lerp(
      this.visualWheelSteerAngle,
      targetVisualSteer,
      Math.min(1, 14 * dt)
    );

    // True rigid-body local COM height (collider offset shifts Rapier COM upward)
    const localComY = this.body.localCom().y;
    // Off-road only the engine is weaker: steering and grip stay as they are at this speed.
    const pull = this.offRoadPull();
    const engineForce = eff.engineForce * pull;
    // The slower the car, the less friction holds it back. It grows with the square of the speed, like drag
    const friction = Math.min(1, (this.forwardSpeed / cfg.easyStartSpeed) ** 2);
    const easyStart = eff.easyStartForce * pull * (1 - friction);
    const reverseTopSpeed = eff.reverseTopSpeed * pull;
    const topSpeed = eff.topSpeed * pull;
    const massScale = eff.mass / cfg.mass;

    // Per-wheel contact (analytic HeightMap ground + Rapier raycast for ramps/structures)
    const rayLen = cfg.suspensionRestLength + cfg.wheelRadius;
    const downDir = _v1.copy(this.upDir).negate();
    let groundedCount = 0;
    let leftGrounded = 0;
    let rightGrounded = 0;
    _avgNormal.set(0, 0, 0);

    // Keep track of suspension compression per side for anti-roll
    const comps = [0, 0, 0, 0];

    for (let i = 0; i < this.wheels.length; i++) {
      const w = this.wheels[i];
      w.prevCompression = w.compression;
      w.steerAngle = w.isFront ? this.steerAngle : 0;

      // World mount point
      const mountWorld = _v2
        .copy(w.localMount)
        .applyQuaternion(this.currQuaternion)
        .add(this.currPosition);

      // 1. Exact analytic HeightMap ground contact (100% seam-free, zero trimesh edge glitches!)
      let hitToi = Infinity;
      let hitNormalX = 0;
      let hitNormalY = 1;
      let hitNormalZ = 0;
      let onRamp = false;

      if (downDir.y < -0.25) {
        const groundY =
          this.heightMap.sample(mountWorld.x, mountWorld.z) + this.liftAt(mountWorld.x, mountWorld.z);
        const toiGround = (mountWorld.y - groundY) / -downDir.y;
        if (toiGround >= 0 && toiGround <= rayLen) {
          hitToi = toiGround;
          const n = this.heightMap.sampleNormal(mountWorld.x, mountWorld.z);
          hitNormalX = n.x;
          hitNormalY = n.y;
          hitNormalZ = n.z;
        }
      }

      // 2. Also raycast against elevated structures / jump ramps (CG.STATIC_WORLD)
      const rampHit = this.physics.castRay(
        { x: mountWorld.x, y: mountWorld.y, z: mountWorld.z },
        { x: downDir.x, y: downDir.y, z: downDir.z },
        Math.min(rayLen, hitToi),
        WORLD_WHEEL_RAY_FILTER,
        this.body
      );
      if (rampHit && rampHit.toi < hitToi && rampHit.normal.y > 0.35) {
        hitToi = rampHit.toi;
        hitNormalX = rampHit.normal.x;
        hitNormalY = rampHit.normal.y;
        hitNormalZ = rampHit.normal.z;
        // A railway embankment is open ground, unlike roofs and ramps
        onRamp = this.physics.getTag(rampHit.collider.handle)?.kind !== 'ground';
      }

      if (hitToi <= rayLen) {
        w.grounded = true;
        groundedCount++;
        if (w.isLeft) leftGrounded++;
        else rightGrounded++;

        const dist = Math.max(0.05, hitToi - cfg.wheelRadius);
        const compression = Math.max(0, Math.min(cfg.suspensionRestLength, cfg.suspensionRestLength - dist));
        w.compression = compression;
        comps[i] = compression;

        w.contactPoint.copy(mountWorld).addScaledVector(downDir, hitToi);
        w.contactNormal.set(hitNormalX, hitNormalY, hitNormalZ);
        w.offRoad = !onRamp && !this.isPavedAt(w.contactPoint.x, w.contactPoint.z);
        _avgNormal.add(w.contactNormal);

        // Velocity at mount point = v + omega x r (smooth velocity-based damper, zero finite-diff chatter!)
        _rMount.subVectors(mountWorld, this.currPosition);
        _omega.set(ang.x, ang.y, ang.z);
        _mountVel.copy(_omega).cross(_rMount).add(this.velocity);

        // 1. Suspension spring + progressive bump stop + velocity damper force
        // Sliding sideways over the ground does not move the spring, although the body leans while it slides
        const alongGround = _groundRight.copy(this.rightDir).addScaledVector(w.contactNormal, -this.rightDir.dot(w.contactNormal)).normalize();
        const compVel = _mountVel.dot(alongGround) * alongGround.dot(this.upDir) - _mountVel.dot(this.upDir);
        const compRatio = compression / cfg.suspensionRestLength;
        let springK = cfg.suspensionStiffness * massScale;
        if (compRatio > 0.72) {
          const bumpOver = (compRatio - 0.72) / 0.28;
          springK *= 1 + bumpOver * bumpOver * 2.2;
        }
        const springF = Math.max(
          0,
          Math.min(
            cfg.maxSuspensionForce * massScale,
            springK * compression + cfg.suspensionDamping * massScale * compVel
          )
        );
        const fUp = _v3.copy(this.upDir).multiplyScalar(springF * dt);
        this.body.applyImpulseAtPoint(
          { x: fUp.x, y: fUp.y, z: fUp.z },
          { x: mountWorld.x, y: mountWorld.y, z: mountWorld.z },
          true
        );

        // Compute wheel world basis (steered for front wheels; neutralized during full drift to prevent front-tire snowplow braking)
        _wheelFwd.copy(this.forwardDir);
        _wheelRight.copy(this.rightDir);
        const effWheelSteer = w.isFront
          ? w.steerAngle * THREE.MathUtils.lerp(1.0, 0.15, this.driftBlend)
          : 0;
        if (Math.abs(effWheelSteer) > 0.0001) {
          _wheelFwd.applyAxisAngle(this.upDir, effWheelSteer);
          _wheelRight.applyAxisAngle(this.upDir, effWheelSteer);
        }

        // Velocity at contact point = v + omega x r
        _rVec.subVectors(w.contactPoint, this.currPosition);
        _omega.set(ang.x, ang.y, ang.z);
        _ptVel.copy(_omega).cross(_rVec).add(this.velocity);

        const wheelFwdVel = _ptVel.dot(_wheelFwd);
        const wheelLatVel = _ptVel.dot(_wheelRight);

        // 2. Lateral grip impulse (§5.1)
        // Normal mode: crisp grip with realistic sporty tire peak (~1.55G) so high-speed turns
        // feel weighty and naturally invite Drift Mode for tight corners.
        // Drift mode: low lateral slide damping so the car glides sideways cleanly without scrubbing speed!
        const normalCancel = Math.min(0.95, eff.grip * 0.36);
        const driftFrontCancel = Math.min(0.12, eff.grip * 0.042);
        const driftRearCancel = Math.min(0.08, eff.handbrakeGrip * 0.036);
        const driftCancel = w.isFront ? driftFrontCancel : driftRearCancel;
        const cancelFraction =
          THREE.MathUtils.lerp(normalCancel, driftCancel, this.driftBlend) * (1 - 0.75 * this.stagger);

        const wheelMassShare = eff.mass * 0.25;
        let latImpulseMag = -wheelLatVel * wheelMassShare * cancelFraction;
        // Cap per-wheel normal lateral force to crisp sporty arcade tire peak (~2.15G * grip)
        const maxWheelLatForce = eff.mass * 0.25 * 25.5 * Math.max(0.4, eff.grip);
        const maxWheelLatImp = maxWheelLatForce * dt * (1 - 0.65 * this.stagger);
        if (Math.abs(latImpulseMag) > maxWheelLatImp) {
          latImpulseMag = Math.sign(latImpulseMag) * maxWheelLatImp;
        }
        _latImpulse.copy(_wheelRight).multiplyScalar(latImpulseMag);
        // Apply strictly at true COM height (zero single-frame impulse tipping spikes!)
        _gripPoint
          .set(w.localMount.x, localComY, w.localMount.z)
          .applyQuaternion(this.currQuaternion)
          .add(this.currPosition);
        this.body.applyImpulseAtPoint(
          { x: _latImpulse.x, y: _latImpulse.y, z: _latImpulse.z },
          { x: _gripPoint.x, y: _gripPoint.y, z: _gripPoint.z },
          true
        );

        w.slipAmount = Math.min(
          1,
          Math.abs(wheelLatVel) / (this.isDriftMode ? 6.0 : 10) +
            (this.isDriftMode && !w.isFront && this.speed > 5 ? 0.55 : 0)
        );

        // 3. Longitudinal forces (drive / brake / reverse / coast drag — NO handbrake braking in Drift Mode!)
        const isDriven = cfg.driveType === 'AWD' || !w.isFront;
        const drivenShare = cfg.driveType === 'AWD' ? 0.25 : 0.5;
        let longForce = 0;

        if (this.isReversing && brake > 0.05) {
          if (this.forwardSpeed > -reverseTopSpeed) {
            const revFade = Math.max(0, 1 - Math.abs(this.forwardSpeed) / reverseTopSpeed);
            longForce -= eff.reverseForce * pull * brake * drivenShare * (0.35 + 0.65 * revFade);
          }
        } else {
          if (isDriven && throttle > 0.01) {
            const exitBoostActive = this.driftExitBoostTimer > 0 && !this.isDriftMode;
            const effectiveTop = exitBoostActive ? topSpeed * 1.05 : topSpeed;
            const speedRatio = Math.max(0, this.forwardSpeed / effectiveTop);
            if (speedRatio < 1.0) {
              const curve = Math.pow(1 - speedRatio * cfg.engineFade, cfg.engineFadePower);
              let driveExtra = 1.0;
              if (this.isDriftMode || this.drift.isDrifting) {
                driveExtra *= cfg.driftThrottleBoost;
              }
              if (exitBoostActive) {
                driveExtra *= cfg.driftExitBoostMult;
              }
              longForce += (engineForce * curve * driveExtra + easyStart) * throttle * drivenShare;
            }
          }
          if (brake > 0.05 && this.forwardSpeed > 0.2) {
            longForce -= eff.brakeForce * brake * 0.25;
          }
        }

        // Rolling resistance / gentle speed cap (lighter coast drag during Drift Mode so slides glide cleanly)
        if (throttle < 0.05 && brake < 0.05) {
          const coastScale = THREE.MathUtils.lerp(1.0, 0.35, this.driftBlend);
          longForce -= wheelFwdVel * eff.mass * cfg.coastDrag * coastScale * 0.25;
        }
        const topCap = this.driftExitBoostTimer > 0 ? topSpeed * 1.05 : topSpeed;
        if (this.forwardSpeed > topCap) {
          longForce -= (this.forwardSpeed - topCap) * eff.mass * 0.8 * 0.25;
        }

        if (Math.abs(longForce) > 0.01) {
          _imp.copy(_wheelFwd).multiplyScalar(longForce * dt);
          this.body.applyImpulseAtPoint(
            { x: _imp.x, y: _imp.y, z: _imp.z },
            { x: _gripPoint.x, y: _gripPoint.y, z: _gripPoint.z },
            true
          );
        }

        w.spinAngle += (wheelFwdVel / cfg.wheelRadius) * dt;
      } else {
        w.grounded = false;
        w.offRoad = false;
        w.compression = 0;
        w.slipAmount = 0;
        w.spinAngle += (this.forwardSpeed / cfg.wheelRadius) * dt * 0.5;
      }
    }

    // Anti-roll bars + normal-mode expressive suspension lean + drift-mode flat-stance leveler
    // Positive torque around forwardDir (-Z) lifts left (-X) and presses right (+X)
    if (groundedCount >= 1) {
      if (_avgNormal.lengthSq() > 0.001) {
        _avgNormal.normalize();
      } else {
        _avgNormal.copy(_up);
      }
      // Road-relative roll angle: positive when leaning right (right drops, left lifts)
      const rollAngle = Math.asin(Math.max(-1, Math.min(1, -this.rightDir.dot(_avgNormal))));
      const rollDeg = Math.abs(THREE.MathUtils.radToDeg(rollAngle));
      const rollRate =
        ang.x * this.forwardDir.x + ang.y * this.forwardDir.y + ang.z * this.forwardDir.z;

      const frontRollDiff = comps[0] - comps[1];
      const rearRollDiff = comps[2] - comps[3];

      // 1. Base anti-roll bar + smooth roll damping
      let antiRollTorque =
        (frontRollDiff + rearRollDiff) * cfg.antiRollStrength * massScale * dt -
        rollRate * eff.mass * 2.2 * dt;

      // 2. Normal mode: bounded centrifugal body-roll torque so turning visibly compresses outer springs
      //    and extends inner springs, while tapering off cleanly well before 2-wheeling can occur!
      if (this.driftBlend < 0.99 && groundedCount >= 3) {
        const normalWeight = 1 - this.driftBlend;
        const rollHeadroom = Math.max(0, 1 - rollDeg / Math.max(1, cfg.normalMaxRollDeg));
        // Outward centrifugal accel along rightDir is (+forwardSpeed * ang.y)
        const latG = THREE.MathUtils.clamp(this.forwardSpeed * ang.y, -19, 19);
        const leanTorque = latG * eff.mass * cfg.normalRollLeverArm * rollHeadroom * normalWeight * dt;
        antiRollTorque += leanTorque;

        // Progressive roll ceiling guard above 68% of normalMaxRollDeg -> never lifts inside wheels!
        const normalGuardStart = cfg.normalMaxRollDeg * 0.68;
        if (rollDeg > normalGuardStart) {
          const excessRad = THREE.MathUtils.degToRad(rollDeg - normalGuardStart);
          antiRollTorque +=
            (-Math.sign(rollAngle) * excessRad * 28000 * massScale -
              rollRate * eff.mass * 2.6) *
            dt *
            normalWeight;
        }
      }

      // 3. Drift Mode active flat-stance stabilizer: keeps chassis completely flat (zero tipping!)
      if (this.driftBlend > 0.01) {
        const driftLevelTorque =
          (-rollAngle * cfg.driftRollLevelingStrength * massScale -
            rollRate * eff.mass * 4.5) *
          dt *
          this.driftBlend;
        antiRollTorque += driftLevelTorque;
      }

      _rollVec.copy(this.forwardDir).multiplyScalar(antiRollTorque);
      this.body.applyTorqueImpulse({ x: _rollVec.x, y: _rollVec.y, z: _rollVec.z }, true);
    }

    // Downforce proportional to v^2 (§5.1) + extra flat-stance drift grip downforce
    if (groundedCount > 0) {
      const driftDownforceExtra = this.driftBlend * 1.8;
      const downforceSpeed = Math.min(this.speed, cfg.downforceMaxSpeed);
      const downforce = (cfg.downforceCoeff + driftDownforceExtra) * downforceSpeed * downforceSpeed;
      this.body.applyImpulse({ x: 0, y: -downforce * dt, z: 0 }, true);
    } else {
      // Airborne: extra gravity (x1.6) + air pitch/yaw control (§5.1)
      const extraGravity = (eff.airGravityMult - 1) * 9.81 * eff.mass;
      this.body.applyImpulse({ x: 0, y: -extraGravity * dt, z: 0 }, true);

      // The engine keeps half its pull, so a hop does not cost the speed it was made at
      const inAir = this.forwardSpeed / topSpeed;
      if (throttle > 0.01 && inAir < 1 && this.forwardDir.y < 0.6) {
        const fade = Math.pow(1 - Math.max(0, inAir) * cfg.engineFade, cfg.engineFadePower);
        const len = Math.max(0.1, Math.hypot(this.forwardDir.x, this.forwardDir.z));
        const thrust = (engineForce * throttle * cfg.airThrust * fade * dt) / len;
        this.body.applyImpulse({ x: this.forwardDir.x * thrust, y: 0, z: this.forwardDir.z * thrust }, true);
      }

      if (options.allowControl) {
        const yawT = -steerInput * cfg.airYawTorque * dt;
        const pitchT = (throttle - brake) * cfg.airPitchTorque * dt;
        _torque
          .set(0, 0, 0)
          .addScaledVector(this.upDir, yawT)
          .addScaledVector(this.rightDir, -pitchT * 0.6);
        this.body.applyTorqueImpulse({ x: _torque.x, y: _torque.y, z: _torque.z }, true);
      }
    }

    // Drift Mode corner carving + slip-angle stabilization & normal turning assist
    if (groundedCount >= 2 && this.speed > 3.2) {
      const curYawRate = ang.y;
      // Approximate yaw moment of inertia of the chassis cuboid so yaw tracking overcomes angularDamping cleanly
      const yawInertia =
        (eff.mass * (cfg.chassisWidth * cfg.chassisWidth + cfg.inertiaLength * cfg.inertiaLength)) / 12;

      if (this.driftBlend > 0.05) {
        const horizSpeed = Math.hypot(this.velocity.x, this.velocity.z);
        const driftSpeedScale = Math.min(1, horizSpeed / 9.5);
        // Target sideways drift angle: iconic 26..34 deg tail-out slide, controllable via counter-steer
        let targetSlipDeg = 0;
        if (Math.abs(steerInput) > 0.05) {
          targetSlipDeg = steerInput * cfg.driftTargetSlipDeg * (0.78 + 0.22 * driftSpeedScale);
        } else if (this.driftDirection !== 0 && absSlipDeg > 6) {
          targetSlipDeg = this.driftDirection * cfg.driftTargetSlipDeg * 0.45 * driftSpeedScale;
        }
        const targetSlipRad = THREE.MathUtils.degToRad(targetSlipDeg);

        // Coupled cornering angular rate cornerOmega: BOTH velocity trajectory and car heading
        // rotate together (offset by targetSlipRad), giving ~40-45% smaller turn radius + zero spin-out!
        const turnInput =
          Math.abs(steerInput) > 0.05
            ? steerInput
            : this.driftDirection * 0.35 * Math.min(1, absSlipDeg / 20);
        const cornerOmega =
          turnInput *
          THREE.MathUtils.lerp(2.25, 1.08, Math.pow(speedFrac, 0.72)) *
          eff.steerMult *
          Math.min(1, horizSpeed / 7.5);

        // Velocity vector carving: curves velocity tightly around the apex with zero speed loss & zero roll!
        if (horizSpeed > 3.5 && Math.abs(cornerOmega) > 0.01) {
          // Right-of-velocity unit vector on XZ plane: (-vz, 0, vx) / horizSpeed
          const rx = -this.velocity.z / horizSpeed;
          const rz = this.velocity.x / horizSpeed;
          const carveAccel =
            horizSpeed *
            cornerOmega *
            cfg.driftCarveAssist *
            Math.max(0.75, eff.grip);
          _carveImp.set(rx, 0, rz).multiplyScalar(carveAccel * eff.mass * dt * this.driftBlend);
          this.body.applyImpulse({ x: _carveImp.x, y: 0, z: _carveImp.z }, true);
        }

        // Heading yaw controller with angular-damping feed-forward so yaw locks cleanly to cornerOmega + slip target
        const slipError = targetSlipRad - this.driftSlipRad;
        const desiredYawRate = -cornerOmega - slipError * 4.5;
        const yawAccel =
          (desiredYawRate - curYawRate) * cfg.driftYawAssist * 2.2 +
          desiredYawRate * cfg.angularDamping;
        this.body.applyTorqueImpulse(
          {
            x: 0,
            y: yawAccel * yawInertia * dt * this.driftBlend,
            z: 0,
          },
          true
        );

        // Gentle drift cornering speed management: prevents snowplow bogging under throttle
        // while keeping high-speed drifts controllable and exciting!
        if (horizSpeed > 4 && horizSpeed < topSpeed * 0.9) {
          const slipRatio = Math.min(1, absSlipDeg / 28);
          const throttleFactor = throttle > 0.1 ? throttle : 0.22;
          const momentumBoost =
            eff.slideForce * pull * throttleFactor * slipRatio * this.driftBlend;
          const vxN = this.velocity.x / horizSpeed;
          const vzN = this.velocity.z / horizSpeed;
          this.body.applyImpulse(
            { x: vxN * momentumBoost * dt, y: 0, z: vzN * momentumBoost * dt },
            true
          );
        }
      }

      if (this.driftBlend < 0.95) {
        const normalWeight = 1 - this.driftBlend;
        if (Math.abs(steerInput) > 0.05) {
          // Crisp speed-tapered arcade normal cornering (larger turn radius than Drift Mode)
          const normalMaxYaw = THREE.MathUtils.lerp(1.25, 0.65, Math.pow(speedFrac, 0.68));
          const normalTargetYaw = -steerInput * normalMaxYaw * eff.steerMult * Math.min(1, this.speed / 9.5);
          const yawAccel =
            (normalTargetYaw - curYawRate) * 2.4 + normalTargetYaw * cfg.angularDamping * 0.65;
          this.body.applyTorqueImpulse({ x: 0, y: yawAccel * yawInertia * dt * normalWeight, z: 0 }, true);
        } else if (absSlipDeg > 3.5) {
          // Clean straightening out when exiting a drift with neutral steering (zero tank-slapper!)
          const straightenYaw = (-this.driftSlipRad * 3.0 - curYawRate * 1.4) * (1 - 0.7 * this.stagger);
          this.body.applyTorqueImpulse(
            { x: 0, y: straightenYaw * yawInertia * 0.85 * dt * normalWeight, z: 0 },
            true
          );
        }
      }
    }

    // Self-righting torque past 24 deg roll (§5.1) and Roll Cage (#19)
    const upDot = this.upDir.y; // cos(tilt)
    const tiltDeg = THREE.MathUtils.radToDeg(Math.acos(Math.max(-1, Math.min(1, upDot))));
    if (this.hasRollCage && tiltDeg > 42) {
      // Roll Cage: never flips, instant gentle uprighting
      _axis.crossVectors(this.upDir, _up);
      if (_axis.lengthSq() > 0.0001) {
        _axis.normalize();
        const strength = cfg.selfRightingTorque * 2.5 * dt;
        this.body.applyTorqueImpulse(
          { x: _axis.x * strength, y: _axis.y * strength, z: _axis.z * strength },
          true
        );
      }
    } else if (tiltDeg > cfg.selfRightingAngleDeg) {
      _axis.crossVectors(this.upDir, _up);
      if (_axis.lengthSq() > 0.0001) {
        _axis.normalize();
        const factor = Math.min(1.5, (tiltDeg - cfg.selfRightingAngleDeg) / 40);
        const strength = cfg.selfRightingTorque * factor * dt;
        this.body.applyTorqueImpulse(
          { x: _axis.x * strength, y: _axis.y * strength, z: _axis.z * strength },
          true
        );
      }
    }

    // Upside-down auto-reset (§5.1: > 2s upside down)
    let autoReset = false;
    if (upDot < 0.25 && this.speed < 4) {
      this.upsideDownTimer += dt;
      if (this.hasRollCage || this.upsideDownTimer >= BALANCE.autoFlipTimeout) {
        this.resetUpright();
        autoReset = !this.hasRollCage; // Roll Cage reset is free (no penalty)
      }
    } else {
      this.upsideDownTimer = 0;
    }

    // Manual reset (hold R for 1s)
    let manualReset = false;
    if (options.allowControl && input.resetCar) {
      this.resetHoldTimer += dt;
      if (this.resetHoldTimer >= BALANCE.resetHoldTime) {
        this.resetUpright();
        manualReset = true;
      }
    } else {
      this.resetHoldTimer = 0;
    }

    // Visual body roll & pitch:
    // - Normal mode: lively visible suspension lean & squat/dive feedback
    // - Drift mode: completely flat (zero visual roll) for planted drift-car stance
    const accelG = (this.forwardSpeed - this.prevForwardSpeed) / Math.max(0.001, dt);
    this.prevForwardSpeed = this.forwardSpeed;
    const targetPitch = THREE.MathUtils.clamp(-accelG * 0.0055, -0.085, 0.085);
    const normalVisualRoll = THREE.MathUtils.clamp(
      steerInput * Math.min(1, this.speed / 22) * 0.065 + this.lateralSpeed * 0.0025,
      -0.08,
      0.08
    );
    const targetRoll = normalVisualRoll * (1 - this.driftBlend);
    this.visualPitch = THREE.MathUtils.lerp(this.visualPitch, targetPitch, Math.min(1, dt * 8));
    this.visualRoll = THREE.MathUtils.lerp(
      this.visualRoll,
      targetRoll,
      Math.min(1, dt * (this.isDriftMode ? 14 : 8))
    );

    // Drift & airtime tracking
    const driftOut = this.drift.update({
      groundedWheels: groundedCount,
      leftGrounded,
      rightGrounded,
      speed: this.speed,
      forwardSpeed: this.forwardSpeed,
      lateralSpeed: this.lateralSpeed,
      yawRate: ang.y,
      altitude: this.currPosition.y,
      posY: this.currPosition.y,
      dt,
    });

    return { driftOut, autoReset, manualReset };
  }

  getInterpolatedTransform(alpha: number, outPos: THREE.Vector3, outQuat: THREE.Quaternion): void {
    outPos.lerpVectors(this.prevPosition, this.currPosition, alpha);
    outQuat.slerpQuaternions(this.prevQuaternion, this.currQuaternion, alpha);
  }
}
