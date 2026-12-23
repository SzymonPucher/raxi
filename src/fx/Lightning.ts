import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

const MAX_BOLTS = 14;
const JOINTS = 11;
/** Seconds between two shapes of the same bolt */
const FLICKER = 0.045;

interface Bolt {
  from: THREE.Vector3;
  to: THREE.Vector3;
  color: THREE.Color;
  width: number;
  wild: number;
  age: number;
  life: number;
  reshape: number;
  joints: THREE.Vector3[];
}

/** Jagged bolts of light between two points, all in one mesh that always faces the camera. */
export class Lightning {
  public readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly bolts: Bolt[] = [];
  private readonly position: THREE.BufferAttribute;
  private readonly tint: THREE.BufferAttribute;
  private readonly along = new THREE.Vector3();
  private readonly toEye = new THREE.Vector3();
  private readonly side = new THREE.Vector3();

  constructor() {
    const vertices = MAX_BOLTS * JOINTS * 2;
    const uv = new Float32Array(vertices * 2);
    const index: number[] = [];
    for (let b = 0; b < MAX_BOLTS; b++) {
      for (let j = 0; j < JOINTS; j++) {
        const v = (b * JOINTS + j) * 2;
        uv.set([0, j / (JOINTS - 1), 1, j / (JOINTS - 1)], v * 2);
        if (j < JOINTS - 1) index.push(v, v + 1, v + 2, v + 1, v + 3, v + 2);
      }
    }
    this.position = new THREE.BufferAttribute(new Float32Array(vertices * 3), 3).setUsage(THREE.DynamicDrawUsage);
    this.tint = new THREE.BufferAttribute(new Float32Array(vertices * 4), 4).setUsage(THREE.DynamicDrawUsage);
    const geometry = new THREE.BufferGeometry()
      .setAttribute('position', this.position)
      .setAttribute('tint', this.tint)
      .setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geometry.setIndex(index);
    geometry.setDrawRange(0, 0);
    this.mesh = new THREE.Mesh(
      geometry,
      effectMaterial({
        vertex: /* glsl */ `
          attribute vec4 tint;
          varying vec4 vTint;
          varying vec2 vUv;
          void main() {
            vTint = tint;
            vUv = uv;
            gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
          }`,
        fragment: /* glsl */ `
          varying vec4 vTint;
          varying vec2 vUv;
          vec4 shade() {
            float d = abs(vUv.x * 2.0 - 1.0);
            float core = smoothstep(0.32, 0.1, d);
            return vec4(mix(vTint.rgb, vec3(1.0), core), vTint.a * max(core, pow(1.0 - d, 2.0) * 0.75));
          }`,
        glow: 0.5,
        side: THREE.DoubleSide,
        uniforms: {},
      })
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 7;
  }

  strike(
    from: THREE.Vector3,
    to: THREE.Vector3,
    options: { color: number; width?: number; life?: number; wild?: number }
  ): void {
    if (this.bolts.length >= MAX_BOLTS) this.bolts.shift();
    this.bolts.push({
      from: from.clone(),
      to: to.clone(),
      color: new THREE.Color(options.color),
      width: options.width ?? 0.3,
      wild: options.wild ?? 0.12,
      age: 0,
      life: options.life ?? 0.28,
      reshape: 0,
      joints: Array.from({ length: JOINTS }, () => new THREE.Vector3()),
    });
  }

  clear(): void {
    this.bolts.length = 0;
    this.mesh.geometry.setDrawRange(0, 0);
  }

  update(dt: number, eye: THREE.Vector3): void {
    for (let b = this.bolts.length - 1; b >= 0; b--) {
      const bolt = this.bolts[b];
      bolt.age += dt;
      bolt.reshape -= dt;
      if (bolt.age >= bolt.life) this.bolts.splice(b, 1);
      else if (bolt.reshape <= 0) this.shape(bolt);
    }
    this.bolts.forEach((bolt, b) => {
      const alpha = Math.min(1, (1 - bolt.age / bolt.life) * 1.6) * (0.75 + Math.random() * 0.25);
      for (let j = 0; j < JOINTS; j++) {
        const p = bolt.joints[j];
        this.along.subVectors(bolt.joints[Math.min(JOINTS - 1, j + 1)], bolt.joints[Math.max(0, j - 1)]);
        this.side.crossVectors(this.along, this.toEye.subVectors(eye, p)).normalize();
        // Thinner towards the end
        this.side.multiplyScalar(bolt.width * 0.5 * (1 - (j / JOINTS) * 0.45));
        const v = (b * JOINTS + j) * 2;
        this.position.setXYZ(v, p.x - this.side.x, p.y - this.side.y, p.z - this.side.z);
        this.position.setXYZ(v + 1, p.x + this.side.x, p.y + this.side.y, p.z + this.side.z);
        this.tint.setXYZW(v, bolt.color.r, bolt.color.g, bolt.color.b, alpha);
        this.tint.setXYZW(v + 1, bolt.color.r, bolt.color.g, bolt.color.b, alpha);
      }
    });
    this.mesh.geometry.setDrawRange(0, this.bolts.length * (JOINTS - 1) * 6);
    if (this.bolts.length === 0) return;
    this.position.needsUpdate = true;
    this.tint.needsUpdate = true;
  }

  private shape(bolt: Bolt): void {
    bolt.reshape = FLICKER;
    const off = bolt.from.distanceTo(bolt.to) * bolt.wild;
    for (let j = 0; j < JOINTS; j++) {
      const t = j / (JOINTS - 1);
      const loose = Math.sin(t * Math.PI) * off;
      bolt.joints[j]
        .lerpVectors(bolt.from, bolt.to, t)
        .add(this.side.set(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiplyScalar(loose * 2));
    }
  }
}
