import * as THREE from 'three';
import { CAMERA_RAY_FILTER } from '../physics/collisionGroups';
import { PhysicsWorld } from '../physics/PhysicsWorld';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import type { Rumble } from '../vehicle/Rumble';

// How quickly the camera closes in on its target, per second
const TURN_RATE = 8.0;
const POSITION_RATE = 15.1;
const LOOK_RATE = 18.3;

// A phone held upright shows a narrow slice of the street, which the taxi would fill.
// From a square screen to this width / height, the camera backs off to PORTRAIT_DISTANCE times as far.
const PORTRAIT_ASPECT = 0.6;
const PORTRAIT_DISTANCE = 1.6;

// With a wall right behind the taxi there is no room to back off, so on an upright screen the
// camera climbs by up to this angle (radians) and looks down on the taxi instead
const MAX_CLIMB = 0.55;
const CLIMB_RATE = 4.0;

/** How a crash throws the view about: m/s at the start, and the spring that pulls it back */
const KICK_SPEED = 13;
const KICK_STIFFNESS = 190;
const KICK_DRAG = 13;

// How far rough ground shakes the view: metres up and down, and radians nodding and to the sides.
// It goes on for as long as the taxi is off-road, so it is much weaker than the shake of a crash
const RUMBLE = { bounce: 0.05, pitch: 0.009, roll: 0.01 };

/** 0 on a square or wide screen, 1 on a phone held upright */
function portraitness(aspect: number): number {
  return THREE.MathUtils.clamp((1 - aspect) / (1 - PORTRAIT_ASPECT), 0, 1);
}

/** How many times farther than on a wide screen the camera stays from the taxi */
export function portraitDistance(aspect: number): number {
  return 1 + (PORTRAIT_DISTANCE - 1) * portraitness(aspect);
}

/**
 * Eases `current` toward a moving target that went from `from` to `to` during this frame.
 *
 * Easing toward `to` alone would treat the target as if it had stood there for the whole frame,
 * so the distance the camera trails behind would depend on the frame's length. At top speed
 * that made the taxi jump toward and away from the camera whenever frame times were uneven.
 * This is the exact solution for a target moving evenly through the frame: the trailing
 * distance is speed / rate, whatever the frame rate.
 */
function follow(current: THREE.Vector3, from: THREE.Vector3, to: THREE.Vector3, rate: number, dt: number): void {
  if (dt <= 0) return;
  const keep = Math.exp(-rate * dt);
  const trail = (1 - keep) / (rate * dt);
  current.sub(from).multiplyScalar(keep).add(to).addScaledVector(to, -trail).addScaledVector(from, trail);
}

/**
 * Spring-damped chase camera (§5.5):
 * - ~6.5m back, ~2.5m up, looks ahead along velocity
 * - Dynamic FOV 65..80 deg (+ boost kick)
 * - Raycast pull-in against buildings
 * - Smooth swing when reversing > 2s, instant look-back key
 * - Shake on impacts, and a lighter one all the while the taxi is off-road
 * - Rises by `raise` metres for a taller taxi, and backs off by `retreat` metres for a queue behind it
 * - Farther away on an upright screen, and higher up where a wall leaves no room for that
 */
export class ChaseCamera {
  private readonly currentPos = new THREE.Vector3(0, 6, 12);
  private readonly currentLook = new THREE.Vector3(0, 1, 0);
  private readonly smoothedDir = new THREE.Vector3(0, 0, -1);

  // Where the targets were in the previous frame; unset after a snap
  private readonly prevDir = new THREE.Vector3();
  private readonly prevIdealPos = new THREE.Vector3();
  private readonly prevLookTarget = new THREE.Vector3();
  private hasPrevTargets = false;

  private raised = 0;
  private retreated = 0;
  private climb = 0;
  private shakeIntensity = 0;
  private shakeTimer = 0;
  private shakeDuration = 0.2;
  /** Thrown forward by a crash, and on its way back */
  private readonly thrown = new THREE.Vector3();
  private readonly thrownVelocity = new THREE.Vector3();
  public shakeEnabled = true;
  /** What rough ground does to the taxi */
  public rumble: Rumble | null = null;

  private orbitYaw = 0;
  private orbitPitch = 0;
  private orbitIdleTimer = 0;
  private dragPointerId: number | null = null;
  private lastDragX = 0;
  private lastDragY = 0;

