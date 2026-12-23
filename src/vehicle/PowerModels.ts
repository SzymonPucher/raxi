import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import powersUrl from '../assets/models/powers.glb?url';

/**
 * Everything the powers bolt onto the taxi or put on the road, made in Blender
 * (blender/build_powers.py → src/assets/models/powers.glb).
 *
 * All models are vertex-coloured and share four materials, so whatever stands still on the taxi can
 * be merged into at most four meshes:
 * - Solid: painted surfaces with baked ambient occlusion
 * - Metal: chrome, gold and copper, lit by a painted reflection
 * - Glow:  lamps and neon, not affected by light
 * - Glass: see-through
 */
export type PowerMaterialName = 'Solid' | 'Metal' | 'Glow' | 'Glass';

export interface PowerPiece {
  name: string;
  /** Where the piece turns around, or where it stands on the taxi */
  pivot: THREE.Vector3;
  geometry: Map<PowerMaterialName, THREE.BufferGeometry>;
}

let pieces: Map<string, PowerPiece> | null = null;
let materials: Record<PowerMaterialName, THREE.Material> | null = null;

/** Must finish before the first world is built. */
export async function loadPowerModels(): Promise<void> {
  if (!pieces) registerPowerModels(await new GLTFLoader().loadAsync(powersUrl));
}

export function registerPowerModels(gltf: { scene: THREE.Group }): void {
  pieces = new Map();
  // The empties in between only spread the pieces out in the .blend
  for (const stand of gltf.scene.children) {
    for (const object of stand.children) {
      const geometry: PowerPiece['geometry'] = new Map();
      object.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        const material = (mesh.material as THREE.Material).name as PowerMaterialName;
        geometry.set(material, unpack(mesh.geometry, object.scale.x));
      });
      pieces.set(object.name, { name: object.name, pivot: object.position.clone(), geometry });
    }
  }
}

/** The file stores positions, normals and colours in 16 and 8 bits; merging and skinning want plain floats. */
function unpack(packed: THREE.BufferGeometry, scale: number): THREE.BufferGeometry {
  const geometry = new THREE.BufferGeometry();
  geometry.setIndex(packed.index);
  for (const name of ['position', 'normal', 'color']) {
    const source = packed.getAttribute(name);
    const unit = name === 'position' ? scale : 1;
    const values = new Float32Array(source.count * 3);
    for (let i = 0; i < source.count; i++) {
      values[i * 3] = source.getX(i) * unit;
      values[i * 3 + 1] = source.getY(i) * unit;
      values[i * 3 + 2] = source.getZ(i) * unit;
    }
    geometry.setAttribute(name, new THREE.BufferAttribute(values, 3));
  }
  return geometry;
}

/** Null while the models are not loaded (headless tests never load them). */
export function getPowerPiece(name: string): PowerPiece | null {
  return pieces?.get(name) ?? null;
}

export function powerPieceNames(): string[] {
  return pieces ? [...pieces.keys()] : [];
}

/**
 * The reflection chrome and gold show from every side: sky above a bright horizon, dark asphalt
 * below. Metal parts multiply it with their own colour, so one picture serves every metal.
 */
function createMetalReflection(): THREE.DataTexture {
  const size = 64;
  const data = new Uint8Array(size * size * 4);
  const sky = new THREE.Color(0xdff1ff);
  const zenith = new THREE.Color(0x8fb4d6);
  const horizon = new THREE.Color(0xffffff);
  const ground = new THREE.Color(0x3a3f45);
  const near = new THREE.Color(0x8a8f95);
  const color = new THREE.Color();
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const nx = (2 * (x + 0.5)) / size - 1;
      const ny = (2 * (y + 0.5)) / size - 1;
      const r = Math.min(1, Math.hypot(nx, ny));
      // Angle of the reflected ray above the horizon for a surface that leans this far
      const up = ny * Math.sqrt(1 - r * r * 0.75) * 1.6 + 0.12 * nx;
      if (up > 0.06) color.lerpColors(sky, zenith, Math.min(1, (up - 0.06) * 1.3));
      else if (up > -0.04) color.copy(horizon);
      else color.lerpColors(ground, near, Math.min(1, (-0.04 - up) * 0.9));
      const o = (y * size + x) * 4;
      data[o] = Math.round(color.r * 255);
      data[o + 1] = Math.round(color.g * 255);
      data[o + 2] = Math.round(color.b * 255);
      data[o + 3] = 255;
    }
  }
  const texture = new THREE.DataTexture(data, size, size);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

/** Shared by everything the powers draw. */
export function powerMaterials(): Record<PowerMaterialName, THREE.Material> {
  materials ??= {
    Solid: new THREE.MeshPhongMaterial({ vertexColors: true, specular: 0x3a3a3a, shininess: 45 }),
    Metal: new THREE.MeshMatcapMaterial({ vertexColors: true, matcap: createMetalReflection() }),
    Glow: new THREE.MeshBasicMaterial({ vertexColors: true }),
    Glass: new THREE.MeshPhongMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.38,
      specular: 0xffffff,
      shininess: 140,
      depthWrite: false,
    }),
  };
  return materials;
}

let worn: Record<PowerMaterialName, THREE.Material> | null = null;

/** The same four for the parts on the taxi, which are skinned. Sharing them with plain meshes would swap shaders in every frame. */
export function wornMaterials(): Record<PowerMaterialName, THREE.Material> {
  if (!worn) {
    const { Solid, Metal, Glow, Glass } = powerMaterials();
    worn = { Solid: Solid.clone(), Metal: Metal.clone(), Glow: Glow.clone(), Glass: Glass.clone() };
  }
  return worn;
}

/** One mesh per material. Empty while the models are not loaded. */
export function buildPowerModel(name: string, castShadow = true): THREE.Group {
  const group = new THREE.Group();
  const piece = getPowerPiece(name);
  if (!piece) return group;
  const shared = powerMaterials();
  for (const [material, geometry] of piece.geometry) {
    const mesh = new THREE.Mesh(geometry, shared[material]);
    mesh.castShadow = castShadow && (material === 'Solid' || material === 'Metal');
    group.add(mesh);
  }
  return group;
}

/** The solid and metal surfaces of a model as one geometry, for drawing many copies at once. */
export function mergedPowerGeometry(name: string): THREE.BufferGeometry | null {
  const piece = getPowerPiece(name);
  return piece ? mergeGeometries([...piece.geometry.values()]) : null;
}
