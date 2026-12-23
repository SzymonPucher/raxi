import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

export type RibbonLook = 'rainbow' | 'vapour' | 'fire';

const LOOKS: Record<RibbonLook, { glow: number; shade: string }> = {
  rainbow: {
    glow: 0.15,
    shade: /* glsl */ `
      float band = vUv.x * 6.0;
      vec3 c = 0.5 + 0.5 * cos(6.28318 * (floor(band) / 6.0 * 0.85 + vec3(0.0, 0.67, 0.33)));
      float edge = smoothstep(0.0, 0.06, vUv.x) * smoothstep(1.0, 0.94, vUv.x);
      return vec4(c, edge * fade * 0.92);`,
  },
  vapour: {
    glow: 0.2,
    shade: /* glsl */ `
      float d = abs(vUv.x * 2.0 - 1.0);
      return vec4(vec3(1.0), pow(1.0 - d, 1.4) * fade * 0.75);`,
  },
  fire: {
    glow: 0.45,
    shade: /* glsl */ `
      // Stands upright: u runs from the road to the tips of the flames
      float tongue = fbm(vec2(vAt * 2.6, vUv.x * 1.6 - time * 2.6)) * 1.25;
      float heat = tongue + 0.42 - vUv.x * (1.15 + age * 1.5);
      vec3 c = mix(vec3(0.95, 0.12, 0.02), vec3(1.0, 0.62, 0.08), smoothstep(0.12, 0.5, heat));
      c = mix(c, vec3(1.0, 0.96, 0.7), smoothstep(0.55, 0.95, heat));
      return vec4(c, smoothstep(0.02, 0.3, heat) * fade);`,
  },
};

/** A band that is laid down behind something moving and fades away, oldest part first. */
export class Ribbon {
  public readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly position: THREE.BufferAttribute;
  private readonly info: THREE.BufferAttribute;
  /** Two edges of each cross-section, its age in seconds and its place along the ribbon */
  private readonly sections: Array<{ a: THREE.Vector3; b: THREE.Vector3; born: number; at: number; start: boolean }> = [];
  private time = 0;
  private broken = true;

  constructor(
    look: RibbonLook,
    private readonly seconds: number,
    private readonly length = 60,
    private readonly spacing = 0.55
  ) {
    this.position = new THREE.BufferAttribute(new Float32Array(length * 6), 3).setUsage(THREE.DynamicDrawUsage);
    this.info = new THREE.BufferAttribute(new Float32Array(length * 4), 2).setUsage(THREE.DynamicDrawUsage);
    const uv = new Float32Array(length * 4);
    for (let i = 0; i < length; i++) uv.set([0, 0, 1, 0], i * 4);
    const geometry = new THREE.BufferGeometry()
      .setAttribute('position', this.position)
      .setAttribute('info', this.info)
      .setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geometry.setIndex(new THREE.BufferAttribute(new Uint16Array((length - 1) * 6), 1));
    this.mesh = new THREE.Mesh(
      geometry,
      effectMaterial({
        vertex: /* glsl */ `
          attribute vec2 info; // x: age 0..1, y: metres along the ribbon
          varying vec2 vUv;
          varying float age;
          varying float vAt;
          void main() {
            vUv = uv;
            age = info.x;
            vAt = info.y;
            gl_Position = projectionMatrix * nearer(viewMatrix * vec4(position, 1.0), 0.5);
          }`,
        fragment: /* glsl */ `
          uniform float time;
          varying vec2 vUv;
          varying float age;
          varying float vAt;
          vec4 shade() {
            float fade = 1.0 - age * age;
            ${LOOKS[look].shade}
          }`,
        glow: LOOKS[look].glow,
        side: THREE.DoubleSide,
        uniforms: { time: { value: 0 } },
      })
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 3;
    this.mesh.visible = false;
  }

  /** Adds a cross-section from `a` to `b`, if it is far enough from the last one. */
  extend(a: THREE.Vector3, b: THREE.Vector3): void {
    const last = this.sections[this.sections.length - 1];
    const step = last ? last.a.distanceTo(a) : 0;
    if (last && !this.broken && step < this.spacing) return;
    if (this.sections.length >= this.length) this.sections.shift();
    this.sections.push({
      a: a.clone(),
      b: b.clone(),
      born: this.time,
      at: (last?.at ?? 0) + Math.min(step, 5),
      start: this.broken || step > 8,
    });
    this.broken = false;
  }

  /** The next section starts a new band. */
  cut(): void {
    this.broken = true;
  }

  clear(): void {
    this.sections.length = 0;
    this.broken = true;
    this.mesh.visible = false;
  }

  update(dt: number): void {
    this.time += dt;
    while (this.sections.length > 0 && this.time - this.sections[0].born > this.seconds) this.sections.shift();
    this.mesh.visible = this.sections.length > 1;
    if (!this.mesh.visible) return;
    const index = this.mesh.geometry.index!;
    let n = 0;
    this.sections.forEach((s, i) => {
      const age = Math.min(1, (this.time - s.born) / this.seconds);
      this.position.setXYZ(i * 2, s.a.x, s.a.y, s.a.z);
      this.position.setXYZ(i * 2 + 1, s.b.x, s.b.y, s.b.z);
      this.info.setXY(i * 2, age, s.at);
      this.info.setXY(i * 2 + 1, age, s.at);
      if (i === 0 || s.start) return;
      const v = (i - 1) * 2;
      for (const corner of [v, v + 1, v + 2, v + 1, v + 3, v + 2]) index.setX(n++, corner);
    });
    index.needsUpdate = true;
    this.position.needsUpdate = true;
    this.info.needsUpdate = true;
    this.mesh.geometry.setDrawRange(0, n);
    this.mesh.material.uniforms.time.value = this.time;
  }
}
