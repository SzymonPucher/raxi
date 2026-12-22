import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { BALANCE } from '../src/core/config/balance';
import { Rng } from '../src/core/Rng';
import { Crowd } from '../src/people/Crowd';
import {
  CLIP_NAMES,
  ClipName,
  PERSON_MODEL_NAMES,
  PersonModelName,
  buildBoard,
  getPersonModel,
  registerPeopleModels,
} from '../src/people/PeopleModels';
import { RIDER_LOOKS } from '../src/people/cast';
import { OneWheelVariant, buildOneWheelRiderMesh } from '../src/traffic/OneWheelRider';
import { PedestriansManager } from '../src/traffic/Pedestrians';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { createMapDefinition } from '../src/world/mapData';

const ROW = 22 * 3 + 5;

/** Bounds of someone as the graphics card would pose them, `time` seconds into a movement. */
function posedBounds(name: PersonModelName, clip: ClipName, time: number): THREE.Box3 {
  const crowd = new Crowd();
  const person = crowd.add(name, clip)!;
  person.time = time;
  crowd.update(0, 0, 0);
  const data = (crowd as unknown as { data: Float32Array }).data;
  const { near } = getPersonModel(name)!;
  const { position, bone, boneWeight } = near.attributes;
  const box = new THREE.Box3();
  const at = new THREE.Vector3();
  const sum = new THREE.Vector3();
  for (let i = 0; i < position.count; i += 3) {
    at.fromBufferAttribute(position, i);
    sum.set(0, 0, 0);
    let total = 0;
    for (let k = 0; k < 4; k++) {
      const w = boneWeight.getComponent(i, k);
      if (!w) continue;
      const o = (person.row * ROW + bone.getComponent(i, k) * 3) * 4;
      const line = (r: number) =>
        data[o + r] * at.x + data[o + r + 1] * at.y + data[o + r + 2] * at.z + data[o + r + 3];
      sum.x += line(0) * w;
      sum.y += line(4) * w;
      sum.z += line(8) * w;
      total += w;
    }
    box.expandByPoint(sum.divideScalar(total));
  }
  crowd.dispose();
  return box;
}

describe('Blender people', () => {
  beforeAll(async () => {
    // Typed by hand because the project does not depend on @types/node.
    const fs = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
    const file = new URL('../src/assets/models/people.glb', import.meta.url);
    const buffer = new Uint8Array(fs.readFileSync(file)).buffer;
    registerPeopleModels(await new GLTFLoader().parseAsync(buffer, ''));
  });

  it('has a detailed and a simple model and every movement for everyone', () => {
    for (const name of PERSON_MODEL_NAMES) {
      const { near, far, rig } = getPersonModel(name)!;
      expect(near.index!.count / 3, name).toBeLessThan(8000);
      expect(far.index!.count, name).toBeLessThan(near.index!.count / 4);
      for (const clip of CLIP_NAMES) expect(rig.clips.has(clip), `${name} ${clip}`).toBe(true);
    }
  });

  it('stands and walks with the feet on the ground', () => {
    for (const name of PERSON_MODEL_NAMES) {
      const box = posedBounds(name, 'idle', 0);
      expect(Math.abs(box.min.y), name).toBeLessThan(0.04);
      expect(box.max.y, name).toBeGreaterThan(1.5);
      expect(box.max.y, name).toBeLessThan(2.2);
    }
    const { clips } = getPersonModel('manJacket')!.rig;
    for (const [clip, { duration, stride }] of clips) {
      if (!clip.startsWith('walk')) continue;
      expect(stride, clip).toBeGreaterThan(0.5);
      for (const t of [0, 0.3, 0.7]) {
        expect(Math.abs(posedBounds('manJacket', clip, t * duration).min.y), clip).toBeLessThan(0.06);
      }
    }
  });

  it('ends movements that do not repeat and goes over to others without a jump', () => {
    const crowd = new Crowd();
    const person = crowd.add('womanDress', 'walk')!;
    const data = (crowd as unknown as { data: Float32Array }).data;
    crowd.update(0.2, 0, 0);
    const before = data.slice();
    person.play('leap');
    crowd.update(0.001, 0, 0);
    const jump = Math.max(...data.slice(0, 22 * 12).map((v, i) => Math.abs(v - before[i])));
    expect(jump).toBeLessThan(0.02);
    expect(person.finished).toBe(false);
    crowd.update(5, 0, 0);
    expect(person.finished).toBe(true);
    crowd.dispose();
  });

  it('gives places in the crowd back', () => {
    const crowd = new Crowd();
    for (let i = 0; i < 500; i++) {
      const person = crowd.add('regular', 'hail');
      expect(person).not.toBeNull();
      crowd.remove(person);
    }
    crowd.dispose();
  });

  it('puts the onewheel riders on a board with a wheel', () => {
    for (const variant of Object.keys(RIDER_LOOKS) as OneWheelVariant[]) {
      const { boardTilt, wheel } = buildOneWheelRiderMesh(variant);
      expect(boardTilt.children.length, variant).toBe(2);
      expect(wheel.children.length, variant).toBe(1);
      const { board, wheelRadius } = buildBoard(RIDER_LOOKS[variant].accent)!;
      board.computeBoundingBox();
      const feet = posedBounds(variant, RIDER_LOOKS[variant].ride, 0).min.y;
      expect(feet, variant).toBeGreaterThan(wheelRadius - 0.06);
      expect(feet, variant).toBeLessThan(board.boundingBox!.max.y + 0.04);
    }
  });

  it('fills the street, and the riders ride and vanish again', () => {
    const peds = new PedestriansManager(createMapDefinition());
    const taxi = {
      currPosition: new THREE.Vector3(),
      forwardDir: new THREE.Vector3(0, 0, 1),
      speed: 0,
      isGhost: false,
    } as unknown as ArcadeVehicle;
    const rng = new Rng(7);
    for (let i = 0; i < 120; i++) peds.update(1 / 60, taxi, [], [], rng, i / 60, true);
    const people = (peds as unknown as { crowd: { people: Set<unknown> } }).crowd.people;
    expect(people.size).toBe(peds.getActivePedestrians().length);
    peds.update(BALANCE.oneWheelSpawnIntervalSec, taxi, [], [], rng, 400, true);
    expect(peds.getActiveOneWheelRiders()).toHaveLength(1);
    expect(people.size).toBe(peds.getActivePedestrians().length + 1);
    peds.reset();
    expect(people.size).toBe(0);
    peds.dispose();
  });
});
