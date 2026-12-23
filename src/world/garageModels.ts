import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import garageUrl from '../assets/models/garage.glb?url';

/**
 * The Raxi garage and the signs that float over garages, passengers and destinations, made in
 * Blender (blender/build_garage.py → src/assets/models/garage.glb).
 */
export type GaragePart =
  | 'Garage'
  | 'GarageInside'
  | 'GarageGlow'
  | 'NameGarage'
  | 'NameTaniArmani'
  | 'GarageFloor'
  | 'GarageLines';
export type SignName = 'Pickup1' | 'Pickup2' | 'Pickup3' | 'Dropoff' | 'Repair';

interface Piece {
  material: string;
  geometry: THREE.BufferGeometry;
}

let pieces: Map<string, Piece[]> | undefined;
const painted = new Map<string, THREE.BufferGeometry>();

/** Must finish before a map is built. */
export async function loadGarageModels(): Promise<void> {
  if (!pieces) registerGarageModels(await new GLTFLoader().loadAsync(garageUrl));
}

export function registerGarageModels(gltf: { scene: THREE.Group }): void {
  pieces = new Map();
  for (const object of gltf.scene.children) {
    const list: Piece[] = [];
    object.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      list.push({ material: (mesh.material as THREE.Material).name, geometry: mesh.geometry });
    });
    pieces.set(object.name, list);
  }
}

/**
 * A model as one vertex-coloured geometry, with the parts made of the material Paint or Tint in the
 * given colour. Null while the models are not loaded (headless tests never load them).
 */
export function paintedModel(
  name: GaragePart | SignName,
  colorHex = 0xffffff
): THREE.BufferGeometry | null {
  const parts = pieces?.get(name);
  if (!parts) return null;
  const key = `${name}_${colorHex}`;
  const known = painted.get(key);
  if (known) return known;

  const color = new THREE.Color(colorHex);
  const merged = mergeGeometries(
    parts.map(({ material, geometry }) => {
      const own = material === 'Paint' || material === 'Tint';
      const out = new THREE.BufferGeometry();
      out.setIndex(geometry.index);
      out.setAttribute('position', geometry.getAttribute('position'));
      out.setAttribute('normal', geometry.getAttribute('normal'));
      const source = geometry.getAttribute('color');
      const colors = new Float32Array(source.count * 3);
      for (let i = 0; i < source.count; i++) {
        colors[i * 3] = source.getX(i) * (own ? color.r : 1);
        colors[i * 3 + 1] = source.getY(i) * (own ? color.g : 1);
        colors[i * 3 + 2] = source.getZ(i) * (own ? color.b : 1);
      }
      out.setAttribute('color', new THREE.BufferAttribute(colors, 3));
      return out;
    })
  );
  painted.set(key, merged);
  return merged;
}