  private readonly tmpPos = new THREE.Vector3();
  private readonly tmpQuat = new THREE.Quaternion();
  private readonly tmpFwd = new THREE.Vector3();
  private readonly desiredDir = new THREE.Vector3();
  private readonly velDir = new THREE.Vector3();
  private readonly activeDir = new THREE.Vector3();
  private readonly pivot = new THREE.Vector3();
  private readonly idealPos = new THREE.Vector3();
  private readonly rayVec = new THREE.Vector3();
  private readonly rayDir = new THREE.Vector3();
  private readonly lookTarget = new THREE.Vector3();
  private readonly shakeOffset = new THREE.Vector3();

  constructor(
    public readonly camera: THREE.PerspectiveCamera,
    private readonly physics: PhysicsWorld
  ) {
    this.camera.fov = 65;
    this.camera.updateProjectionMatrix();
    this.bindPointerOrbit();
  }

  private bindPointerOrbit(): void {
    if (typeof document === 'undefined') return;
    const canvas = document.getElementById('game-canvas');
    if (!canvas) return;

    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    canvas.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 && e.button !== 2) return;
      this.dragPointerId = e.pointerId;
      this.lastDragX = e.clientX;
      this.lastDragY = e.clientY;
    });
    window.addEventListener('pointermove', (e) => {
      if (e.pointerId !== this.dragPointerId) return;
      const dx = e.clientX - this.lastDragX;
      const dy = e.clientY - this.lastDragY;
      this.lastDragX = e.clientX;
      this.lastDragY = e.clientY;
      this.orbitYaw -= dx * 0.0065;
      this.orbitPitch = Math.max(-0.25, Math.min(0.75, this.orbitPitch + dy * 0.0045));
      this.orbitIdleTimer = 0;
    });
    const endDrag = (e: PointerEvent) => {
      if (e.pointerId === this.dragPointerId) {
        this.dragPointerId = null;
      }
    };
    window.addEventListener('pointerup', endDrag);
    window.addEventListener('pointercancel', endDrag);
  }

  snapToVehicle(vehicle: ArcadeVehicle): void {
    vehicle.syncFromBody();
    this.orbitYaw = 0;
    this.orbitPitch = 0;
    this.orbitIdleTimer = 0;
    const distance = portraitDistance(this.camera.aspect);
    const back = vehicle.forwardDir.clone().negate();
    this.smoothedDir.copy(vehicle.forwardDir);
    this.currentPos
      .copy(vehicle.currPosition)
      .addScaledVector(back, 6.8 * distance)
      .add(new THREE.Vector3(0, 2.7 * distance, 0));
    this.currentLook.copy(vehicle.currPosition).addScaledVector(vehicle.forwardDir, 4);
    this.hasPrevTargets = false;
    this.thrown.set(0, 0, 0);
    this.thrownVelocity.set(0, 0, 0);
    this.camera.position.copy(this.currentPos);
    this.camera.lookAt(this.currentLook);
  }

  addShake(intensity: number, duration = 0.25): void {
    if (!this.shakeEnabled) return;
    if (intensity >= this.shakeIntensity) {
      this.shakeIntensity = Math.min(1.6, intensity);
      this.shakeDuration = Math.max(0.08, duration);
      this.shakeTimer = this.shakeDuration;
    }
  }

  /** Throws the view this way (a unit vector) and lets it swing back. `strength` 0..1 */
  kick(dirX: number, dirZ: number, strength: number): void {
    if (!this.shakeEnabled) return;
    this.thrownVelocity.x += dirX * strength * KICK_SPEED;
    this.thrownVelocity.z += dirZ * strength * KICK_SPEED;
    this.thrownVelocity.y -= strength * KICK_SPEED * 0.25;
    this.thrownVelocity.clampLength(0, KICK_SPEED);
  }

  private swingBack(dt: number): void {
    const steps = Math.max(1, Math.ceil(dt * 240));
    const h = dt / steps;
    for (let i = 0; i < steps; i++) {
      this.thrownVelocity.addScaledVector(this.thrown, -KICK_STIFFNESS * h).multiplyScalar(Math.max(0, 1 - KICK_DRAG * h));
      this.thrown.addScaledVector(this.thrownVelocity, h);
    }
  }

  /** Free distance from the pivot on the taxi toward `target`; the whole distance if nothing is in between */
  private roomToward(target: THREE.Vector3, vehicle: ArcadeVehicle): number {
    const { pivot } = this;
    const rayDir = this.rayDir.subVectors(target, pivot);
    const dist = rayDir.length();
    if (dist <= 0.2) return dist;
    rayDir.divideScalar(dist);
    const hit = this.physics.castRay(
      { x: pivot.x, y: pivot.y, z: pivot.z },
      { x: rayDir.x, y: rayDir.y, z: rayDir.z },
      dist,
      CAMERA_RAY_FILTER,
      vehicle.body
    );
    return hit ? Math.min(dist, hit.toi) : dist;
  }

  update(
    vehicle: ArcadeVehicle,
    alpha: number,
    dt: number,
    lookBack: boolean,
    cameraLeft = false,
    cameraRight = false,
    isDrivingInput = false,
    raise = 0,
    retreat = 0
  ): void {
    vehicle.getInterpolatedTransform(alpha, this.tmpPos, this.tmpQuat);
    this.tmpFwd.set(0, 0, -1).applyQuaternion(this.tmpQuat);
    this.tmpFwd.y = 0;
    if (this.tmpFwd.lengthSq() > 0.001) {
      this.tmpFwd.normalize();
    } else {
      this.tmpFwd.set(0, 0, -1);
    }

    // Blend heading toward velocity when moving fast so drifts feel cinematic
    const desiredDir = this.desiredDir.copy(this.tmpFwd);
    const horizSpeed = Math.hypot(vehicle.velocity.x, vehicle.velocity.z);
    if (horizSpeed > 6 && !vehicle.isReversing) {
      const velDir = this.velDir.set(vehicle.velocity.x, 0, vehicle.velocity.z).normalize();
      const velBlend = THREE.MathUtils.lerp(0.35, 0.54, vehicle.driftBlend);
      desiredDir.lerp(velDir, velBlend).normalize();
    } else if (vehicle.reverseDuration > 2.0) {
      desiredDir.negate();
    }

    if (!this.hasPrevTargets) this.prevDir.copy(desiredDir);
    follow(this.smoothedDir, this.prevDir, desiredDir, TURN_RATE, dt);
    this.smoothedDir.normalize();
    this.prevDir.copy(desiredDir);

    // Two-button camera rotation + auto-reset shortly after continuing to ride
    const rotInput = (cameraRight ? 1 : 0) - (cameraLeft ? 1 : 0);
    if (rotInput !== 0) {
      this.orbitYaw -= rotInput * 2.2 * dt;
      this.orbitIdleTimer = 0;
    } else if (this.dragPointerId === null && (Math.abs(this.orbitYaw) > 0.001 || Math.abs(this.orbitPitch) > 0.001)) {
      if (horizSpeed > 2.5 || isDrivingInput) {
        this.orbitIdleTimer += dt;
        if (this.orbitIdleTimer >= 1.1) {
          const decay = Math.exp(-5.5 * dt);
          this.orbitYaw *= decay;
          this.orbitPitch *= decay;
          if (Math.abs(this.orbitYaw) < 0.002) this.orbitYaw = 0;
          if (Math.abs(this.orbitPitch) < 0.002) this.orbitPitch = 0;
        }
      }
    }

    if (lookBack) {
      this.orbitYaw = 0;
      this.orbitPitch = 0;
    }

    const activeDir = lookBack
      ? this.activeDir.copy(this.tmpFwd).negate()
      : this.activeDir.copy(this.smoothedDir);
    if (!lookBack && Math.abs(this.orbitYaw) > 0.0005) {
      const cosY = Math.cos(this.orbitYaw);
      const sinY = Math.sin(this.orbitYaw);
      const ox = activeDir.x * cosY - activeDir.z * sinY;
      const oz = activeDir.x * sinY + activeDir.z * cosY;
      activeDir.x = ox;
      activeDir.z = oz;
    }

    this.raised += (raise - this.raised) * (1 - Math.exp(-6 * dt));
    this.retreated += (retreat - this.retreated) * (1 - Math.exp(-2 * dt));
    const distance = portraitDistance(this.camera.aspect);
    const baseBack = (6.7 + this.raised * 0.65 + this.retreated) * distance;
    const baseUp = (2.6 + this.retreated * 0.45) * distance;
    const backDist = baseBack * Math.cos(this.orbitPitch);
    const upHeight = baseUp + baseBack * Math.sin(this.orbitPitch);
    const pivot = this.pivot.set(this.tmpPos.x, this.tmpPos.y + 1.35, this.tmpPos.z);
    const idealPos = this.idealPos
      .copy(pivot)
      .addScaledVector(activeDir, -backDist);
    idealPos.y += upHeight - 1.35 + this.raised;

    // Raycast from car to ideal camera position to prevent building clipping (§5.5)
    let room = this.roomToward(idealPos, vehicle);
    const portrait = portraitness(this.camera.aspect);
    if (portrait > 0) {
      const wanted = pivot.distanceTo(idealPos);
      const lack = THREE.MathUtils.clamp((2 * (wanted - room)) / wanted, 0, 1);
      const climb = MAX_CLIMB * portrait * lack;
      this.climb = this.hasPrevTargets ? this.climb + (climb - this.climb) * (1 - Math.exp(-CLIMB_RATE * dt)) : climb;
    } else {
      this.climb = 0;
    }
    if (this.climb > 0.001) {
      const wanted = pivot.distanceTo(idealPos);
      const pitch = Math.min(1.3, Math.asin((idealPos.y - pivot.y) / wanted) + this.climb);
      idealPos.copy(pivot).addScaledVector(activeDir, -wanted * Math.cos(pitch));
      idealPos.y += wanted * Math.sin(pitch);
      room = this.roomToward(idealPos, vehicle);
    }
    const rayVec = this.rayVec.subVectors(idealPos, pivot);
    if (room < rayVec.length()) idealPos.copy(pivot).add(rayVec.setLength(Math.max(1.8, room - 0.45)));

    if (lookBack) {
      this.currentPos.copy(idealPos);
    } else {
      if (!this.hasPrevTargets) this.prevIdealPos.copy(idealPos);
      follow(this.currentPos, this.prevIdealPos, idealPos, POSITION_RATE, dt);
    }
    this.prevIdealPos.copy(idealPos);

    // Look ahead of car along velocity
    const lookTarget = this.lookTarget.set(this.tmpPos.x, this.tmpPos.y + 1.15 + this.raised * 0.45, this.tmpPos.z);
    const lookAhead = 4.5 + Math.min(5, horizSpeed * 0.14);
    lookTarget.addScaledVector(activeDir, lookAhead * (1 - (0.2 * this.climb) / MAX_CLIMB));

    if (lookBack) {
      this.currentLook.copy(lookTarget);
    } else {
      if (!this.hasPrevTargets) this.prevLookTarget.copy(lookTarget);
      follow(this.currentLook, this.prevLookTarget, lookTarget, LOOK_RATE, dt);
    }
    this.prevLookTarget.copy(lookTarget);
    this.hasPrevTargets = true;

    // Camera shake
    const shakeOffset = this.shakeOffset.set(0, 0, 0);
    if (this.shakeTimer > 0 && this.shakeEnabled) {
      this.shakeTimer = Math.max(0, this.shakeTimer - dt);
      const decay = this.shakeTimer / this.shakeDuration;
      const amp = this.shakeIntensity * decay * 0.45;
      shakeOffset.set(
        (Math.random() - 0.5) * amp,
        (Math.random() - 0.5) * amp,
        (Math.random() - 0.5) * amp
      );
      if (this.shakeTimer <= 0) this.shakeIntensity = 0;
    }

    this.swingBack(dt);
    this.camera.position.copy(this.currentPos).add(shakeOffset).add(this.thrown);
    this.camera.lookAt(this.currentLook);
    if (this.rumble && this.shakeEnabled) {
      this.camera.position.y += this.rumble.bounce * RUMBLE.bounce;
      this.camera.rotateX(this.rumble.pitch * RUMBLE.pitch);
      this.camera.rotateZ(this.rumble.roll * RUMBLE.roll);
    }

    // Dynamic FOV 65..80 (+6 boost kick, subtle +3 drift & exit-surge widen)
    const speedNorm = Math.min(1, vehicle.speed / 45);
    const driftFov = vehicle.driftBlend * Math.min(1, vehicle.speed / 16) * 3.0;
    const exitFov = vehicle.driftExitBoostTimer > 0 && !vehicle.isDriftMode ? 2.5 : 0;
    const targetFov = 65 + speedNorm * 15 + (vehicle.isBoosting ? 6 : 0) + driftFov + exitFov;
    if (Math.abs(this.camera.fov - targetFov) > 0.05) {
      this.camera.fov = THREE.MathUtils.lerp(this.camera.fov, targetFov, Math.min(1, dt * 7));
      this.camera.updateProjectionMatrix();
    }
  }
}
