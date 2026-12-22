import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import landmarksUrl from '../assets/models/landmarks.glb?url';

/**
 * Mikołów landmark buildings made in Blender (blender/build_landmarks.py → src/assets/models/landmarks.glb).
 *
 * Each landmark is one vertex-coloured mesh named after its id, with its origin at the landmark
 * centre on the ground. Its foundations and steps already follow the terrain around it. buildCity
 * places a copy on the map and keeps the physics colliders from the map data. If the file fails to
 * load, the procedural landmarks are used instead.
 */
let models: Map<string, THREE.Mesh> | undefined;

export async function loadLandmarkModels(): Promise<void> {
  if (models) return;
  try {
    const gltf = await new GLTFLoader().loadAsync(landmarksUrl);
    // The file carries no normals: the walls are all flat, so the shader works them out
    const material = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true });
    const found = new Map<string, THREE.Mesh>();
    gltf.scene.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.material = material;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      found.set(mesh.name, mesh);
    });
    models = found;
  } catch (err) {
    console.warn('landmarks.glb failed to load; using procedural landmarks', err);
    models = new Map();
  }
}

/** Landmark models by id, or undefined while they are still loading. */
export function getLandmarkModels(): Map<string, THREE.Mesh> | undefined {
  return models;
}
