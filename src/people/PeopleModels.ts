import * as THREE from 'three';
import { GLTF, GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import peopleUrl from '../assets/models/people.glb?url';

/**
 * People, their movements and the onewheel board, made in Blender
 * (blender/build_people.py → src/assets/models/people.glb).
 *
 * Everyone faces +Z with their feet at the origin. There are two skeletons, 'man' and 'woman', with
 * the same bones and the same clips. A person is one mesh: the material names only say which colour a
 * part gets, and the colours are baked into the vertices here. Everyone also has a simple '_far' model.
 */
export type OneWheelModelName = 'fatMan' | 'pregnantWoman' | 'skinnyMan';
export type PersonModelName =
  | 'manJacket'
  | 'manHoodie'
  | 'manShirt'
  | 'manSummer'
  | 'manOld'
  | 'womanCoat'
  | 'womanDress'
  | 'womanJumper'
  | 'womanSport'
  | 'womanOld'
  | 'regular'
  | 'businessman'
  | 'thrillSeeker'
  | 'grandma'
  | 'tourist'
  | 'celebrity'
  | 'lateGroom'
  | OneWheelModelName;

export const PERSON_MODEL_NAMES: readonly PersonModelName[] = [
  'manJacket',
  'manHoodie',
  'manShirt',
  'manSummer',
  'manOld',
  'womanCoat',
  'womanDress',
  'womanJumper',
  'womanSport',
  'womanOld',
  'regular',
  'businessman',
  'thrillSeeker',
  'grandma',
  'tourist',
  'celebrity',
  'lateGroom',
  'fatMan',
  'pregnantWoman',
  'skinnyMan',
];

/** Movements that end instead of starting over. */
const ONE_SHOT = ['leap', 'fist'] as const;
const LOOPS = [
  'walk',
  'walkBrisk',
  'walkStroll',
  'walkSway',
  'walkPhone',
  'walkBag',
  'walkOld',
  'idle',
  'idlePhone',
  'idleOld',
  'idleWatch',
  'hail',
  'hailBig',
  'hailGentle',
  'hailStar',
  'sit',
  'sitPhone',
  'sitTalk',
  'rideHeavy',
  'rideMum',
  'rideWobbly',
] as const;
export type ClipName = (typeof ONE_SHOT)[number] | (typeof LOOPS)[number];
export const CLIP_NAMES: readonly ClipName[] = [...LOOPS, ...ONE_SHOT];

/** Parts whose colour differs from person to person. The number is kept in the vertices. */
export const TINTS = ['Skin', 'Hair', 'Top', 'Bottom', 'Shaved'] as const;

export interface Clip {
  name: ClipName;
  duration: number;
  loop: boolean;
  /** Metres covered in one round of a walk, 0 for everything else. */
  stride: number;
  frames: number;
  /** Turn of every bone against its parent: frames × bones × 4. */
  turns: Float32Array;
  /** Place of the hips: frames × 3. */
  hips: Float32Array;
}

export interface Rig {
  /** What each bone is called in Blender, without dots: 'upperArmL'. */
  names: string[];
  /** Index of the parent of each bone; parents come first. */
  parents: number[];
  /** Place of each bone in its parent. */
  offsets: Float32Array;
  /** From the skin at rest to the bone: turns (× 4) and shifts (× 3). */
  unbindTurns: Float32Array;
  unbindShifts: Float32Array;
  head: number;
  neck: number;
  clips: Map<ClipName, Clip>;
}

export interface PersonModel {
  rig: Rig;
  near: THREE.BufferGeometry;
  far: THREE.BufferGeometry;
}

interface PeopleModels {
  people: Map<PersonModelName, PersonModel>;
  board: THREE.Object3D;
  boardWheel: THREE.Object3D;
}

/** Clips are read this many times a second and blended in between. */
export const CLIP_FPS = 30;

let models: PeopleModels | null = null;

/** Downloads the models. Must finish before the first world is built. */
export async function loadPeopleModels(): Promise<void> {
  if (!models) registerPeopleModels(await new GLTFLoader().loadAsync(peopleUrl));
}

/** Null until the models are loaded (headless tests never load them). */
export function getPersonModel(name: PersonModelName): PersonModel | null {
  return models?.people.get(name) ?? null;
}

export function registerPeopleModels(gltf: Pick<GLTF, 'scene' | 'animations'>): void {
  gltf.scene.updateMatrixWorld(true);
  const find = (name: string): THREE.Object3D => {
    const found = gltf.scene.getObjectByName(name);
    if (!found) throw new Error(`people.glb has no "${name}"`);
    return found;
  };
  const rigs = new Map<string, { rig: Rig; order: Map<string, number> }>();
  const people = new Map<PersonModelName, PersonModel>();
  for (const name of PERSON_MODEL_NAMES) {
    const near = find(name);
    const armature = near.parent!;
    let entry = rigs.get(armature.name);
    if (!entry) rigs.set(armature.name, (entry = readRig(armature, near, gltf.animations)));
    people.set(name, {
      rig: entry.rig,
      near: mergeBody(near, entry.order),
      far: mergeBody(find(`${name}_far`), entry.order),
    });
  }
  models = { people, board: find('Board'), boardWheel: find('BoardWheel') };
}

function meshesOf(node: THREE.Object3D): THREE.Mesh[] {
  const out: THREE.Mesh[] = [];
  node.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) out.push(o as THREE.Mesh);
  });
  return out;
}

