import * as THREE from 'three';
import { ArcadeVehicle } from '../ArcadeVehicle';
import { Swing } from './Swing';

/** Seconds over which the taxi's acceleration is averaged: its speed only changes once per physics step. */
const SMOOTHING = 0.06;

/** Leaning forwards and backwards (around X) and to the sides (around Z), in radians. */
class Lean {
  public readonly x: Swing;
  public readonly z: Swing;

  constructor(frequency: number, damping: number) {
    this.x = new Swing(frequency, damping);
    this.z = new Swing(frequency, damping);
  }
}

/** Something on its own feet that is strapped to the bodywork. */
class Stand extends Lean {
  /** Share of its height it is squashed (below 0) or stretched by */
  public readonly squash: Swing;

  constructor(frequency: number) {
    super(frequency, 0.16);
    this.squash = new Swing(frequency * 1.7, 0.2);
  }
}

/**
 * How everything that is loose on the taxi answers to accelerating, braking, bends and landings.
 * A handful of springs serves all parts; neighbours use different ones, so they do not move in step.
 */
export class Sway {
  /** Metres per second², seen from the driver's seat: to the right, up and backwards */
  public readonly pull = new THREE.Vector3();
  public readonly stands = [new Stand(2.4), new Stand(3.1), new Stand(2.7), new Stand(3.6)];
  /** What dangles on a string */
  public readonly dangle = new Lean(1.15, 0.1);
  /** Antennas and tails */
  public readonly whip = new Lean(2.0, 0.09);
  /** Something that slides on a tray, in metres */
  public readonly slide = new Lean(1.6, 0.35);
  private readonly velocity = new THREE.Vector3();
  private readonly change = new THREE.Vector3();

  update(dt: number, vehicle: ArcadeVehicle): void {
    if (dt <= 0) return;
    this.change.subVectors(vehicle.velocity, this.velocity);
    // A teleport or a reset is not a push
    if (this.change.lengthSq() > 900) this.velocity.copy(vehicle.velocity);
    else this.velocity.addScaledVector(this.change, 1 - Math.exp(-dt / SMOOTHING));
    this.change.subVectors(vehicle.velocity, this.velocity).divideScalar(SMOOTHING).clampLength(0, 45);
    this.pull.set(
      this.change.dot(vehicle.rightDir),
      this.change.dot(vehicle.upDir),
      -this.change.dot(vehicle.forwardDir)
    );

    const { x, y, z } = this.pull;
    for (const stand of this.stands) {
      stand.x.update(dt, clamp(-z * 0.011, 0.2));
      stand.z.update(dt, clamp(x * 0.013, 0.2));
      stand.squash.update(dt, clamp(-y * 0.009, 0.22));
    }
    this.dangle.x.update(dt, clamp(z * 0.055 - vehicle.speed * 0.006, 0.9));
    this.dangle.z.update(dt, clamp(-x * 0.055, 0.9));
    this.whip.x.update(dt, clamp(-z * 0.02 + vehicle.speed * 0.005, 0.5));
    this.whip.z.update(dt, clamp(x * 0.022, 0.5));
    this.slide.z.update(dt, clamp(z * 0.012, 0.1));
    this.slide.x.update(dt, clamp(-x * 0.012, 0.1));
  }
}

function clamp(value: number, limit: number): number {
  return Math.max(-limit, Math.min(limit, value));
}
