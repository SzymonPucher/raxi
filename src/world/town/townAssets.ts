import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

/**
 * Loading of a town that was modelled in Blender.
 *
 * A town is two sets of models. `kit` holds the repeatable parts (windows, doors, fences, trees,
 * lamps, signs) and the landmarks, each stored once. `town` holds what exists only once: walls,
 * roofs, streets and rails, already cut into map squares. `placements` says where every part goes.
 */
export interface TownUrls {
  town: string;
  kit: string;
  placements: string;
  surfaces: string;
  cutouts: string;
  signs: string;
  ground: string;
  sky: string;
}

/** How a part is drawn: textured faces, leaves and wire mesh with holes, or lettering. */
export type PartKind = 'solid' | 'cutout' | 'sign';
export type KitPart = Partial<Record<PartKind, THREE.BufferGeometry>>;

export interface TownAssets {
  /** Fixed geometry by name: cell_*, house_*, paint_*, caps, path, water. */
  town: Map<string, THREE.Mesh>;
  kit: Map<string, KitPart>;
  placements: ArrayBuffer;
  surfaces: THREE.DataArrayTexture;
  cutouts: THREE.DataArrayTexture;
  signs: THREE.Texture;
  ground: THREE.Texture;
  sky: THREE.Texture;
}

/** Texture coordinates are stored as shorts, this many steps to one repeat. */
export const UV_STEPS = 256;
/** Vertex colours are stored as square roots, so that a byte is fine enough in the dark tones. */
export const COLOUR_GAMMA = 2;

export async function loadTownAssets(urls: TownUrls, surfaceNames: readonly string[], cutoutStart: number): Promise<TownAssets> {
  const loader = new GLTFLoader();
  const [town, kit, placements, surfaces, cutouts, signs, ground, sky] = await Promise.all([
    fetchUnpacked(urls.town).then((file) => loader.parseAsync(file, '')),
    fetchUnpacked(urls.kit).then((file) => loader.parseAsync(file, '')),
    fetchUnpacked(urls.placements),
    loadPixels(urls.surfaces),
    loadPixels(urls.cutouts),
    new THREE.TextureLoader().loadAsync(urls.signs),
    new THREE.TextureLoader().loadAsync(urls.ground),
    new THREE.TextureLoader().loadAsync(urls.sky),
  ]);

  const meshes = new Map<string, THREE.Mesh>();
  town.scene.updateMatrixWorld(true);
  town.scene.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.geometry.setAttribute('surface', mesh.geometry.getAttribute('_layer'));
    mesh.geometry.deleteAttribute('_layer');
    meshes.set(mesh.name, mesh);
  });

  for (const texture of [signs, ground, sky]) {
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.flipY = false;
    texture.anisotropy = 4;
  }
  sky.wrapS = THREE.RepeatWrapping;
  // Always seen larger than drawn. Smaller copies would only show as a line where the ends of the picture meet.
  sky.generateMipmaps = false;
  sky.minFilter = THREE.LinearFilter;
  sky.anisotropy = 1;
  return {
    town: meshes,
    kit: readKit(kit.scene, surfaceNames, cutoutStart),
    placements,
    surfaces: surfaceArray(surfaces),
    cutouts: cutoutArray(cutouts),
    signs,
    ground,
    sky,
  };
}

async function fetchBuffer(url: string): Promise<ArrayBuffer> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.arrayBuffer();
}

/** Fetches a gzipped file. Some servers unpack such files on their own, so look before unpacking. */
export async function fetchUnpacked(url: string): Promise<ArrayBuffer> {
  const packed = await fetchBuffer(url);
  const [a, b] = new Uint8Array(packed, 0, 2);
  if (a !== 0x1f || b !== 0x8b) return packed;
  const unpack = new DecompressionStream('gzip') as ReadableWritablePair<Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>>;
  const stream = new Blob([packed]).stream().pipeThrough(unpack);
  return new Response(stream).arrayBuffer();
}

export async function loadPixels(url: string): Promise<ImageData> {
  const image = await new THREE.ImageLoader().loadAsync(url);
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (!context) throw new Error('2D canvas is not available');
  context.drawImage(image, 0, 0);
  return context.getImageData(0, 0, image.width, image.height);
}

export function arrayTexture(data: Uint8Array<ArrayBuffer>, size: number, layers: number, anisotropy: number): THREE.DataArrayTexture {
  const texture = new THREE.DataArrayTexture(data, size, size, layers);
  texture.format = THREE.RGBAFormat;
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = anisotropy;
  texture.needsUpdate = true;
  return texture;
}

/** A strip of square pictures, one below the other. */
function surfaceArray({ data, width, height }: ImageData): THREE.DataArrayTexture {
  return arrayTexture(new Uint8Array(data.buffer as ArrayBuffer), width, height / width, 4);
}

/** The same, with the colours on the left and the opacity on the right. */
function cutoutArray({ data, width, height }: ImageData): THREE.DataArrayTexture {
  const size = width / 2;
  const out = new Uint8Array(size * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < size; x++) {
      const from = (y * width + x) * 4;
      const to = (y * size + x) * 4;
      out[to] = data[from];
      out[to + 1] = data[from + 1];
      out[to + 2] = data[from + 2];
      out[to + 3] = data[from + size * 4];
    }
  }
  return arrayTexture(out, size, height / size, 2);
}

