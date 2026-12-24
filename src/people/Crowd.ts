import * as THREE from 'three';
import { BLOOD_GLSL } from '../fx/bloodShader';
import type { LimpBody } from './LimpBody';
import type { WorldPose } from './Ragdoll';
import {
  Clip,
  ClipName,
  PersonModel,
  PersonModelName,
  Rig,
  TINTS,
  getPersonModel,
} from './PeopleModels';

/** Colours of someone, in the order of TINTS. Missing ones are white. */
export interface PersonColors {
  skin?: number;
  hair?: number;
  top?: number;
  bottom?: number;
}

/** At most this many people at once. */
const CAPACITY = 160;
/** The detailed model is used up to here, the simple one beyond. */
const NEAR_RANGE = 30;
/** Beyond this people move at a third of the frame rate, which cannot be seen from there. */
const SMOOTH_RANGE = 55;
const DRAW_RANGE = 190;
const BONES = 22;
/** Someone can bleed in this many places. */
export const MAX_WOUNDS = 8;
const WOUNDS_AT = BONES * 3 + TINTS.length;
/**
 * One row per person: three texels per bone (a 3 × 4 matrix), the colours, the number of wounds and
 * then the wounds themselves.
 */
export const ROW_TEXELS = WOUNDS_AT + 1 + MAX_WOUNDS;
/** Paving and sidewalks are drawn this far above the physics ground. */
export const GROUND_LIFT = 0.045;

const HEAD_TURN_LIMIT = 1.15;

/** Someone in the crowd. Set where they are and what they do; Crowd.update moves and draws them. */
export class Person {
  readonly position = new THREE.Vector3();
  yaw = 0;
  scale = 1;
  /** Speed of the current movement; 1 = as made in Blender. */
  rate = 1;
  /** If set, position and yaw are relative to this object. */
  mount: THREE.Object3D | null = null;
  /** Where to look, as an angle to the left of straight ahead. 0 = wherever the movement looks. */
  lookYaw = 0;
  /** Set once the physics moves this person instead of a movement made in Blender. */
  limp: LimpBody | null = null;

  time = 0;
  /** The mesh that draws this person now and their place in it, for those who move between steps. */
  mesh: THREE.InstancedMesh | null = null;
  slot = 0;
  private clip: Clip;
  private fade = 1;
  private fadeSpeed = 0;
  private headYaw = 0;
  private age: number;
  private readonly turns: Float32Array;
  private readonly hips = new Float32Array(3);
  /** The pose when the last movement was broken off. */
  private readonly fromTurns: Float32Array;
  private readonly fromHips = new Float32Array(3);
  private posed = false;

  constructor(
    readonly name: PersonModelName,
    readonly model: PersonModel,
    readonly row: number,
    clip: ClipName
  ) {
    this.turns = new Float32Array(BONES * 4);
    this.fromTurns = new Float32Array(BONES * 4);
    this.clip = model.rig.clips.get(clip)!;
    this.age = row;
  }

  get clipName(): ClipName {
    return this.clip.name;
  }

  /** True once a movement that does not repeat has ended. */
  get finished(): boolean {
    return !this.clip.loop && this.time >= this.clip.duration;
  }

  /** Goes over to another movement. `at` is where in it to start, from 0 to 1. */
  play(name: ClipName, fade = 0.25, at = 0): void {
    if (name === this.clip.name && this.clip.loop) return;
    this.clip = this.model.rig.clips.get(name)!;
    this.time = at * this.clip.duration;
    this.rate = 1;
    if (this.posed && fade > 0) {
      this.fromTurns.set(this.turns);
      this.fromHips.set(this.hips);
      this.fade = 0;
      this.fadeSpeed = 1 / fade;
    } else this.fade = 1;
  }

  /** Sets the pace of a walk so that the feet stay put on the ground. */
  walkAt(speed: number): void {
    const { stride, duration } = this.clip;
    if (stride > 0) this.rate = (speed / (stride * this.scale)) * duration;
  }

  /** Moves on by dt and writes the bones to `out` (see ROW_TEXELS). */
  update(dt: number, distance: number, out: Float32Array): boolean {
    this.time += dt * this.rate;
    const { duration, loop } = this.clip;
    if (loop) this.time = ((this.time % duration) + duration) % duration;
    else this.time = Math.min(this.time, duration);
    if (this.fade < 1) this.fade = Math.min(1, this.fade + dt * this.fadeSpeed);
    const wanted = THREE.MathUtils.clamp(this.lookYaw, -HEAD_TURN_LIMIT, HEAD_TURN_LIMIT);
    this.headYaw += (wanted - this.headYaw) * (1 - Math.exp(-dt * 7));

    this.age++;
    if (this.posed && distance > SMOOTH_RANGE && this.age % 3 !== 0) return false;
    this.pose(out);
    return true;
  }

