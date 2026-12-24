import * as THREE from 'three';
import { createCurtainMaterial } from '../powers/world/RouteTreats';
import { Cape } from '../vehicle/parts/Cape';
import { powerMaterials, wornMaterials } from '../vehicle/PowerModels';
import { createGhostMaterial } from './ghostMaterial';
import { Dome, GroundWave, Portal, SoundWave } from './waves';

let understudies: THREE.Group | null = null;

/**
 * One of everything powers show only now and then. They are kept for good: as soon as nobody uses a
 * shader any more, three.js throws it away and has to build it again for the next blast.
 */
function gatherUnderstudies(): THREE.Group {
  const group = new THREE.Group();
  const here = new THREE.Vector3();
  const ahead = new THREE.Vector3(0, 0, -1);
  const brief = { seconds: 1, color: 0xffffff };
  const wave = { ...brief, from: 1, to: 2, trail: 0xffffff, depth: 1, wall: 1 };
  const flat = () => 0;
  for (const effect of [
    new GroundWave(0, 0, flat, wave),
    new GroundWave(0, 0, flat, { ...wave, dust: 1 }),
    new Dome(here, { ...brief, radius: 1 }),
    new SoundWave(here, ahead, 1, { ...brief, size: 1, delay: 0 }),
    new Portal(here, ahead, { ...brief, radius: 1, rim: 0xffffff }),
  ]) {
    group.add(effect.object);
  }

  const triangle = new THREE.BufferGeometry();
  for (const [name, size] of [['position', 3], ['normal', 3], ['color', 3], ['skinIndex', 4], ['skinWeight', 4]] as const) {
    triangle.setAttribute(name, new THREE.BufferAttribute(new Float32Array(3 * size), size));
  }
  for (const material of [...Object.values(powerMaterials()), createCurtainMaterial()]) {
    group.add(new THREE.Mesh(triangle, material));
  }
  for (const material of [...Object.values(wornMaterials()), createGhostMaterial()]) {
    group.add(new THREE.SkinnedMesh(triangle, material));
  }
  group.add(new Cape().mesh);
  return group;
}

/** Builds the shaders of the whole town and of every power now, so that the picture does not freeze at their first use. */
export function warmUp(renderer: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.Camera): void {
  understudies ??= gatherUnderstudies();
  renderer.compile(scene, camera);
  renderer.compile(understudies, camera, scene);
}
