import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

/** Metres from the taxi to the edge of the lit ground, and squares along each side of the grid */
const REACH = 8;
const SQUARES = 12;
const LIFT = 0.1;

/** Light the taxi throws on the road around it: neon under the sills, the dots of a disco ball, a siren. */
export class FloorLight {
  public readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly position: THREE.BufferAttribute;
  private readonly uniforms = {
    time: { value: 0 },
    /** Brightness of the neon, how many colours it runs through and how far along it is */
    neon: { value: 0 },
    colors: { value: 1 },
    disco: { value: 0 },
    siren: { value: 0 },
  };

  constructor(private readonly groundAt: (x: number, z: number) => number) {
    const n = SQUARES + 1;
    this.position = new THREE.BufferAttribute(new Float32Array(n * n * 3), 3).setUsage(THREE.DynamicDrawUsage);
    const at = new Float32Array(n * n * 2);
    const index: number[] = [];
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < n; j++) {
        at.set([((i / SQUARES) * 2 - 1) * REACH, ((j / SQUARES) * 2 - 1) * REACH], (i * n + j) * 2);
        if (i === SQUARES || j === SQUARES) continue;
        const a = i * n + j;
        index.push(a, a + n, a + 1, a + 1, a + n, a + n + 1);
      }
    }
    const geometry = new THREE.BufferGeometry()
      .setAttribute('position', this.position)
      .setAttribute('at', new THREE.BufferAttribute(at, 2));
    geometry.setIndex(index);
    this.mesh = new THREE.Mesh(
      geometry,
      effectMaterial({
        vertex: /* glsl */ `
          attribute vec2 at; // metres to the right and to the front of the taxi
          varying vec2 vAt;
          void main() {
            vAt = at;
            gl_Position = projectionMatrix * nearer(viewMatrix * vec4(position, 1.0), 0.5);
          }`,
        fragment: /* glsl */ `
          uniform float time;
          uniform float neon;
          uniform float colors;
          uniform float disco;
          uniform float siren;
          varying vec2 vAt;
          vec3 hue(float h) {
            return clamp(abs(fract(h + vec3(0.0, 0.667, 0.333)) * 6.0 - 3.0) - 1.0, 0.0, 1.0);
          }
          vec4 shade() {
            vec3 light = vec3(0.0);
            float reach = length(vAt);
            // Neon: brightest along the outline of the taxi, soft under it and further out
            vec2 q = abs(vAt) - vec2(0.72, 2.1);
            float gap = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
            float halo = exp(-abs(gap) * (gap > 0.0 ? 1.7 : 2.6)) * neon;
            float turn = atan(vAt.x, vAt.y) / 6.28318;
            float h = colors < 1.5 ? 0.88 : colors < 2.5 ? (vAt.y > 0.0 ? 0.5 : 0.88) : turn - time * 0.35;
            light += mix(hue(h), vec3(1.0), 0.18) * halo;
            // Disco: rings of dots, every other one going round the other way
            if (disco > 0.0) {
              float r = reach / 1.15;
              float ring = floor(r);
              float dots = 5.0 + ring * 5.0;
              float a = (turn + time * (mod(ring, 2.0) < 0.5 ? 0.045 : -0.06)) * dots;
              vec2 cell = vec2((fract(a) - 0.5) * reach * 6.28318 / dots, (fract(r) - 0.5) * 1.15);
              float id = hash(vec2(mod(floor(a), dots), ring + 3.0));
              float spot = smoothstep(0.34, 0.16, length(cell * vec2(1.0, 1.15)));
              float blink = 0.45 + 0.55 * sin(time * (2.0 + id * 3.0) + id * 40.0);
              light += mix(hue(id + time * 0.05), vec3(1.0), 0.06) * spot * blink * disco * step(1.0, ring);
            }
            light += vec3(0.12, 0.3, 1.0) * siren * 1.6 / (1.0 + reach * reach * 0.16);
            float edge = smoothstep(${REACH.toFixed(1)}, ${(REACH * 0.55).toFixed(1)}, reach);
            float strength = max(light.r, max(light.g, light.b));
            return strength > 0.0 ? vec4(light / strength, min(1.0, strength) * edge) : vec4(0.0);
          }`,
        glow: 0.75,
        uniforms: this.uniforms,
      })
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 1;
    this.mesh.visible = false;
  }

  /**
   * `neon` 0..3 copies of the lights under the sills, `disco` and `siren` 0..1.
   * (x, z) is the taxi, (dirX, dirZ) where it faces.
   */
  update(
    dt: number,
    place: { x: number; z: number; dirX: number; dirZ: number },
    light: { neon: number; brightness: number; disco: number; siren: number }
  ): void {
    const { neon, brightness, disco, siren } = light;
    this.mesh.visible = neon * brightness > 0 || disco > 0.01 || siren > 0.01;
    if (!this.mesh.visible) return;
    this.uniforms.time.value += dt;
    this.uniforms.neon.value = neon > 0 ? brightness * (0.65 + neon * 0.12) : 0;
    this.uniforms.colors.value = neon;
    this.uniforms.disco.value = disco;
    this.uniforms.siren.value = siren;
    const { x, z, dirX, dirZ } = place;
    const at = this.mesh.geometry.getAttribute('at');
    for (let i = 0; i < at.count; i++) {
      const right = at.getX(i);
      const front = at.getY(i);
      const px = x - dirZ * right + dirX * front;
      const pz = z + dirX * right + dirZ * front;
      this.position.setXYZ(i, px, this.groundAt(px, pz) + LIFT, pz);
    }
    this.position.needsUpdate = true;
  }
}