  /** Writes the bones for the present moment, which leaves them in `worldTurns` and `worldPlaces` too. */
  pose(out: Float32Array): void {
    this.samplePose();
    writeBones(this.model.rig, this.turns, this.hips, this.headYaw, out, this.row * ROW_TEXELS * 4);
    this.posed = true;
  }

  private samplePose(): void {
    const { turns, hips, frames, duration } = this.clip;
    const n = this.model.rig.parents.length * 4;
    const f = Math.min((this.time / duration) * (frames - 1), frames - 1.0001);
    const a = Math.floor(f);
    const t = f - a;
    blendTurns(turns, a * n, turns, (a + 1) * n, t, this.turns, n);
    for (let k = 0; k < 3; k++) {
      this.hips[k] = hips[a * 3 + k] + (hips[a * 3 + 3 + k] - hips[a * 3 + k]) * t;
    }
    if (this.fade < 1) {
      const w = this.fade * this.fade * (3 - 2 * this.fade);
      blendTurns(this.fromTurns, 0, this.turns, 0, w, this.turns, n);
      for (let k = 0; k < 3; k++) {
        this.hips[k] = this.fromHips[k] + (this.hips[k] - this.fromHips[k]) * w;
      }
    }
  }
}

/** Straight-line blend of unit quaternions the short way round, made unit length again. */
function blendTurns(
  a: Float32Array,
  ai: number,
  b: Float32Array,
  bi: number,
  t: number,
  out: Float32Array,
  length: number
): void {
  for (let i = 0; i < length; i += 4) {
    const ax = a[ai + i];
    const ay = a[ai + i + 1];
    const az = a[ai + i + 2];
    const aw = a[ai + i + 3];
    const bx = b[bi + i];
    const by = b[bi + i + 1];
    const bz = b[bi + i + 2];
    const bw = b[bi + i + 3];
    const s = ax * bx + ay * by + az * bz + aw * bw < 0 ? -t : t;
    const r = 1 - t;
    const x = ax * r + bx * s;
    const y = ay * r + by * s;
    const z = az * r + bz * s;
    const w = aw * r + bw * s;
    const k = 1 / Math.sqrt(x * x + y * y + z * z + w * w);
    out[i] = x * k;
    out[i + 1] = y * k;
    out[i + 2] = z * k;
    out[i + 3] = w * k;
  }
}

const worldTurns = new Float32Array(BONES * 4);
const worldPlaces = new Float32Array(BONES * 3);

