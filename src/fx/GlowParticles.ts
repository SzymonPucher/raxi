import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

export interface GlowOptions {
  /** Seconds */
  life: number;
  /** Metres across at the start and at the end */
  size: number;
  endSize?: number;
  color: number;
  endColor?: number;
  alpha?: number;
  /** m/s² downwards */
  gravity?: number;
  /** Share of the speed lost per second */
  drag?: number;
  /** Above 1: a streak along its way, this many times longer than wide */
  stretch?: number;
  /** A twinkling four-pointed star instead of a soft dot */
  star?: boolean;
}

interface Glow {
  alive: boolean;
  age: number;
  life: number;
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  size: number;
  endSize: number;
  color: THREE.Color;
  endColor: THREE.Color;
  alpha: number;
  gravity: number;
  drag: number;
  stretch: number;
  star: number;
}

const VERTEX = /* glsl */ `
attribute vec4 tint;
attribute vec4 heading; // xyz: where it flies, w: how stretched it is
attribute vec2 shape; // x: size in metres, y: 1 = star
uniform float halfHeight;
varying vec4 vTint;
varying vec4 vShape;
void main() {
  vec4 eye = viewMatrix * vec4(position, 1.0);
  // Fades before it flies into the camera and blinds it
  vTint = vec4(tint.rgb, tint.a * smoothstep(0.8, 5.0, -eye.z));
  gl_Position = projectionMatrix * eye;
  vec2 along = (viewMatrix * vec4(heading.xyz, 0.0)).xy;
  float len = length(along);
  vShape = vec4(len > 0.001 ? along / len : vec2(1.0, 0.0), heading.w, shape.y);
  gl_PointSize = shape.x * projectionMatrix[1][1] * halfHeight / max(0.1, -eye.z);
}`;

const FRAGMENT = /* glsl */ `
varying vec4 vTint;
varying vec4 vShape;
vec4 shade() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  p.y = -p.y;
  float light;
  if (vShape.w > 0.5) {
    p = abs(p);
    light = max(0.0, 1.0 - length(p)) * max(0.0, 1.0 - 6.0 * p.x * p.y - 0.75 * min(p.x, p.y) * 4.0);
  } else {
    float d = length(vec2(dot(p, vShape.xy), dot(p, vec2(-vShape.y, vShape.x)) * vShape.z));
    light = max(0.0, 1.0 - d);
  }
  return vec4(mix(vTint.rgb, vec3(1.0), smoothstep(0.6, 1.0, light) * 0.7), vTint.a * light * light * 1.7);
}`;

/** Sparks, embers and glitter: soft dots of light, all drawn in one go. */
export class GlowParticles {
  public readonly points: THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly pool: Glow[];
  private readonly position: THREE.BufferAttribute;
  private readonly tint: THREE.BufferAttribute;
  private readonly heading: THREE.BufferAttribute;
  private readonly shape: THREE.BufferAttribute;
  private next = 0;
  private limit: number;

  constructor(private readonly capacity = 420) {
    this.limit = capacity;
    this.pool = Array.from({ length: capacity }, () => ({
      alive: false,
      age: 0,
      life: 1,
      position: new THREE.Vector3(),
      velocity: new THREE.Vector3(),
      size: 0,
      endSize: 0,
      color: new THREE.Color(),
      endColor: new THREE.Color(),
      alpha: 1,
      gravity: 0,
      drag: 0,
      stretch: 1,
      star: 0,
    }));
    const attribute = (size: number) =>
      new THREE.BufferAttribute(new Float32Array(capacity * size), size).setUsage(THREE.DynamicDrawUsage);
    this.position = attribute(3);
    this.tint = attribute(4);
    this.heading = attribute(4);
    this.shape = attribute(2);
    const geometry = new THREE.BufferGeometry()
      .setAttribute('position', this.position)
      .setAttribute('tint', this.tint)
      .setAttribute('heading', this.heading)
      .setAttribute('shape', this.shape);
    geometry.setDrawRange(0, 0);
    const uniforms = { halfHeight: { value: 400 } };
    this.points = new THREE.Points(
      geometry,
      effectMaterial({ vertex: VERTEX, fragment: FRAGMENT, uniforms, glow: 0.4 })
    );
    this.points.frustumCulled = false;
    this.points.renderOrder = 6;
    const buffer = new THREE.Vector2();
    this.points.onBeforeRender = (renderer) => {
      uniforms.halfHeight.value = renderer.getDrawingBufferSize(buffer).y * 0.5;
    };
  }

  /** `share` of the full number, for slower graphics settings. */
  setLimit(share: number): void {
    this.limit = Math.max(80, Math.min(this.capacity, Math.round(this.capacity * share)));
  }

  spawn(x: number, y: number, z: number, vx: number, vy: number, vz: number, options: GlowOptions): void {
    // When all are in use the oldest one has to go
    const p = this.pool[this.next];
    this.next = (this.next + 1) % this.limit;
    p.alive = true;
    p.age = 0;
    p.life = options.life;
    p.position.set(x, y, z);
    p.velocity.set(vx, vy, vz);
    p.size = options.size;
    p.endSize = options.endSize ?? 0;
    p.color.setHex(options.color);
    p.endColor.setHex(options.endColor ?? options.color);
    p.alpha = options.alpha ?? 1;
    p.gravity = options.gravity ?? 0;
    p.drag = options.drag ?? 0;
    p.stretch = options.stretch ?? 1;
    p.star = options.star ? 1 : 0;
  }

  /** A burst in all directions. */
  burst(x: number, y: number, z: number, count: number, speed: number, options: GlowOptions, up = 0): void {
    for (let i = 0; i < count; i++) {
      const angle = Math.random() * Math.PI * 2;
      const rise = Math.random() * 2 - 1;
      const flat = Math.sqrt(1 - rise * rise);
      const v = speed * (0.45 + Math.random() * 0.75);
      this.spawn(x, y, z, Math.cos(angle) * flat * v, rise * v + up, Math.sin(angle) * flat * v, options);
    }
  }

  clear(): void {
    for (const p of this.pool) p.alive = false;
    this.points.geometry.setDrawRange(0, 0);
  }

  update(dt: number): void {
    let n = 0;
    for (const p of this.pool) {
      if (!p.alive) continue;
      p.age += dt;
      if (p.age >= p.life) {
        p.alive = false;
        continue;
      }
      p.velocity.y -= p.gravity * dt;
      p.velocity.multiplyScalar(Math.max(0, 1 - p.drag * dt));
      p.position.addScaledVector(p.velocity, dt);
      const t = p.age / p.life;
      const twinkle = p.star ? 0.55 + 0.45 * Math.sin(p.age * 26 + p.position.x * 9) : 1;
      this.position.setXYZ(n, p.position.x, p.position.y, p.position.z);
      this.tint.setXYZW(
        n,
        p.color.r + (p.endColor.r - p.color.r) * t,
        p.color.g + (p.endColor.g - p.color.g) * t,
        p.color.b + (p.endColor.b - p.color.b) * t,
        p.alpha * (1 - t * t) * twinkle
      );
      this.heading.setXYZW(n, p.velocity.x, p.velocity.y, p.velocity.z, p.stretch);
      this.shape.setXY(n, p.size + (p.endSize - p.size) * t, p.star);
      n++;
    }
    this.points.geometry.setDrawRange(0, n);
    if (n === 0) return;
    for (const a of [this.position, this.tint, this.heading, this.shape]) {
      a.clearUpdateRanges();
      a.addUpdateRange(0, n * a.itemSize);
      a.needsUpdate = true;
    }
  }
}
