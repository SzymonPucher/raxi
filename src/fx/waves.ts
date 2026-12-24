import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

/** Something that is shown for a moment and then goes away by itself. */
export interface Passing {
  readonly object: THREE.Object3D;
  /** Moves on by `dt` seconds; false once it is over. */
  update(dt: number): boolean;
  dispose(): void;
}

export interface GroundWaveOptions {
  /** Metres from the middle at the start and at the end */
  from: number;
  to: number;
  seconds: number;
  color: number;
  /** Colour of the trail behind the front */
  trail: number;
  /** Depth of the trail in metres */
  depth: number;
  /** Height of the wall of light or dust at the front */
  wall: number;
  /** 0 = clean light, 1 = rolling dust */
  dust?: number;
  delay?: number;
}

const AROUND = 60;
const LIFT = 0.12;

const WAVE_FRAGMENT = /* glsl */ `
uniform vec3 color;
uniform vec3 trail;
uniform float age; // 0..1
uniform float dust;
varying vec2 vUv;
vec4 shade() {
  float fade = pow(1.0 - age, 1.3);
  float grain = fbm(vec2(vUv.x * 60.0, vUv.y * 3.0 - age * 6.0));
  if (vUv.y <= 1.0) {
    // On the ground behind the front
    float t = vUv.y * vUv.y;
    float lines = 0.75 + 0.25 * sin(vUv.x * 377.0 + grain * 9.0);
    float a = mix(t * 0.5 * lines + smoothstep(0.88, 1.0, vUv.y) * 0.5, t * (0.25 + 0.75 * grain), dust);
    return vec4(mix(trail, color, t), a * fade);
  }
  // The wall at the front
  float up = vUv.y - 1.0;
  float a = mix(pow(1.0 - up, 2.2) * (0.55 + 0.45 * grain), smoothstep(1.0, 0.2, up + (1.0 - grain) * 0.7) * 0.75, dust);
  return vec4(mix(color, vec3(1.0), (1.0 - dust) * pow(1.0 - up, 6.0) * 0.7), a * fade);
}`;

/** A ring that runs outwards over the ground and follows every slope, with a wall at its front. */
export class GroundWave implements Passing {
  public readonly object: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private age: number;

  constructor(
    private readonly x: number,
    private readonly z: number,
    private readonly groundAt: (x: number, z: number) => number,
    private readonly options: GroundWaveOptions
  ) {
    this.age = -(options.delay ?? 0);
    const uv = new Float32Array((AROUND + 1) * 3 * 2);
    const index: number[] = [];
    for (let i = 0; i <= AROUND; i++) {
      for (let row = 0; row < 3; row++) uv.set([i / AROUND, row], (i * 3 + row) * 2);
      if (i === AROUND) break;
      for (let row = 0; row < 2; row++) {
        const a = i * 3 + row;
        index.push(a, a + 1, a + 3, a + 1, a + 4, a + 3);
      }
    }
    const geometry = new THREE.BufferGeometry()
      .setAttribute('position', new THREE.BufferAttribute(new Float32Array((AROUND + 1) * 3 * 3), 3))
      .setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geometry.setIndex(index);
    const dust = options.dust ?? 0;
    this.object = new THREE.Mesh(
      geometry,
      effectMaterial({
        fragment: WAVE_FRAGMENT,
        glow: dust > 0.5 ? 0 : 0.55,
        side: THREE.DoubleSide,
        onGround: true,
        uniforms: {
          color: { value: new THREE.Color(options.color) },
          trail: { value: new THREE.Color(options.trail) },
          age: { value: 0 },
          dust: { value: dust },
        },
      })
    );
    this.object.frustumCulled = false;
    this.object.renderOrder = 4;
    this.object.visible = false;
  }