/** Places the bones one after the other and stores the way from the skin at rest to each of them. */
function writeBones(
  rig: Rig,
  turns: Float32Array,
  hips: Float32Array,
  headYaw: number,
  out: Float32Array,
  at: number
): void {
  const { parents, offsets, unbindTurns, unbindShifts } = rig;
  for (let i = 0; i < parents.length; i++) {
    const q = i * 4;
    let x = turns[q];
    let y = turns[q + 1];
    let z = turns[q + 2];
    let w = turns[q + 3];
    let px: number;
    let py: number;
    let pz: number;
    const parent = parents[i];
    if (parent < 0) {
      px = hips[0];
      py = hips[1];
      pz = hips[2];
    } else {
      const p = parent * 4;
      const ax = worldTurns[p];
      const ay = worldTurns[p + 1];
      const az = worldTurns[p + 2];
      const aw = worldTurns[p + 3];
      const ox = offsets[i * 3];
      const oy = offsets[i * 3 + 1];
      const oz = offsets[i * 3 + 2];
      const tx = 2 * (ay * oz - az * oy);
      const ty = 2 * (az * ox - ax * oz);
      const tz = 2 * (ax * oy - ay * ox);
      px = worldPlaces[parent * 3] + ox + aw * tx + ay * tz - az * ty;
      py = worldPlaces[parent * 3 + 1] + oy + aw * ty + az * tx - ax * tz;
      pz = worldPlaces[parent * 3 + 2] + oz + aw * tz + ax * ty - ay * tx;
      const lx = x;
      const ly = y;
      const lz = z;
      const lw = w;
      x = aw * lx + ax * lw + ay * lz - az * ly;
      y = aw * ly - ax * lz + ay * lw + az * lx;
      z = aw * lz + ax * ly - ay * lx + az * lw;
      w = aw * lw - ax * lx - ay * ly - az * lz;
    }
    if (headYaw !== 0 && (i === rig.neck || i === rig.head)) {
      // Half in the neck, half in the head, about the upright axis
      const s = Math.sin(headYaw * 0.25);
      const c = Math.cos(headYaw * 0.25);
      const lx = x;
      const ly = y;
      const lz = z;
      const lw = w;
      x = c * lx + s * lz;
      y = c * ly + s * lw;
      z = c * lz - s * lx;
      w = c * lw - s * ly;
    }
    worldTurns[q] = x;
    worldTurns[q + 1] = y;
    worldTurns[q + 2] = z;
    worldTurns[q + 3] = w;
    worldPlaces[i * 3] = px;
    worldPlaces[i * 3 + 1] = py;
    worldPlaces[i * 3 + 2] = pz;

    // Turn and shift of "undo the rest pose, then take the bone's place"
    const ux = unbindTurns[q];
    const uy = unbindTurns[q + 1];
    const uz = unbindTurns[q + 2];
    const uw = unbindTurns[q + 3];
    const rx = w * ux + x * uw + y * uz - z * uy;
    const ry = w * uy - x * uz + y * uw + z * ux;
    const rz = w * uz + x * uy - y * ux + z * uw;
    const rw = w * uw - x * ux - y * uy - z * uz;
    const sx = unbindShifts[i * 3];
    const sy = unbindShifts[i * 3 + 1];
    const sz = unbindShifts[i * 3 + 2];
    const tx = 2 * (y * sz - z * sy);
    const ty = 2 * (z * sx - x * sz);
    const tz = 2 * (x * sy - y * sx);
    const o = at + i * 12;
    out[o] = 1 - 2 * (ry * ry + rz * rz);
    out[o + 1] = 2 * (rx * ry - rw * rz);
    out[o + 2] = 2 * (rx * rz + rw * ry);
    out[o + 3] = px + sx + w * tx + y * tz - z * ty;
    out[o + 4] = 2 * (rx * ry + rw * rz);
    out[o + 5] = 1 - 2 * (rx * rx + rz * rz);
    out[o + 6] = 2 * (ry * rz - rw * rx);
    out[o + 7] = py + sy + w * ty + z * tx - x * tz;
    out[o + 8] = 2 * (rx * rz - rw * ry);
    out[o + 9] = 2 * (ry * rz + rw * rx);
    out[o + 10] = 1 - 2 * (rx * rx + ry * ry);
    out[o + 11] = pz + sz + w * tz + x * ty - y * tx;
  }
}

interface Body {
  near: THREE.InstancedMesh;
  far: THREE.InstancedMesh;
}

/**
 * Draws all people: one draw call per model in use, however many wear it. Bones are worked out here
 * and handed to the graphics card in one small float texture, a row per person.
 */
export class Crowd {
  readonly group = new THREE.Group();
  private readonly people = new Set<Person>();
  private readonly freeRows = Array.from({ length: CAPACITY }, (_, i) => CAPACITY - 1 - i);
  private readonly bodies = new Map<PersonModelName, Body>();
  private readonly data = new Float32Array(ROW_TEXELS * CAPACITY * 4);
  private readonly texture = new THREE.DataTexture(
    this.data,
    ROW_TEXELS,
    CAPACITY,
    THREE.RGBAFormat,
    THREE.FloatType
  );
  private readonly material = createPersonMaterial(this.texture);
  private readonly depthMaterial = createPersonDepthMaterial(this.texture);

  constructor() {
    this.group.name = 'Crowd';
  }

  /** Null when the models are not loaded (headless tests) or the crowd is full. */
  add(name: PersonModelName, clip: ClipName, colors: PersonColors = {}): Person | null {
    const model = getPersonModel(name);
    const row = model ? this.freeRows.pop() : undefined;
    if (!model || row === undefined) return null;
    const person = new Person(name, model, row, clip);
    this.people.add(person);
    this.paint(person, colors);
    this.paintWounds(person, []);
    return person;
  }

  remove(person: Person | null | undefined): void {
    if (person && this.people.delete(person)) this.freeRows.push(person.row);
  }

  /** Lets go of someone's movement: from now on their body goes where the physics takes it. */
  makeLimp(person: Person, limp: LimpBody): void {
    person.limp = limp;
    person.mount = null;
  }

  /** Someone who looks just like `person`, for a part that is drawn by itself. Null if the crowd is full. */
  copy(person: Person): Person | null {
    const copy = this.add(person.name, person.clipName);
    if (!copy) return null;
    copy.scale = person.scale;
    const row = (p: Person) => p.row * ROW_TEXELS * 4;
    this.data.copyWithin(row(copy), row(person), row(person) + ROW_TEXELS * 4);
    return copy;
  }

