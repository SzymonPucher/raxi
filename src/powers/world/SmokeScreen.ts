import * as THREE from 'three';
import { Smoke } from '../../fx/Smoke';
import type { Cloud } from '../../police/Eyes';

/** The next cloud follows after so many metres, or so many seconds if the taxi hardly moves */
const SPACING = 2.4;
const INTERVAL = 0.14;
const LIFE = 6;
/** Metres that a cloud reaches to all sides when it has just come out, and once it has spread */
const NARROW = 1.6;
const WIDE = 4.4;
const SPREAD_SECONDS = 0.8;
/** Seconds until it billows: by then the camera has passed it */
const BILLOW_AFTER = 0.45;
/** Seconds before the end in which it clears */
const CLEARING = 1.2;
const CAPACITY = 220;
const GREYS = [0xe3e7ea, 0xd3d8dc, 0xc3c9ce];

interface Drift extends Cloud {
  y: number;
  age: number;
  billowed: boolean;
}

/** Smoke from the tail of the taxi, so thick that nobody can look through it. */
export class SmokeScreen {
  private readonly smoke = new Smoke(CAPACITY);
  private readonly drifts: Drift[] = [];
  private readonly last = new THREE.Vector3();
  private pouring = false;
  private wait = 0;

  get mesh(): THREE.Object3D {
    return this.smoke.mesh;
  }

  /** What the police cannot look through */
  get clouds(): readonly Cloud[] {
    return this.drifts;
  }

  pour(on: boolean): void {
    this.pouring = on;
    this.wait = 0;
  }

  clear(): void {
    this.pouring = false;
    this.drifts.length = 0;
    this.smoke.clear();
  }

  /**
   * @param tail where the smoke comes out
   * @param velocity of the taxi, which drags it along a little
   */
  update(dt: number, tail: THREE.Vector3, velocity: THREE.Vector3): void {
    for (const d of this.drifts) {
      d.age += dt;
      const spread = Math.min(1, d.age / SPREAD_SECONDS);
      d.radius = (NARROW + (WIDE - NARROW) * spread) * Math.min(1, Math.max(0, (LIFE - d.age) / CLEARING));
      if (d.billowed || d.age < BILLOW_AFTER) continue;
      d.billowed = true;
      const aside = () => (Math.random() - 0.5) * 1.6;
      this.smoke.puff(d.x + aside(), d.y + 0.7, d.z + aside(), aside() * 0.4, 0.35, aside() * 0.4, {
        life: LIFE - BILLOW_AFTER,
        from: 3,
        to: 8.5,
        color: this.grey(),
        opacity: 0.95,
      });
    }
    const first = this.drifts.findIndex((d) => d.age < LIFE);
    this.drifts.splice(0, first < 0 ? this.drifts.length : first);

    if (!this.pouring) return;
    this.wait -= dt;
    if (this.wait > 0 && this.last.distanceToSquared(tail) < SPACING * SPACING) return;
    this.wait = INTERVAL;
    this.last.copy(tail);
    this.drifts.push({ x: tail.x, y: tail.y, z: tail.z, radius: NARROW, age: 0, billowed: false });
    // Two nozzles, low and narrow enough to see the road over them
    for (let i = 0; i < 2; i++) {
      const aside = () => (Math.random() - 0.5) * 0.9;
      this.smoke.puff(tail.x + aside(), tail.y, tail.z + aside(), velocity.x * 0.12, 0.5, velocity.z * 0.12, {
        life: 2.4,
        from: 0.7,
        to: 4,
        color: this.grey(),
        opacity: 0.85,
      });
    }
  }

  private grey(): number {
    return GREYS[Math.floor(Math.random() * GREYS.length)];
  }

  draw(dt: number): void {
    this.smoke.update(dt);
  }
}
