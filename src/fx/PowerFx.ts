import * as THREE from 'three';
import { Debris } from './Debris';
import { GlowParticles } from './GlowParticles';
import { Lightning } from './Lightning';
import { Dome, GroundWave, GroundWaveOptions, Passing, Portal, SoundWave } from './waves';

interface Rocket {
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  fuse: number;
  color: number;
}

const FIREWORK_COLORS = [0xff4081, 0xffd600, 0x40c4ff, 0x69f0ae, 0xe040fb, 0xff6e40];
const CONFETTI_COLORS = [0xff5252, 0xffd740, 0x69f0ae, 0x40c4ff, 0xe040fb, 0xffffff];

/** Everything powers set off that burns, sparks or booms. */
export class PowerFx {
  public readonly group = new THREE.Group();
  public readonly glow = new GlowParticles();
  public readonly debris = new Debris();
  public readonly lightning = new Lightning();
  private readonly passing: Passing[] = [];
  private readonly rockets: Rocket[] = [];
  private groundAt: (x: number, z: number) => number = () => 0;

  constructor() {
    this.group.add(this.glow.points, this.debris.mesh, this.lightning.mesh);
  }

  setGround(groundAt: (x: number, z: number) => number): void {
    this.groundAt = groundAt;
    this.debris.groundAt = groundAt;
    this.clear();
  }

  private show(effect: Passing): void {
    this.passing.push(effect);
    this.group.add(effect.object);
  }

  wave(x: number, z: number, options: GroundWaveOptions): void {
    this.show(new GroundWave(x, z, this.groundAt, options));
  }

  /** Shockwave: two walls of light, a dome and everything loose on the road in the air. */
  shockwave(x: number, y: number, z: number, radius: number): void {
    this.wave(x, z, { from: 1, to: radius, seconds: 0.75, color: 0x40e0ff, trail: 0x1a5cff, depth: 9, wall: 1.9 });
    this.wave(x, z, {
      from: 1,
      to: radius * 0.7,
      seconds: 0.7,
      color: 0xb388ff,
      trail: 0x3a5cff,
      depth: 4,
      wall: 0.9,
      delay: 0.1,
    });
    this.wave(x, z, {
      from: 1.5,
      to: radius * 0.85,
      seconds: 1.2,
      color: 0xd8cdb8,
      trail: 0xc8bfae,
      depth: 5,
      wall: 1.3,
      dust: 1,
      delay: 0.05,
    });
    this.show(new Dome(new THREE.Vector3(x, y - 0.4, z), { radius: radius * 0.42, seconds: 0.5, color: 0x66e8ff }));
    for (let i = 0; i < 34; i++) {
      const angle = (i / 34) * Math.PI * 2 + Math.random() * 0.2;
      const v = 16 + Math.random() * 16;
      this.glow.spawn(x, y, z, Math.cos(angle) * v, 1.5 + Math.random() * 5, Math.sin(angle) * v, {
        life: 0.45 + Math.random() * 0.25,
        size: 0.9,
        color: 0xb3f5ff,
        endColor: 0x2979ff,
        gravity: 9,
        drag: 1.6,
        stretch: 5,
      });
    }
    this.debris.burst(x, y - 0.3, z, 16, 13, 6, { color: 0x8a857c, size: 0.16, life: 1.1 });
  }

  /** A ring of dust where something heavy leaves the ground or comes down on it. */
  dustRing(x: number, z: number, radius: number, strength = 1): void {
    this.wave(x, z, {
      from: radius * 0.25,
      to: radius,
      seconds: 0.45 + radius * 0.05,
      color: 0xe6dcc8,
      trail: 0xd8cfbd,
      depth: radius * 0.6,
      wall: 0.45 * strength,
      dust: 1,
    });
  }

  /** Deep Freeze: a wall of frost that runs down every street. */
  freezeWave(x: number, y: number, z: number, radius: number): void {
    this.wave(x, z, { from: 1, to: radius, seconds: 1.3, color: 0xc8f4ff, trail: 0x7fd8f5, depth: 26, wall: 3 });
    this.show(new Dome(new THREE.Vector3(x, y - 0.4, z), { radius: 15, seconds: 0.7, color: 0xa8ecff }));
    for (let i = 0; i < 70; i++) {
      const angle = Math.random() * Math.PI * 2;
      const v = 6 + Math.random() * 26;
      this.glow.spawn(x, y + 0.3, z, Math.cos(angle) * v, 1 + Math.random() * 5, Math.sin(angle) * v, {
        life: 0.9 + Math.random() * 1.1,
        size: 0.35 + Math.random() * 0.4,
        color: 0xffffff,
        endColor: 0x80d8ff,
        gravity: 2.5,
        drag: 1.4,
        star: true,
      });
    }
  }

