import * as THREE from 'three';
import { GLTF, GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import vehiclesUrl from '../assets/models/vehicles.glb?url';

/**
 * Car models made in Blender (blender/build_vehicles.py → src/assets/models/vehicles.glb).
 *
 * Each model faces -Z with its origin on the road surface, and is split by material name.
 * Vertex colours hold baked ambient occlusion and, in the 'Details' part, the colours of every
 * trim, lamp and window, so a traffic car costs one draw call for paint and one for the rest.
 */
export type VehicleModelName = 'taxi' | 'sedan' | 'hatchback' | 'police' | 'van' | 'bus' | 'bus_czernica' | 'truck';

export const VEHICLE_MODEL_NAMES: readonly VehicleModelName[] = [
  'taxi',
  'sedan',
  'hatchback',
  'police',
  'van',
  'bus',
  'bus_czernica',
  'truck',
];

export interface VehicleModel {
  /** Body geometry by Blender material name. */
  parts: Map<string, THREE.BufferGeometry>;
  /** One vertex-coloured wheel on the X axis, outer face towards +X. */
  wheelGeo: THREE.BufferGeometry;
  wheelRadius: number;
  /** Wheel centres above the road surface. */
  wheelCenters: THREE.Vector3[];
}

/** Road meshes are drawn a few centimetres above the physics ground; cars are raised to match. */
export const ROAD_SURFACE_LIFT = 0.045;

let models: Map<VehicleModelName, VehicleModel> | null = null;

/** Downloads the models. Must finish before the first world is built. */
export async function loadVehicleModels(): Promise<void> {
  if (!models) registerVehicleModels(await new GLTFLoader().loadAsync(vehiclesUrl));
}

export function registerVehicleModels(gltf: Pick<GLTF, 'scene'>): void {
  const parsed = new Map<VehicleModelName, VehicleModel>();
  for (const name of VEHICLE_MODEL_NAMES) {
    const root = gltf.scene.getObjectByName(name);
    if (!root) throw new Error(`vehicles.glb has no "${name}" model`);

    const parts = new Map<string, THREE.BufferGeometry>();
    const wheelCenters: THREE.Vector3[] = [];
    let wheelGeo: THREE.BufferGeometry | null = null;
    const addPart = (mesh: THREE.Mesh) => parts.set((mesh.material as THREE.Material).name, mesh.geometry);
    if ((root as THREE.Mesh).isMesh) addPart(root as THREE.Mesh);
    for (const child of root.children) {
      const mesh = child as THREE.Mesh;
      if (!mesh.isMesh) continue;
      if (mesh.name.startsWith(`${name}_wheel_`)) {
        wheelGeo = mesh.geometry;
        wheelCenters.push(mesh.position.clone());
      } else {
        addPart(mesh);
      }
    }
    if (!wheelGeo) throw new Error(`"${name}" in vehicles.glb has no wheels`);
    wheelGeo.computeBoundingBox();
    const { max } = wheelGeo.boundingBox!;
    parsed.set(name, { parts, wheelGeo, wheelRadius: Math.max(max.y, max.z), wheelCenters });
  }
  models = parsed;
}

/** Null until the models are loaded (headless tests never load them). */
export function getVehicleModel(name: VehicleModelName): VehicleModel | null {
  return models?.get(name) ?? null;
}