  update(dt: number): boolean {
    this.age += dt;
    const t = this.age / this.options.seconds;
    if (t < 0) return true;
    if (t >= 1) return false;
    this.object.visible = true;
    // Fast at first, then slower and slower
    const reach = 1 - (1 - t) ** 2.2;
    const { from, to, depth, wall } = this.options;
    const outer = from + (to - from) * reach;
    const inner = Math.max(0, outer - depth * Math.min(1, 0.25 + t * 2));
    const height = wall * Math.min(1, t * 9) * (1 - t * 0.65);
    const position = this.object.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i <= AROUND; i++) {
      const angle = (i / AROUND) * Math.PI * 2;
      const dx = Math.cos(angle);
      const dz = Math.sin(angle);
      const ox = this.x + dx * outer;
      const oz = this.z + dz * outer;
      const ground = this.groundAt(ox, oz) + LIFT;
      const ix = this.x + dx * inner;
      const iz = this.z + dz * inner;
      position.setXYZ(i * 3, ix, this.groundAt(ix, iz) + LIFT, iz);
      position.setXYZ(i * 3 + 1, ox, ground, oz);
      position.setXYZ(i * 3 + 2, ox + dx * height * 0.35, ground + height, oz + dz * height * 0.35);
    }
    position.needsUpdate = true;
    this.object.material.uniforms.age.value = t;
    return true;
  }

  dispose(): void {
    this.object.geometry.dispose();
    this.object.material.dispose();
  }
}

const domeGeometry = new THREE.SphereGeometry(1, 32, 12, 0, Math.PI * 2, 0, Math.PI * 0.5);
const discGeometry = new THREE.PlaneGeometry(2, 2);

/** A bubble of light that swells and bursts. */
export class Dome implements Passing {
  public readonly object: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private age = 0;

  constructor(
    at: THREE.Vector3,
    private readonly options: { radius: number; seconds: number; color: number; strength?: number }
  ) {
    this.object = new THREE.Mesh(
      domeGeometry,
      effectMaterial({
        vertex: /* glsl */ `
          varying vec3 vNormal2;
          varying vec3 vToEye;
          varying float vUp;
          void main() {
            vec4 world = modelMatrix * vec4(position, 1.0);
            vNormal2 = normalize(mat3(modelMatrix) * normal);
            vToEye = normalize(cameraPosition - world.xyz);
            vUp = position.y;
            gl_Position = projectionMatrix * viewMatrix * world;
          }`,
        fragment: /* glsl */ `
          uniform vec3 color;
          uniform float age;
          uniform float strength;
          varying vec3 vNormal2;
          varying vec3 vToEye;
          varying float vUp;
          vec4 shade() {
            float rim = pow(1.0 - abs(dot(normalize(vNormal2), normalize(vToEye))), 2.4);
            float band = smoothstep(0.12, 0.0, abs(vUp - fract(age * 1.4))) * 0.35;
            return vec4(mix(color, vec3(1.0), rim * 0.4), (0.05 + rim * 0.9 + band) * strength * (1.0 - age) * (1.0 - age));
          }`,
        glow: 0.6,
        side: THREE.DoubleSide,
        uniforms: {
          color: { value: new THREE.Color(options.color) },
          age: { value: 0 },
          strength: { value: options.strength ?? 1 },
        },
      })
    );
    this.object.position.copy(at);
    this.object.renderOrder = 5;
    this.object.scale.setScalar(0.01);
  }

  update(dt: number): boolean {
    this.age += dt;
    const t = this.age / this.options.seconds;
    if (t >= 1) return false;
    const r = this.options.radius * (1 - (1 - t) ** 2.4);
    this.object.scale.set(r, r * 0.8, r);
    this.object.material.uniforms.age.value = t;
    return true;
  }

  dispose(): void {
    this.object.material.dispose();
  }
}

/** Rings that fly forward from a horn, one after the other. */
export class SoundWave implements Passing {
  public readonly object: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private age: number;
  private readonly velocity: THREE.Vector3;