  /** A block of ice bursts. */
  shatter(x: number, y: number, z: number, vx: number, vz: number): void {
    for (let i = 0; i < 22; i++) {
      const angle = Math.random() * Math.PI * 2;
      const v = 2 + Math.random() * 6;
      this.debris.spawn(
        x + (Math.random() - 0.5) * 2,
        y + Math.random() * 0.9,
        z + (Math.random() - 0.5) * 2,
        vx * (0.3 + Math.random() * 0.6) + Math.cos(angle) * v,
        3 + Math.random() * 6,
        vz * (0.3 + Math.random() * 0.6) + Math.sin(angle) * v,
        { color: i % 3 ? 0xb8ecff : 0xffffff, size: 0.42, life: 1.4 }
      );
    }
    this.glow.burst(x, y + 0.4, z, 16, 8, { life: 0.6, size: 0.55, color: 0xffffff, endColor: 0x80d8ff, star: true }, 2);
  }

  /** Fire, smoke and a pressure wave. */
  blast(x: number, y: number, z: number): void {
    this.wave(x, z, { from: 1, to: 14, seconds: 0.6, color: 0xffb74d, trail: 0xff5722, depth: 6, wall: 1.6 });
    this.wave(x, z, { from: 1, to: 11, seconds: 1.3, color: 0x8d8278, trail: 0x5f574f, depth: 6, wall: 2, dust: 1 });
    this.show(new Dome(new THREE.Vector3(x, y - 0.3, z), { radius: 7, seconds: 0.4, color: 0xffab40, strength: 1.3 }));
    this.glow.burst(x, y + 0.3, z, 46, 11, {
      life: 0.6,
      size: 2.4,
      endSize: 0.4,
      color: 0xffe082,
      endColor: 0xff3d00,
      gravity: -2,
      drag: 3.2,
    });
    this.glow.burst(x, y + 0.3, z, 30, 17, {
      life: 0.9,
      size: 0.8,
      color: 0xfff3c4,
      endColor: 0xff6d00,
      gravity: 13,
      stretch: 5,
    });
    this.debris.burst(x, y, z, 18, 9, 9, { color: 0x3a3532, size: 0.22, life: 1.5 });
  }

  /** Lightning from one point to another, with sparks where it strikes. */
  zap(from: THREE.Vector3, to: THREE.Vector3, color = 0x82b1ff): void {
    for (let i = 0; i < 3; i++) {
      this.lightning.strike(from, to, { color, width: 0.45 - i * 0.1, wild: 0.08 + i * 0.05, life: 0.3 });
    }
    this.glow.burst(to.x, to.y, to.z, 20, 8, {
      life: 0.4,
      size: 0.7,
      color: 0xe8f0ff,
      endColor: color,
      gravity: 12,
      stretch: 4,
    });
    this.glow.spawn(to.x, to.y, to.z, 0, 0, 0, { life: 0.22, size: 5, endSize: 2, color, alpha: 0.8 });
  }

  portal(at: THREE.Vector3, direction: THREE.Vector3): void {
    this.show(new Portal(at, direction, { radius: 2.3, seconds: 1.5, color: 0x7c4dff, rim: 0x40e0ff }));
    for (let i = 0; i < 40; i++) {
      const angle = Math.random() * Math.PI * 2;
      const across = new THREE.Vector3(direction.z, 0, -direction.x).multiplyScalar(Math.cos(angle));
      across.y = Math.sin(angle);
      const p = at.clone().addScaledVector(across, 2.2);
      const v = 2 + Math.random() * 5;
      this.glow.spawn(p.x, p.y, p.z, across.x * v, across.y * v, across.z * v, {
        life: 0.5 + Math.random() * 0.5,
        size: 0.5,
        color: 0xb3f5ff,
        endColor: 0x7c4dff,
        drag: 2,
        stretch: 3,
      });
    }
  }