function readRig(
  armature: THREE.Object3D,
  body: THREE.Object3D,
  animations: THREE.AnimationClip[]
): { rig: Rig; order: Map<string, number> } {
  const { skeleton } = meshesOf(body)[0] as THREE.SkinnedMesh;
  // Parents before children, so that one pass places the whole body
  const bones: THREE.Bone[] = [];
  armature.traverse((o) => {
    if ((o as THREE.Bone).isBone && skeleton.bones.includes(o as THREE.Bone)) bones.push(o as THREE.Bone);
  });
  const order = new Map(bones.map((b, i) => [b.name, i]));
  const n = bones.length;
  const offsets = new Float32Array(n * 3);
  const unbindTurns = new Float32Array(n * 4);
  const unbindShifts = new Float32Array(n * 3);
  const shift = new THREE.Vector3();
  const turn = new THREE.Quaternion();
  const size = new THREE.Vector3();
  bones.forEach((bone, i) => {
    bone.position.toArray(offsets, i * 3);
    skeleton.boneInverses[skeleton.bones.indexOf(bone)].decompose(shift, turn, size);
    turn.toArray(unbindTurns, i * 4);
    shift.toArray(unbindShifts, i * 3);
  });
  const named = (start: string): number => bones.findIndex((b) => b.name.startsWith(start));

  const clips = new Map<ClipName, Clip>();
  for (const name of CLIP_NAMES) {
    const source = animations.find((a) => a.name === name);
    if (!source) throw new Error(`people.glb has no "${name}" movement`);
    const frames = Math.max(2, Math.round(source.duration * CLIP_FPS) + 1);
    const turns = new Float32Array(frames * n * 4);
    const hips = new Float32Array(frames * 3);
    const read = (bone: THREE.Bone, what: string, out: Float32Array, step: number, at: number) => {
      const track = source.tracks.find((t) => t.name === `${bone.name}.${what}`);
      const value = what === 'quaternion' ? bone.quaternion.toArray() : bone.position.toArray();
      const curve = track && interpolant(track);
      for (let f = 0; f < frames; f++) {
        const v = curve ? curve.evaluate((f / (frames - 1)) * source.duration) : value;
        for (let k = 0; k < value.length; k++) out[f * step + at + k] = v[k];
      }
    };
    bones.forEach((bone, i) => read(bone, 'quaternion', turns, n * 4, i * 4));
    read(bones[0], 'position', hips, 3, 0);
    clips.set(name, {
      name,
      duration: source.duration,
      loop: !(ONE_SHOT as readonly string[]).includes(name),
      stride: (armature.userData[`stride_${name}`] as number | undefined) ?? 0,
      frames,
      turns,
      hips,
    });
  }
  return {
    order,
    rig: {
      // The loader numbers names that come up again in the second skeleton
      names: bones.map((b) => b.name.replace(/_\d+$/, '')),
      parents: bones.map((b) => bones.indexOf(b.parent as THREE.Bone)),
      offsets,
      unbindTurns,
      unbindShifts,
      head: named('head'),
      neck: named('neck'),
      clips,
    },
  };
}

