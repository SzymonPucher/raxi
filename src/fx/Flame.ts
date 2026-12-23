import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

export interface FlameLook {
  /** Colour of the hot part near the nozzle and of the tip */
  hot: number;
  tip: number;
  /** Bright diamonds in the stream, as behind a jet engine */
  diamonds?: boolean;
}

/** Open tube of length 1 along +Z that narrows to a point; its mouth has radius 1 at the origin. */
function createFlameGeometry(): THREE.BufferGeometry {
  const profile = [
    [0.8, 0],
    [1.0, 0.06],
    [1.05, 0.16],
    [0.92, 0.36],
    [0.66, 0.6],
    [0.34, 0.82],
    [0.02, 1],
  ].map(([r, z]) => new THREE.Vector2(r, z));
  const geometry = new THREE.LatheGeometry(profile, 14);
  geometry.rotateX(Math.PI * 0.5);
  return geometry;
}

const geometry = createFlameGeometry();

/** The flame of an exhaust or a rocket. Point its +Z away from the nozzle. */
export class Flame {
  public readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private power = 0;
  private time = Math.random() * 10;

  constructor(
    private readonly radius: number,
    private readonly length: number,
    look: FlameLook
  ) {
    this.mesh = new THREE.Mesh(
      geometry,
      effectMaterial({
        vertex: /* glsl */ `
          varying vec2 vUv;
          varying float vFacing;
          void main() {
            vUv = uv;
            vec4 eye = modelViewMatrix * vec4(position, 1.0);
            vFacing = abs(dot(normalize(normalMatrix * normal), normalize(-eye.xyz)));
            gl_Position = projectionMatrix * eye;
          }`,
        fragment: /* glsl */ `
          uniform vec3 hot;
          uniform vec3 tip;
          uniform float time;
          uniform float power;
          uniform float diamonds;
          varying vec2 vUv;
          varying float vFacing;
          vec4 shade() {
            float along = vUv.y;
            float lick = fbm(vec2(vUv.x * 9.0, along * 4.5 - time * 11.0));
            float body = smoothstep(1.0, 0.25, along + (1.0 - lick) * 0.5 * along);
            float soft = pow(vFacing, 1.4);
            float gem = diamonds * pow(max(0.0, sin(along * 26.0 - 0.6)), 6.0) * smoothstep(0.75, 0.1, along) * soft;
            vec3 c = mix(hot, tip, smoothstep(0.05, 0.75, along));
            c = mix(c, vec3(1.0), clamp(gem + pow(max(0.0, 1.0 - along * 2.6), 2.0) * soft * 0.9, 0.0, 1.0));
            return vec4(c, clamp((body * (0.25 + soft * 0.85) + gem) * power, 0.0, 1.0));
          }`,
        glow: 0.55,
        side: THREE.DoubleSide,
        uniforms: {
          hot: { value: new THREE.Color(look.hot) },
          tip: { value: new THREE.Color(look.tip) },
          time: { value: 0 },
          power: { value: 0 },
          diamonds: { value: look.diamonds ? 1 : 0 },
        },
      })
    );
    this.mesh.visible = false;
    this.mesh.renderOrder = 5;
  }

  setColors(hot: number, tip: number): void {
    this.mesh.material.uniforms.hot.value.setHex(hot);
    this.mesh.material.uniforms.tip.value.setHex(tip);
  }

  /** Burns up or dies down towards `target` (0..1, a little above for a fierce one). */
  update(dt: number, target: number): void {
    this.time += dt;
    this.power += (target - this.power) * Math.min(1, dt * (target > this.power ? 26 : 11));
    this.mesh.visible = this.power > 0.03;
    if (!this.mesh.visible) return;
    const { uniforms } = this.mesh.material;
    uniforms.time.value = this.time;
    uniforms.power.value = Math.min(1.2, this.power * 1.15);
    const flicker = 0.88 + 0.12 * Math.sin(this.time * 61) + 0.08 * Math.sin(this.time * 97);
    const thick = this.radius * (0.65 + 0.35 * this.power);
    this.mesh.scale.set(thick, thick, this.length * this.power * flicker);
  }
}
