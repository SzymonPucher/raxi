import * as THREE from 'three';
import { BLOOD_SHAPES, BloodShape, createBloodTexture } from './bloodShapes';

/**
 * How many stains of each kind can be there at once; then the oldest one makes room. Kept apart so that
 * a long drive with bloody tyres does not wipe away the pools.
 */
const ROOM = { pool: 28, splat: 140, drops: 160, streak: 120, smear: 110, tread: 220 } as const satisfies Record<
  BloodShape,
  number
>;
const TOTAL = Object.values(ROOM).reduce((sum, n) => sum + n, 0);

export interface Stain {
  shape: BloodShape;
  x: number;
  y: number;
  z: number;
  /** Which way the surface looks. */
  normal: THREE.Vector3;
  /** Along the surface: the way streaks and smears run. */
  along: THREE.Vector3;
  width: number;
  length: number;
  /** How much of the shape is covered: 0 = only its highest point, 1 = all of it. */
  amount: number;
  /** 1 = as thick as in a pool, 0 = a thin film. */
  opacity: number;
}

const side = new THREE.Vector3();
const forward = new THREE.Vector3();
const matrix = new THREE.Matrix4();

/** All blood that lies on the ground and on walls, in one draw call. */
export class BloodDecals {
  readonly mesh: THREE.InstancedMesh;
  private readonly look: THREE.InstancedBufferAttribute;
  private readonly next: Record<BloodShape, number>;
  private readonly start: Record<BloodShape, number>;
  /** Picks among the cells of a shape in turn. */
  private turn = 0;

  constructor() {
    const geometry = new THREE.BufferGeometry();
    // Lies in the XZ plane, with the shape's upward direction towards +Z
    geometry.setAttribute(
      'position',
      new THREE.Float32BufferAttribute([-0.5, 0, -0.5, 0.5, 0, -0.5, -0.5, 0, 0.5, 0.5, 0, 0.5], 3)
    );
    geometry.setAttribute('normal', new THREE.Float32BufferAttribute([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0], 3));
    geometry.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 1, 1], 2));
    geometry.setIndex([0, 2, 1, 1, 2, 3]);
    this.look = new THREE.InstancedBufferAttribute(new Float32Array(TOTAL * 3), 3);
    this.look.setUsage(THREE.DynamicDrawUsage);
    geometry.setAttribute('look', this.look);
    this.mesh = new THREE.InstancedMesh(geometry, createStainMaterial(createBloodTexture()), TOTAL);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    this.mesh.name = 'Blood';
    let at = 0;
    const start = {} as Record<BloodShape, number>;
    for (const shape of Object.keys(ROOM) as BloodShape[]) {
      start[shape] = at;
      at += ROOM[shape];
    }
    this.start = start;
    this.next = { pool: 0, splat: 0, drops: 0, streak: 0, smear: 0, tread: 0 };
    this.clear();
  }

  /** Returns a number to change the stain with later. */
  add(stain: Stain): number {
    const { shape } = stain;
    const id = this.start[shape] + this.next[shape];
    this.next[shape] = (this.next[shape] + 1) % ROOM[shape];
    this.change(id, stain, this.turn++);
    return id;
  }

  /** Moves or grows a stain that is there already. `pick` chooses among the cells of its shape. */
  change(id: number, stain: Stain, pick: number): void {
    const { normal, along, width, length } = stain;
    side.crossVectors(normal, along).normalize();
    forward.crossVectors(side, normal);
    matrix.makeBasis(side.multiplyScalar(width), normal, forward.multiplyScalar(length));
    matrix.setPosition(stain.x, stain.y, stain.z);
    this.mesh.setMatrixAt(id, matrix);
    const cells = BLOOD_SHAPES[stain.shape];
    this.look.setXYZ(id, cells[pick % cells.length], stain.amount, stain.opacity);
    this.send(this.mesh.instanceMatrix, id);
    this.send(this.look, id);
  }

  private send(attribute: THREE.InstancedBufferAttribute, id: number): void {
    attribute.addUpdateRange(id * attribute.itemSize, attribute.itemSize);
    // Many stains in one frame: sending everything once is cheaper than a long list of pieces
    if (attribute.updateRanges.length > 24) this.sendAll(attribute);
    attribute.needsUpdate = true;
  }

  private sendAll(attribute: THREE.InstancedBufferAttribute): void {
    attribute.clearUpdateRanges();
    // Without a range everything is sent too, but only until another stain adds one
    attribute.addUpdateRange(0, attribute.array.length);
    attribute.needsUpdate = true;
  }

  clear(): void {
    this.mesh.instanceMatrix.array.fill(0);
    this.sendAll(this.mesh.instanceMatrix);
    for (const shape of Object.keys(ROOM) as BloodShape[]) this.next[shape] = 0;
  }

  dispose(): void {
    const material = this.mesh.material as THREE.MeshPhongMaterial;
    (material.userData.shapes as THREE.Texture).dispose();
    material.dispose();
    this.mesh.geometry.dispose();
    this.mesh.dispose();
  }
}

