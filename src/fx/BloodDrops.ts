import * as THREE from 'three';

const MAX_DROPS = 420;
const MAX_MIST = 36;
const GRAVITY = 9.81;
/** A drop never looks wider than this share of its distance, or one right in front of the lens would be a red ball. */
const WIDEST_LOOK = 0.004;

interface Mist {
  age: number;
  life: number;
  from: number;
  to: number;
  opacity: number;
}

const speed = new THREE.Vector3();
const place = new THREE.Vector3();
const turn = new THREE.Quaternion();
const size = new THREE.Vector3();
const matrix = new THREE.Matrix4();
const UP = new THREE.Vector3(0, 1, 0);

/** Blood in the air: single drops that fall where physics takes them, and the fine mist of a hard hit. */
export class BloodDrops {
  readonly group = new THREE.Group();
  private readonly drops: THREE.InstancedMesh;
  private readonly mist: THREE.InstancedMesh;
  /** Place (3), speed (3), size and how much the air slows it, per drop. */
  private readonly state = new Float32Array(MAX_DROPS * 8);
  private count = 0;
  private readonly puffs: Mist[] = [];
  private readonly puffState = new Float32Array(MAX_MIST * 6);
  private readonly veil: THREE.InstancedBufferAttribute;

  constructor() {
    this.group.name = 'BloodDrops';
    this.drops = new THREE.InstancedMesh(
      new THREE.IcosahedronGeometry(1, 0),
      createDropMaterial(),
      MAX_DROPS
    );
    const quad = new THREE.PlaneGeometry(2, 2);
    this.veil = new THREE.InstancedBufferAttribute(new Float32Array(MAX_MIST), 1);
    quad.setAttribute('veil', this.veil);
    this.mist = new THREE.InstancedMesh(quad, createMistMaterial(), MAX_MIST);
    this.mist.renderOrder = 3;
    for (const mesh of [this.drops, this.mist]) {
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.frustumCulled = false;
      mesh.count = 0;
      this.group.add(mesh);
    }
  }

  /** `drag`: share of its speed that a drop loses per second; fine ones lose more. */
  add(at: THREE.Vector3, velocity: THREE.Vector3, radius: number, drag: number): void {
    if (this.count >= MAX_DROPS) return;
    this.state.set([at.x, at.y, at.z, velocity.x, velocity.y, velocity.z, radius, drag], this.count * 8);
    this.count++;
  }

  puff(at: THREE.Vector3, velocity: THREE.Vector3, from: number, to: number, opacity: number, life: number): void {
    if (this.puffs.length >= MAX_MIST) return;
    this.puffState.set([at.x, at.y, at.z, velocity.x, velocity.y, velocity.z], this.puffs.length * 6);
    this.puffs.push({ age: 0, life, from, to, opacity });
  }

  /** `land` is asked for every drop after it moved, and says whether it hit something. */
  update(dt: number, land: (at: THREE.Vector3, velocity: THREE.Vector3, radius: number) => boolean): void {
    this.moveDrops(dt, land);
    this.moveMist(dt);
  }

  private moveDrops(
    dt: number,
    land: (at: THREE.Vector3, velocity: THREE.Vector3, radius: number) => boolean
  ): void {
    const { state, drops } = this;
    for (let i = this.count - 1; i >= 0; i--) {
      const o = i * 8;
      const keep = Math.exp(-state[o + 7] * dt);
      state[o + 3] *= keep;
      state[o + 4] = state[o + 4] * keep - GRAVITY * dt;
      state[o + 5] *= keep;
      for (let k = 0; k < 3; k++) state[o + k] += state[o + 3 + k] * dt;
      place.fromArray(state, o);
      speed.fromArray(state, o + 3);
      if (land(place, speed, state[o + 6])) {
        // The last drop takes the free place
        this.count--;
        state.copyWithin(o, this.count * 8, this.count * 8 + 8);
      }
    }
    for (let i = 0; i < this.count; i++) {
      const o = i * 8;
      speed.fromArray(state, o + 3);
      const fast = speed.length();
      const radius = state[o + 6];
      // Fast drops are drawn out into threads, which makes them thinner
      const stretch = 1 + Math.min(6, fast * 0.42);
      const thin = radius * stretch ** -0.35;
      turn.setFromUnitVectors(UP, speed.divideScalar(fast || 1));
      matrix.compose(place.fromArray(state, o), turn, size.set(thin, radius * stretch, thin));
      drops.setMatrixAt(i, matrix);
    }
    if (drops.count > 0 || this.count > 0) drops.instanceMatrix.needsUpdate = true;
    drops.count = this.count;
  }

  private moveMist(dt: number): void {
    const { puffs, puffState, mist } = this;
    for (let i = puffs.length - 1; i >= 0; i--) {
      puffs[i].age += dt;
      if (puffs[i].age < puffs[i].life) continue;
      const last = puffs.pop()!;
      if (i < puffs.length) {
        puffs[i] = last;
        puffState.copyWithin(i * 6, puffs.length * 6, puffs.length * 6 + 6);
      }
    }
    puffs.forEach((puff, i) => {
      const o = i * 6;
      const keep = Math.exp(-3.2 * dt);
      for (let k = 0; k < 3; k++) {
        puffState[o + 3 + k] *= keep;
        puffState[o + k] += puffState[o + 3 + k] * dt;
      }
      puffState[o + 4] -= 1.6 * dt;
      const t = puff.age / puff.life;
      const grown = puff.from + (puff.to - puff.from) * (1 - (1 - t) ** 2);
      matrix.makeScale(grown, grown, grown).setPosition(puffState[o], puffState[o + 1], puffState[o + 2]);
      mist.setMatrixAt(i, matrix);
      this.veil.setX(i, puff.opacity * (1 - t) ** 1.5);
    });
    if (mist.count > 0 || puffs.length > 0) {
      mist.instanceMatrix.needsUpdate = true;
      this.veil.needsUpdate = true;
    }
    mist.count = puffs.length;
  }

  clear(): void {
    this.count = this.drops.count = this.mist.count = 0;
    this.puffs.length = 0;
  }
}

function createDropMaterial(): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({ color: 0x8c0b0a, emissive: 0x1c0101 });
  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace(
      '#include <begin_vertex>',
      /* glsl */ `#include <begin_vertex>
      float away = max(0.0, -(modelViewMatrix * vec4(instanceMatrix[3].xyz, 1.0)).z);
      transformed *= min(1.0, away * ${WIDEST_LOOK} / max(1e-5, length(instanceMatrix[0].xyz)));`
    );
  };
  return mat;
}

/** Soft red spots that always face the viewer, and thin out right in front of it. */
function createMistMaterial(): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({ color: 0x7d0c0a, transparent: true, depthWrite: false });
  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float veil;\nvarying float vVeil;\nvarying vec2 vSpot;')
      .replace(
        '#include <project_vertex>',
        /* glsl */ `vec4 mvPosition = modelViewMatrix * vec4(instanceMatrix[3].xyz, 1.0);
        mvPosition.xy += position.xy * instanceMatrix[0].x;
        gl_Position = projectionMatrix * mvPosition;
        vVeil = veil * smoothstep(0.4, 3.0, -mvPosition.z);
        vSpot = position.xy;`
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vVeil;\nvarying vec2 vSpot;')
      .replace(
        '#include <color_fragment>',
        /* glsl */ `#include <color_fragment>
        float soft = max(0.0, 1.0 - dot(vSpot, vSpot));
        diffuseColor.a = soft * soft * vVeil;`
      );
  };
  return mat;
}