  /** Rings from the horn, so far apart that you can count them. */
  honk(at: THREE.Vector3, direction: THREE.Vector3, carSpeed: number): void {
    for (let i = 0; i < 4; i++) {
      this.show(new SoundWave(at, direction, carSpeed + 34, { size: 5.2, seconds: 0.6, color: 0xffd54f, delay: i * 0.075 }));
    }
  }

  /** A comic-strip star where a punch or a car lands. */
  smack(x: number, y: number, z: number): void {
    this.glow.spawn(x, y, z, 0, 0, 0, { life: 0.25, size: 4.5, endSize: 6, color: 0xfff176, star: true });
    this.glow.burst(x, y, z, 14, 9, { life: 0.4, size: 0.6, color: 0xffffff, endColor: 0xffab00, gravity: 6, stretch: 4 });
  }

  /** Coins that jump out of the taxi. */
  glitter(x: number, y: number, z: number, count: number, color = 0xffd740): void {
    this.glow.burst(x, y, z, count, 4.5, { life: 0.8, size: 0.5, color: 0xfff8e1, endColor: color, gravity: 6, star: true }, 3.5);
  }

  confetti(x: number, y: number, z: number, count: number): void {
    for (let i = 0; i < count; i++) {
      this.debris.burst(x, y, z, 1, 5, 9, {
        color: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
        size: 0.2,
        life: 2,
        flutters: true,
      });
    }
  }

  /** One firework that climbs over the street in front of the taxi; `number` picks its colour. */
  launchRocket(at: THREE.Vector3, velocity: THREE.Vector3, ahead: THREE.Vector3, number: number): void {
    const aside = (Math.random() - 0.5) * 16;
    const forward = 20 + Math.random() * 10;
    this.rockets.push({
      position: at.clone(),
      velocity: new THREE.Vector3(
        velocity.x + ahead.x * forward - ahead.z * aside,
        10.5 + Math.random() * 4.5,
        velocity.z + ahead.z * forward + ahead.x * aside
      ),
      fuse: 0.95 + Math.random() * 0.3,
      color: FIREWORK_COLORS[number % FIREWORK_COLORS.length],
    });
  }

  private updateRockets(dt: number): void {
    for (let i = this.rockets.length - 1; i >= 0; i--) {
      const r = this.rockets[i];
      r.fuse -= dt;
      const p = r.position;
      r.velocity.y -= 9 * dt;
      p.addScaledVector(r.velocity, dt);
      this.glow.spawn(p.x, p.y, p.z, (Math.random() - 0.5) * 2, -3, (Math.random() - 0.5) * 2, {
        life: 0.4,
        size: 0.8,
        color: 0xffb74d,
        endColor: 0xff6d00,
      });
      if (r.fuse > 0) continue;
      this.glow.spawn(p.x, p.y, p.z, 0, 0, 0, { life: 0.3, size: 12, endSize: 3, color: r.color, alpha: 0.7 });
      this.glow.burst(p.x, p.y, p.z, 38, 13, {
        life: 1.25,
        size: 0.95,
        endSize: 0.25,
        color: r.color,
        endColor: r.color,
        gravity: 5,
        drag: 1.7,
        stretch: 2.5,
      });
      this.glow.burst(p.x, p.y, p.z, 12, 6, { life: 1.4, size: 0.9, color: 0xffffff, gravity: 4, drag: 1.5, star: true });
      this.rockets.splice(i, 1);
    }
  }

  clear(): void {
    this.glow.clear();
    this.debris.clear();
    this.lightning.clear();
    this.rockets.length = 0;
    for (const effect of this.passing) this.end(effect);
    this.passing.length = 0;
  }

  private end(effect: Passing): void {
    this.group.remove(effect.object);
    effect.dispose();
  }

  update(dt: number, eye: THREE.Vector3): void {
    this.updateRockets(dt);
    this.glow.update(dt);
    this.debris.update(dt);
    this.lightning.update(dt, eye);
    for (let i = this.passing.length - 1; i >= 0; i--) {
      if (this.passing[i].update(dt)) continue;
      this.end(this.passing[i]);
      this.passing.splice(i, 1);
    }
  }
}