/** Wet and dark where it is thick, brownish and see-through where it is thin. */
function createStainMaterial(shapes: THREE.Texture): THREE.MeshPhongMaterial {
  const mat = new THREE.MeshPhongMaterial({
    color: 0xffffff,
    specular: 0x8c8c8c,
    shininess: 90,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -4,
  });
  mat.userData.shapes = shapes;
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.bloodShapes = { value: shapes };
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        /* glsl */ `#include <common>
        attribute vec3 look;
        varying vec2 vCell;
        varying vec2 vLook;`
      )
      .replace(
        '#include <begin_vertex>',
        /* glsl */ `#include <begin_vertex>
        // Half a point stays free at the edge, or the neighbour in the texture would show
        vCell = (vec2(mod(look.x, 4.0), floor(look.x / 4.0)) + mix(vec2(0.006), vec2(0.994), uv)) / 4.0;
        vLook = look.yz;`
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `#include <common>
        uniform sampler2D bloodShapes;
        varying vec2 vCell;
        varying vec2 vLook;`
      )
      .replace(
        '#include <color_fragment>',
        /* glsl */ `#include <color_fragment>
        float height = texture2D(bloodShapes, vCell).r;
        float rim = 1.0 - vLook.x;
        float detail = fwidth(height);
        float blur = detail * 0.8 + 0.01;
        float cover = smoothstep(rim - blur, rim + blur, height);
        if (cover * vLook.y < 0.02) discard;
        float thick = clamp((height - rim) * 4.5, 0.0, 1.0) * vLook.y;
        diffuseColor.rgb = mix(vec3(0.17, 0.009, 0.007), vec3(0.05, 0.0014, 0.0016), thick);
        diffuseColor.a = cover * vLook.y;
        // What was wiped or rolled out thin is dull
        float wet = smoothstep(0.8, 0.95, vLook.y);
        // Drops of a few pixels are too small to show how they bulge
        float relief = wet * (1.0 - smoothstep(0.025, 0.09, detail));`
      )
      .replace(
        '#include <normal_fragment_maps>',
        /* glsl */ `#include <normal_fragment_maps>
        {
          // The rim of a pool is rounded, which is where wet blood catches the light
          vec3 px = dFdx(-vViewPosition);
          vec3 py = dFdy(-vViewPosition);
          vec2 slope = vec2(dFdx(thick), dFdy(thick)) * 0.03 * relief;
          vec3 r1 = cross(py, normal);
          vec3 r2 = cross(normal, px);
          float det = dot(px, r1);
          vec3 grad = sign(det) * (slope.x * r1 + slope.y * r2);
          grad *= min(1.0, 0.7 * abs(det) / max(length(grad), 1e-12));
          normal = normalize(abs(det) * normal - grad);
        }`
      )
      .replace('#include <specularmap_fragment>', '#include <specularmap_fragment>\nspecularStrength = relief * thick;')
      .replace(
        '#include <opaque_fragment>',
        /* glsl */ `// A thin film of sky on what is wet
        float glance = pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 4.0);
        outgoingLight += vec3(0.30, 0.36, 0.42) * glance * thick * relief * 0.32;
        #include <opaque_fragment>`
      );
  };
  return mat;
}
