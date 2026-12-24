import * as THREE from 'three';
import { effectMaterial } from './effectMaterial';

export type GhostMaterial = ReturnType<typeof createGhostMaterial>;

/**
 * The taxi as a ghost: next to nothing where you look straight at a surface, a bright rim where it
 * turns away, and bands of light that drift upwards. Works for plain and for skinned meshes.
 */
export function createGhostMaterial(strength = 1) {
  const material = effectMaterial({
    vertex: /* glsl */ `
      #include <common>
      #include <skinning_pars_vertex>
      varying vec3 vFacing;
      varying vec3 vEye;
      varying vec3 vWorld;
      void main() {
        vec3 transformed = position;
        vec3 objectNormal = normal;
        #include <skinbase_vertex>
        #include <skinnormal_vertex>
        #include <skinning_vertex>
        vec4 eye = modelViewMatrix * vec4(transformed, 1.0);
        vFacing = normalMatrix * objectNormal;
        vEye = -eye.xyz;
        vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;
        gl_Position = projectionMatrix * eye;
      }`,
    fragment: /* glsl */ `
      uniform float time;
      uniform float strength;
      varying vec3 vFacing;
      varying vec3 vEye;
      varying vec3 vWorld;
      vec4 shade() {
        float rim = pow(1.0 - abs(dot(normalize(vFacing), normalize(vEye))), 2.3);
        float bands = smoothstep(0.55, 1.0, sin(vWorld.y * 26.0 - time * 7.0));
        float mist = fbm(vWorld.xz * 1.6 + vec2(vWorld.y * 2.0 - time * 1.4, time * 0.6));
        vec3 c = mix(vec3(0.36, 0.28, 1.0), vec3(0.5, 0.95, 1.0), clamp(rim * 1.2 + bands * 0.3, 0.0, 1.0));
        return vec4(c, (0.12 + mist * 0.2 + rim * 0.75 + bands * 0.13) * strength);
      }`,
    glow: 0.4,
    uniforms: { time: { value: 0 }, strength: { value: strength } },
  });
  // Hides its own far side, so that the outline stays readable
  material.depthWrite = true;
  return material;
}

const HERE = new THREE.Vector3();
const THEN = new THREE.Vector3();

/** Copies of something that trail behind it and fade, like the pictures of a slow shutter. */
export class AfterImages {
  public readonly group = new THREE.Group();
  private readonly copies: Array<{
    meshes: THREE.Mesh[];
    material: GhostMaterial;
    delay: number;
    strength: number;
  }> = [];
  private readonly past: Array<{ at: number; matrix: THREE.Matrix4 }> = [];
  private time = 0;

  constructor(
    private readonly originals: THREE.Mesh[],
    delays: number[]
  ) {
    delays.forEach((delay, i) => {
      const material = createGhostMaterial();
      material.depthWrite = false;
      const meshes = originals.map((original) => {
        const mesh = new THREE.Mesh(original.geometry, material);
        mesh.matrixAutoUpdate = false;
        mesh.renderOrder = -1 - i;
        this.group.add(mesh);
        return mesh;
      });
      this.copies.push({ meshes, material, delay, strength: 0.4 / (i + 1) });
    });
    this.group.visible = false;
  }

  /** `on` keeps them coming; afterwards they are gone at once. */
  update(dt: number, on: boolean): void {
    this.group.visible = on;
    if (!on) {
      this.past.length = 0;
      return;
    }
    this.time += dt;
    const [lead] = this.originals;
    lead.updateWorldMatrix(true, false);
    this.past.push({ at: this.time, matrix: lead.matrixWorld.clone() });
    while (this.past.length > 2 && this.time - this.past[1].at > 0.4) this.past.shift();
    for (const { meshes, material, delay, strength } of this.copies) {
      const then = this.past.find((p) => this.time - p.at <= delay) ?? this.past[this.past.length - 1];
      for (const mesh of meshes) {
        mesh.matrix.copy(then.matrix);
        mesh.matrixWorldNeedsUpdate = true;
      }
      material.uniforms.time.value = this.time + delay * 9;
      // On top of a car that stands still they would only blind
      HERE.setFromMatrixPosition(lead.matrixWorld);
      const behind = HERE.distanceTo(THEN.setFromMatrixPosition(then.matrix));
      material.uniforms.strength.value = strength * Math.min(1, behind / 1.5);
    }
  }
}