  /** How someone stands in the world right now, bone by bone. */
  worldPose(person: Person): WorldPose {
    person.pose(this.data);
    place(person);
    const position = new THREE.Vector3();
    const turn = new THREE.Quaternion();
    matrix.decompose(position, turn, size);
    return { turns: worldTurns.slice(), places: worldPlaces.slice(), position, turn, scale: size.x };
  }

  /** Shows blood on someone: places on the skin at rest, with how far it has spread from there. */
  paintWounds(person: Person, wounds: ReadonlyArray<{ at: THREE.Vector3; radius: number }>): void {
    const o = (person.row * ROW_TEXELS + WOUNDS_AT) * 4;
    const count = Math.min(wounds.length, MAX_WOUNDS);
    this.data[o] = count;
    for (let i = 0; i < count; i++) {
      wounds[i].at.toArray(this.data, o + 4 + i * 4);
      this.data[o + 7 + i * 4] = wounds[i].radius;
    }
    this.texture.needsUpdate = true;
  }

  paint(person: Person, colors: PersonColors): void {
    const { skin = 0xffffff, hair = 0xffffff, top = 0xffffff, bottom = 0xffffff } = colors;
    const color = new THREE.Color();
    // Stubble on a shaved head: skin with some of the hair showing through
    const shaved = new THREE.Color(skin).lerp(new THREE.Color(hair), 0.35).getHex();
    [skin, hair, top, bottom, shaved].forEach((hex, i) => {
      color.setHex(hex).toArray(this.data, (person.row * ROW_TEXELS + BONES * 3 + i) * 4);
    });
  }

  /** Moves everyone on by dt and draws those within reach of the viewer at (x, z). */
  update(dt: number, x: number, z: number): void {
    for (const body of this.bodies.values()) body.near.count = body.far.count = 0;
    let changed = false;
    for (const person of this.people) {
      person.mesh = null;
      place(person);
      const distance = Math.hypot(matrix.elements[12] - x, matrix.elements[14] - z);
      if (distance > DRAW_RANGE) continue;
      if (!person.limp) changed = person.update(dt, distance, this.data) || changed;
      const { near, far } = this.bodyOf(person.name);
      const mesh = distance < NEAR_RANGE ? near : far;
      const i = mesh.count++;
      mesh.setMatrixAt(i, matrix);
      (mesh.geometry.getAttribute('person') as THREE.InstancedBufferAttribute).setX(i, person.row);
      person.mesh = mesh;
      person.slot = i;
    }
    for (const { near, far } of this.bodies.values()) {
      for (const mesh of [near, far]) {
        mesh.visible = mesh.count > 0;
        if (!mesh.visible) continue;
        sendUsed(mesh.instanceMatrix, mesh.count);
        sendUsed(mesh.geometry.getAttribute('person') as THREE.InstancedBufferAttribute, mesh.count);
      }
    }
    if (changed) this.texture.needsUpdate = true;
  }

  /**
   * Draws those whom the physics moves, `alpha` of the way from the last step to the one before now.
   * The taxi is drawn that way too, so a body on its bonnet stays there.
   */
  updateLimp(alpha: number): void {
    for (const person of this.people) {
      const { limp, mesh } = person;
      if (!limp || !mesh || !limp.pose(alpha)) continue;
      limp.writeBones(person.model.rig, this.data, person.row * ROW_TEXELS * 4);
      place(person);
      mesh.setMatrixAt(person.slot, matrix);
      sendUsed(mesh.instanceMatrix, mesh.count);
      this.texture.needsUpdate = true;
    }
  }

  dispose(): void {
    this.texture.dispose();
    this.material.dispose();
    this.depthMaterial.dispose();
    for (const { near, far } of this.bodies.values()) {
      near.dispose();
      far.dispose();
    }
  }

  private bodyOf(name: PersonModelName): Body {
    let body = this.bodies.get(name);
    if (!body) {
      const model = getPersonModel(name)!;
      body = { near: this.instances(model.near), far: this.instances(model.far) };
      this.bodies.set(name, body);
    }
    return body;
  }

  private instances(shape: THREE.BufferGeometry): THREE.InstancedMesh {
    const geometry = new THREE.BufferGeometry();
    geometry.setIndex(shape.index);
    for (const [name, attribute] of Object.entries(shape.attributes)) {
      geometry.setAttribute(name, attribute);
    }
    const rows = new THREE.InstancedBufferAttribute(new Float32Array(CAPACITY), 1);
    geometry.setAttribute('person', rows.setUsage(THREE.DynamicDrawUsage));
    const mesh = new THREE.InstancedMesh(geometry, this.material, CAPACITY);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.customDepthMaterial = this.depthMaterial;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.frustumCulled = false; // they are spread around the player
    mesh.count = 0;
    this.group.add(mesh);
    return mesh;
  }
}