/** Merges the material slots of every kit object into at most one geometry per kind of drawing. */
function readKit(scene: THREE.Group, surfaceNames: readonly string[], cutoutStart: number): Map<string, KitPart> {
  const kit = new Map<string, KitPart>();
  for (const root of scene.children) {
    const slots: Record<PartKind, THREE.Mesh[]> = { solid: [], cutout: [], sign: [] };
    root.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (!mesh.isMesh) return;
      const surface = (mesh.material as THREE.Material).name.replace('.tint', '');
      const kind = surface === 'Signs' ? 'sign' : surfaceNames.indexOf(surface) >= cutoutStart ? 'cutout' : 'solid';
      slots[kind].push(mesh);
    });
    const part: KitPart = {};
    for (const kind of Object.keys(slots) as PartKind[]) {
      if (slots[kind].length > 0) part[kind] = mergeSlots(slots[kind], surfaceNames, kind === 'cutout' ? cutoutStart : 0);
    }
    kit.set(root.name, part);
  }
  return kit;
}

function mergeSlots(meshes: THREE.Mesh[], surfaceNames: readonly string[], firstLayer: number): THREE.BufferGeometry {
  const total = meshes.reduce((n, m) => n + m.geometry.getAttribute('position').count, 0);
  const indexTotal = meshes.reduce((n, m) => n + m.geometry.index!.count, 0);
  const out = new PartArrays(total, indexTotal);
  for (const mesh of meshes) {
    const material = (mesh.material as THREE.Material).name;
    const layer = surfaceNames.indexOf(material.replace('.tint', ''));
    if (layer < 0) throw new Error(`Unknown surface "${material}" in the town kit`);
    out.add(mesh.geometry, layer - firstLayer, material.endsWith('.tint'));
  }
  return out.geometry();
}

/** Collects geometry in the vertex layout that the town materials read. */
export class PartArrays {
  private readonly position: Float32Array;
  private readonly normal: Int8Array;
  private readonly uv: Int16Array;
  private readonly color: Uint8Array;
  private readonly surface: Uint8Array;
  private readonly index: Uint16Array;
  private vertices = 0;
  private indices = 0;

  constructor(vertexCount: number, indexCount: number) {
    this.position = new Float32Array(vertexCount * 3);
    this.normal = new Int8Array(vertexCount * 4);
    this.uv = new Int16Array(vertexCount * 2);
    this.color = new Uint8Array(vertexCount * 4);
    this.surface = new Uint8Array(vertexCount * 4);
    this.index = new Uint16Array(indexCount);
  }

  add(source: THREE.BufferGeometry, layer: number, tinted: boolean, shift?: THREE.Vector3): void {
    const position = source.getAttribute('position');
    const normal = source.getAttribute('normal');
    const uv = source.getAttribute('uv');
    const color = source.getAttribute('color');
    const index = source.index;
    for (let i = 0; i < position.count; i++) {
      const v = this.vertices + i;
      this.position[v * 3] = position.getX(i) + (shift?.x ?? 0);
      this.position[v * 3 + 1] = position.getY(i) + (shift?.y ?? 0);
      this.position[v * 3 + 2] = position.getZ(i) + (shift?.z ?? 0);
      this.normal[v * 4] = Math.round(normal.getX(i) * 127);
      this.normal[v * 4 + 1] = Math.round(normal.getY(i) * 127);
      this.normal[v * 4 + 2] = Math.round(normal.getZ(i) * 127);
      if (uv) {
        this.uv[v * 2] = Math.round(uv.getX(i) * UV_STEPS);
        this.uv[v * 2 + 1] = Math.round(uv.getY(i) * UV_STEPS);
      }
      this.color[v * 4] = 255 * Math.min(1, color.getX(i)) ** (1 / COLOUR_GAMMA);
      this.color[v * 4 + 1] = 255 * Math.min(1, color.getY(i)) ** (1 / COLOUR_GAMMA);
      this.color[v * 4 + 2] = 255 * Math.min(1, color.getZ(i)) ** (1 / COLOUR_GAMMA);
      this.color[v * 4 + 3] = 255;
      this.surface[v * 4] = layer;
      this.surface[v * 4 + 1] = tinted ? 1 : 0;
    }
    const count = index ? index.count : position.count;
    for (let i = 0; i < count; i++) this.index[this.indices + i] = this.vertices + (index ? index.getX(i) : i);
    this.vertices += position.count;
    this.indices += count;
  }

  geometry(): THREE.BufferGeometry {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(this.position, 3));
    geometry.setAttribute('normal', new THREE.BufferAttribute(this.normal, 4, true));
    geometry.setAttribute('uv', new THREE.BufferAttribute(this.uv, 2));
    geometry.setAttribute('color', new THREE.BufferAttribute(this.color, 4, true));
    geometry.setAttribute('surface', new THREE.BufferAttribute(this.surface, 4));
    geometry.setIndex(new THREE.BufferAttribute(this.index, 1));
    geometry.computeBoundingSphere();
    return geometry;
  }
}
