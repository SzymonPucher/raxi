import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import landmarksUrl from '../assets/models/landmarks.glb?url';

/**
 * Mikołów landmark buildings made in Blender (blender/build_landmarks.py → src/assets/models/landmarks.glb).
 *
 * Each landmark is a group named after its id, with its origin at the landmark centre on the ground.
 * buildCity places a clone on the terrain and keeps the physics colliders from the map data. If the
 * file fails to load, the procedural landmarks are used instead.
 */
let models: Map<string, THREE.Object3D> | undefined;

export async function loadLandmarkModels(): Promise<void> {
  if (models) return;
  try {
    const gltf = await new GLTFLoader().loadAsync(landmarksUrl);
    const found = new Map<string, THREE.Object3D>();
    gltf.scene.traverse((obj) => {
      if (obj.name && obj.children.length > 0 && !found.has(obj.name)) found.set(obj.name, obj);
    });
    models = found;
  } catch (err) {
    console.warn('landmarks.glb failed to load; using procedural landmarks', err);
    models = new Map();
  }
}

/** Landmark models by id, or undefined while they are still loading. */
export function getLandmarkModels(): Map<string, THREE.Object3D> | undefined {
  return models;
}