const matrix = new THREE.Matrix4();
const upright = new THREE.Vector3(0, 1, 0);
const turn = new THREE.Quaternion();
const size = new THREE.Vector3();

/** Only the places in use go to the graphics card. */
function sendUsed(attribute: THREE.InstancedBufferAttribute, count: number): void {
  attribute.clearUpdateRanges();
  attribute.addUpdateRange(0, count * attribute.itemSize);
  attribute.needsUpdate = true;
}

/** Leaves the person's place in `matrix`. */
function place(person: Person): void {
  if (person.limp) {
    // Their bones are placed as in the world, only counted from here
    matrix.makeScale(person.scale, person.scale, person.scale).setPosition(person.limp.root);
    return;
  }
  turn.setFromAxisAngle(upright, person.yaw);
  matrix.compose(person.position, turn, size.setScalar(person.scale));
  if (person.mount) {
    person.mount.updateWorldMatrix(true, false);
    matrix.premultiply(person.mount.matrixWorld);
  }
}

const SKIN_HEAD = /* glsl */ `#include <common>
attribute vec4 bone;
attribute vec4 boneWeight;
attribute float person;
uniform highp sampler2D peopleMap;
mat4 boneAt(float index) {
  int x = int(index + 0.5) * 3;
  int y = int(person + 0.5);
  return transpose(mat4(
    texelFetch(peopleMap, ivec2(x, y), 0),
    texelFetch(peopleMap, ivec2(x + 1, y), 0),
    texelFetch(peopleMap, ivec2(x + 2, y), 0),
    vec4(0.0, 0.0, 0.0, 1.0)));
}
mat4 poseMatrix() {
  mat4 m = boneAt(bone.x) * boneWeight.x;
  if (boneWeight.y > 0.0) m += boneAt(bone.y) * boneWeight.y;
  if (boneWeight.z > 0.0) m += boneAt(bone.z) * boneWeight.z;
  if (boneWeight.w > 0.0) m += boneAt(bone.w) * boneWeight.w;
  return m / m[3][3];
}`;

function createPersonMaterial(people: THREE.Texture): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({ vertexColors: true });
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.peopleMap = { value: people };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', SKIN_HEAD)
      .replace(
        '#include <color_vertex>',
        /* glsl */ `#include <color_vertex>
        int tint = int(color.a * ${TINTS.length.toFixed(1)} + 0.5);
        if (tint > 0) {
          vColor.rgb *= texelFetch(peopleMap, ivec2(${BONES * 3 - 1} + tint, int(person + 0.5)), 0).rgb;
        }
        vColor.a = 1.0;
        vSkinAt = position;
        vBlood = 0.0;
        int row = int(person + 0.5);
        int wounds = int(texelFetch(peopleMap, ivec2(${WOUNDS_AT}, row), 0).x + 0.5);
        for (int i = 0; i < wounds; i++) {
          vec4 wound = texelFetch(peopleMap, ivec2(${WOUNDS_AT + 1} + i, row), 0);
          vBlood = max(vBlood, 1.0 - distance(position, wound.xyz) / wound.w);
        }`
      )
      .replace(
        '#include <beginnormal_vertex>',
        'mat4 pose = poseMatrix();\nvec3 objectNormal = mat3(pose) * normal;'
      )
      .replace('#include <begin_vertex>', 'vec3 transformed = (pose * vec4(position, 1.0)).xyz;');
    shader.vertexShader = shader.vertexShader.replace(
      'uniform highp sampler2D peopleMap;',
      'uniform highp sampler2D peopleMap;\nvarying vec3 vSkinAt;\nvarying float vBlood;'
    );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vSkinAt;\nvarying float vBlood;\n${BLOOD_GLSL}`)
      .replace(
        '#include <color_fragment>',
        /* glsl */ `#include <color_fragment>
        if (vBlood > 0.0) diffuseColor.rgb = bloodied(diffuseColor.rgb, vBlood, vSkinAt);`
      );
  };
  return mat;
}

function createPersonDepthMaterial(people: THREE.Texture): THREE.MeshDepthMaterial {
  const mat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.peopleMap = { value: people };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', SKIN_HEAD)
      .replace(
        '#include <begin_vertex>',
        'vec3 transformed = (poseMatrix() * vec4(position, 1.0)).xyz;'
      );
  };
  return mat;
}