  constructor(
    at: THREE.Vector3,
    direction: THREE.Vector3,
    speed: number,
    private readonly options: { size: number; seconds: number; color: number; delay: number }
  ) {
    this.age = -options.delay;
    this.velocity = direction.clone().multiplyScalar(speed);
    this.object = new THREE.Mesh(
      discGeometry,
      effectMaterial({
        fragment: /* glsl */ `
          uniform vec3 color;
          uniform float age;
          varying vec2 vUv;
          vec4 shade() {
            float r = length(vUv * 2.0 - 1.0);
            float ring = smoothstep(0.62, 0.9, r) * (1.0 - smoothstep(0.93, 1.0, r));
            return vec4(mix(color, vec3(1.0), ring * 0.35), ring * (1.0 - age) * 0.9);
          }`,
        glow: 0.35,
        side: THREE.DoubleSide,
        uniforms: { color: { value: new THREE.Color(options.color) }, age: { value: 0 } },
      })
    );
    this.object.position.copy(at);
    this.object.lookAt(at.clone().add(direction));
    this.object.visible = false;
    this.object.renderOrder = 5;
  }

  update(dt: number): boolean {
    this.age += dt;
    const t = this.age / this.options.seconds;
    if (t < 0) return true;
    if (t >= 1) return false;
    this.object.visible = true;
    this.object.position.addScaledVector(this.velocity, dt);
    this.object.scale.setScalar(0.25 + this.options.size * t);
    this.object.material.uniforms.age.value = t;
    return true;
  }

  dispose(): void {
    this.object.material.dispose();
  }
}

/** A hole in the street: opens, swirls and closes again. */
export class Portal implements Passing {
  public readonly object: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private age = 0;

  constructor(
    at: THREE.Vector3,
    direction: THREE.Vector3,
    private readonly options: { radius: number; seconds: number; color: number; rim: number }
  ) {
    this.object = new THREE.Mesh(
      discGeometry,
      effectMaterial({
        fragment: /* glsl */ `
          uniform vec3 color;
          uniform vec3 rim;
          uniform float time;
          varying vec2 vUv;
          vec4 shade() {
            vec2 p = vUv * 2.0 - 1.0;
            float r = length(p);
            float angle = atan(p.y, p.x);
            float swirl = angle * 3.0 + 9.0 / (r + 0.25) - time * 9.0;
            float arms = 0.5 + 0.5 * sin(swirl + fbm(p * 4.0 + time) * 3.0);
            float edge = smoothstep(0.7, 0.88, r) * (1.0 - smoothstep(0.9, 1.0, r + 0.06 * noise(vec2(angle * 5.0, time * 6.0))));
            vec3 deep = mix(vec3(0.02, 0.0, 0.08), color, arms * smoothstep(0.0, 0.8, r));
            deep = mix(deep, vec3(1.0), smoothstep(0.22, 0.0, r) * 0.9);
            float inside = 1.0 - smoothstep(0.86, 0.92, r);
            return vec4(mix(deep, mix(rim, vec3(1.0), edge * 0.5), edge), max(inside * 0.93, edge));
          }`,
        glow: 0.12,
        side: THREE.DoubleSide,
        uniforms: {
          color: { value: new THREE.Color(options.color) },
          rim: { value: new THREE.Color(options.rim) },
          time: { value: 0 },
        },
      })
    );
    this.object.position.copy(at);
    this.object.lookAt(at.clone().add(direction));
    this.object.renderOrder = 4;
    this.object.scale.setScalar(0.01);
  }

  update(dt: number): boolean {
    this.age += dt;
    const { seconds, radius } = this.options;
    if (this.age >= seconds) return false;
    const open = Math.min(1, this.age / 0.16);
    const close = Math.min(1, (seconds - this.age) / 0.3);
    const wobble = 1 + Math.sin(this.age * 21) * 0.03;
    this.object.scale.set(radius * open * close * wobble, radius * open * close * (2 - wobble), 1);
    this.object.material.uniforms.time.value = this.age;
    return true;
  }

  dispose(): void {
    this.object.material.dispose();
  }
}
