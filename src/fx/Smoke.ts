import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

export interface PuffOptions {
  /** Seconds */
  life: number;
  /** Metres across at the start and at its fullest */
  from: number;
  to: number;
  color: number;
  /** m/s² upwards */
  rise?: number;
  /** 1 = as thick as it gets */
  opacity?: number;
}

interface Puff {
  age: number;
  life: number;
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  from: number;
  to: number;
  rise: number;
  opacity: number;
  color: THREE.Color;
  seed: number;
}

const NOISE_SIZE = 64;

/** Tileable cloud noise: a coarse layer with two finer ones on top. */
function createNoise(): THREE.DataTexture {
  const layers = [
    [4, 0.55],
    [8, 0.3],
    [16, 0.15],
  ].map(([cells, share]) => ({ cells, share, grid: Float32Array.from({ length: cells * cells }, () => Math.random()) }));
  const data = new Uint8Array(NOISE_SIZE * NOISE_SIZE * 4);
  const soft = (t: number) => t * t * (3 - 2 * t);
  for (let y = 0; y < NOISE_SIZE; y++) {
    for (let x = 0; x < NOISE_SIZE; x++) {
      let value = 0;
      for (const { cells, share, grid } of layers) {
        const u = (x / NOISE_SIZE) * cells;
        const v = (y / NOISE_SIZE) * cells;
        const at = (i: number, j: number) => grid[(j % cells) * cells + (i % cells)];
        const i = Math.floor(u);
        const j = Math.floor(v);
        const top = THREE.MathUtils.lerp(at(i, j), at(i + 1, j), soft(u - i));
        const bottom = THREE.MathUtils.lerp(at(i, j + 1), at(i + 1, j + 1), soft(u - i));
        value += THREE.MathUtils.lerp(top, bottom, soft(v - j)) * share;
      }
      data.fill(value * 255, (y * NOISE_SIZE + x) * 4, (y * NOISE_SIZE + x) * 4 + 4);
    }
  }
  const texture = new THREE.DataTexture(data, NOISE_SIZE, NOISE_SIZE);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

/** Soft, ragged puffs of smoke, steam and dust that turn to the camera, all drawn in one go. */
export class Smoke {
  public readonly mesh: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.ShaderMaterial>;
  private readonly puffs: Puff[] = [];
  private readonly centre: THREE.InstancedBufferAttribute;
  private readonly look: THREE.InstancedBufferAttribute;
  private readonly tint: THREE.InstancedBufferAttribute;
  private limit: number;

  constructor(private readonly capacity = 180) {
    this.limit = capacity;
    const attribute = (size: number) =>
      new THREE.InstancedBufferAttribute(new Float32Array(capacity * size), size).setUsage(THREE.DynamicDrawUsage);
    this.centre = attribute(3);
    this.look = attribute(4);
    this.tint = attribute(3);
    const geometry = new THREE.InstancedBufferGeometry()
      .setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3))
      .setAttribute('centre', this.centre)
      .setAttribute('look', this.look)
      .setAttribute('tint', this.tint) as THREE.InstancedBufferGeometry;
    geometry.setIndex([0, 1, 2, 0, 2, 3]);
    geometry.instanceCount = 0;
    this.mesh = new THREE.Mesh(
      geometry,
      effectMaterial({
        vertex: /* glsl */ `
          attribute vec3 centre;
          attribute vec4 look; // half the size, age 0..1, opacity, seed
          attribute vec3 tint;
          varying vec2 vAt;
          varying vec3 vTint;
          varying vec3 vLook;
          void main() {
            vAt = position.xy;
            vTint = tint;
            vec4 eye = viewMatrix * vec4(centre, 1.0);
            // Thins out before it covers the whole view
            vLook = vec3(look.y, look.z * smoothstep(0.5, 4.0, -eye.z), look.w);
            eye.xy += position.xy * look.x;
            gl_Position = projectionMatrix * nearer(eye, look.x * 0.5);
          }`,
        fragment: /* glsl */ `
          uniform sampler2D noiseMap;
          varying vec2 vAt;
          varying vec3 vTint;
          varying vec3 vLook;
          vec4 shade() {
            float r = length(vAt);
            if (r > 1.0) return vec4(0.0);
            float age = vLook.x;
            vec2 drift = vec2(vLook.z, vLook.z * 1.7);
            float cloud = texture2D(noiseMap, vAt * 0.21 + drift + age * 0.05).r;
            float wisps = texture2D(noiseMap, vAt * 0.5 - drift - age * 0.12).r;
            float body = cloud * 0.65 + wisps * 0.35;
            // Thick in the middle, eaten away from the edge as it gets older
            float density = smoothstep(0.02, 0.6, body * 1.7 - r * 0.85 - age * 0.35) * smoothstep(1.0, 0.45, r);
            float light = 0.74 + 0.3 * smoothstep(-0.7, 0.8, vAt.y + (body - 0.5) * 1.4);
            float fade = smoothstep(0.0, 0.1, age) * (1.0 - age) * (1.0 - age * 0.4);
            return vec4(vTint * light, density * fade * vLook.y);
          }`,
        glow: 0,
        uniforms: { noiseMap: { value: createNoise() } },
      })
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 2;
  }

  setLimit(limit: number): void {
    this.limit = Math.min(this.capacity, limit);
  }

  puff(x: number, y: number, z: number, vx: number, vy: number, vz: number, options: PuffOptions): void {
    if (this.puffs.length >= this.limit) return;
    const { life, from, to, color, rise = 0, opacity = 0.7 } = options;
    this.puffs.push({
      age: 0,
      life,
      position: new THREE.Vector3(x, y, z),
      velocity: new THREE.Vector3(vx, vy, vz),
      from,
      to,
      rise,
      opacity,
      color: new THREE.Color(color),
      seed: Math.random(),
    });
  }

  clear(): void {
    this.puffs.length = 0;
    this.mesh.geometry.instanceCount = 0;
  }

  update(dt: number): void {
    let alive = 0;
    for (const p of this.puffs) {
      p.age += dt;
      if (p.age >= p.life) continue;
      p.velocity.y += p.rise * dt;
      p.position.addScaledVector(p.velocity, dt);
      const t = p.age / p.life;
      const size = p.from + (p.to - p.from) * (1 - (1 - t) * (1 - t));
      this.centre.setXYZ(alive, p.position.x, p.position.y, p.position.z);
      this.look.setXYZW(alive, size * 0.5, t, p.opacity, p.seed);
      this.tint.setXYZ(alive, p.color.r, p.color.g, p.color.b);
      this.puffs[alive++] = p;
    }
    this.puffs.length = alive;
    this.mesh.geometry.instanceCount = alive;
    this.mesh.visible = alive > 0;
    if (alive === 0) return;
    this.centre.needsUpdate = true;
    this.look.needsUpdate = true;
    this.tint.needsUpdate = true;
  }
}