function interpolant(track: THREE.KeyframeTrack): THREE.Interpolant {
  // createInterpolant is set per track by its interpolation mode; the typings leave it out
  return (track as unknown as { createInterpolant(): THREE.Interpolant }).createInterpolant();
}

/**
 * Joins the parts of a body. Vertex colours become baked shade × colour of the material, or only the
 * shade where the game chooses the colour; their fourth number says which one (TINTS, from 1).
 */
function mergeBody(node: THREE.Object3D, order: Map<string, number>): THREE.BufferGeometry {
  const parts = meshesOf(node).map((mesh) => {
    const { geometry, skeleton } = mesh as THREE.SkinnedMesh;
    const material = mesh.material as THREE.MeshStandardMaterial;
    const slot = (TINTS as readonly string[]).indexOf(material.name) + 1;
    const count = geometry.getAttribute('position').count;
    const joints = geometry.getAttribute('skinIndex');
    const bone = new Uint8Array(count * 4);
    for (let i = 0; i < count; i++) {
      for (let k = 0; k < 4; k++) {
        bone[i * 4 + k] = order.get(skeleton.bones[joints.getComponent(i, k)].name)!;
      }
    }
    const weights = geometry.getAttribute('skinWeight');
    const weight = new Uint8Array(count * 4);
    for (let i = 0; i < count; i++) {
      for (let k = 0; k < 4; k++) weight[i * 4 + k] = Math.round(weights.getComponent(i, k) * 255);
    }
    const out = plainPart(geometry, slot ? null : material.color, slot);
    out.setAttribute('bone', new THREE.BufferAttribute(bone, 4));
    out.setAttribute('boneWeight', new THREE.BufferAttribute(weight, 4, true));
    return out;
  });
  return mergeGeometries(parts);
}

/** Position, normal and colour (× a tint, with a fourth number) in plain arrays that can be merged. */
function plainPart(
  geometry: THREE.BufferGeometry,
  tint: THREE.Color | null,
  slot: number
): THREE.BufferGeometry {
  const count = geometry.getAttribute('position').count;
  const shade = geometry.getAttribute('color');
  const color = new Uint16Array(count * 4);
  const rgb = tint ? tint.toArray() : [1, 1, 1];
  for (let i = 0; i < count; i++) {
    for (let k = 0; k < 3; k++) {
      color[i * 4 + k] = Math.round(shade.getComponent(i, k) * rgb[k] * 65535);
    }
    color[i * 4 + 3] = Math.round((slot / TINTS.length) * 65535);
  }
  const out = new THREE.BufferGeometry();
  for (const name of ['position', 'normal']) {
    const from = geometry.getAttribute(name);
    const to = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) for (let k = 0; k < 3; k++) to[i * 3 + k] = from.getComponent(i, k);
    out.setAttribute(name, new THREE.BufferAttribute(to, 3));
  }
  out.setAttribute('color', new THREE.BufferAttribute(color, 4, true));
  out.setIndex(geometry.index ? Array.from(geometry.index.array) : [...Array(count).keys()]);
  return out;
}

export interface BoardModel {
  board: THREE.BufferGeometry;
  /** On the X axis, to be turned about it. */
  wheel: THREE.BufferGeometry;
  wheelRadius: number;
}

/** The onewheel with its fender and grip marks in a colour. Null until the models are loaded. */
export function buildBoard(accent: number): BoardModel | null {
  if (!models) return null;
  const color = new THREE.Color(accent);
  const merge = (node: THREE.Object3D) =>
    mergeGeometries(
      meshesOf(node).map((mesh) => {
        const material = mesh.material as THREE.MeshStandardMaterial;
        return plainPart(mesh.geometry, material.name === 'Accent' ? color : material.color, TINTS.length);
      })
    );
  return {
    board: merge(models.board),
    wheel: merge(models.boardWheel),
    wheelRadius: models.boardWheel.position.y,
  };
}
