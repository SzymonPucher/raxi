import * as THREE from 'three';
import { CG } from '../../physics/collisionGroups';
import type { PhysicsWorld } from '../../physics/PhysicsWorld';
import type { HeightMap } from '../HeightMap';
import { buildWires } from '../town/buildTown';
import type { StreetAssets } from './streetAssets';
import { StreetMaterials, createStreetMaterials } from './streetMaterials';
import type { Copy, PackedMesh, StreetMeshKind, StreetPack, StreetSolid } from './streetPack';

export interface Streets {
  group: THREE.Group;
  updateVisibility(x: number, z: number, drawDistance: number, shadowRange: number): void;
  dispose(): void;
}

/** How far from the camera things are drawn, at the draw distance of the medium preset. */
const RANGE = { near: 75, leaf: 70, mid: 140, fence: 150, paint: 200 };
const MEDIUM_DRAW_DISTANCE = 620;

/** A stretch of the index: where it starts and how many indices it has. */
type Stretch = [start: number, count: number];

interface Tile {
  mesh: THREE.Mesh;
  kind: StreetMeshKind;
  x: number;
  z: number;
  radius: number;
  /** What a solid square shows close up, further on and far away. */
  shown: { near: Stretch; mid: Stretch; far: Stretch };
}

/** The modelled streets of Mikołów: one mesh per map square for what is always drawn, smaller squares for the details. */
export function buildStreets(assets: StreetAssets, heightMap: HeightMap, physics: PhysicsWorld): Streets {
  const materials = createStreetMaterials(assets);
  const group = new THREE.Group();
  group.name = 'streets';
  const tiles = mergeTiles(assets.pack).map((source) => createTile(source, assets.pack, materials));
  for (const { mesh } of tiles) group.add(mesh);
  const points = assets.pack.wires.flatMap((wire) => wire.slice(1).flatMap((end, i) => [...wire[i], ...end]));
  if (points.length > 0) group.add(buildWires(new Float32Array(points)));
  addColliders(assets.pack.solids, heightMap, physics);

  return {
    group,
    updateVisibility(x, z, drawDistance, shadowRange) {
      const reach = drawDistance / MEDIUM_DRAW_DISTANCE;
      for (const { mesh, kind, x: tileX, z: tileZ, radius, shown } of tiles) {
        const away = Math.hypot(tileX - x, tileZ - z) - radius;
        if (kind === 'fence' || kind === 'leaf' || kind === 'paint') {
          mesh.visible = away < RANGE[kind] * reach;
          continue;
        }
        mesh.visible = away < drawDistance;
        mesh.castShadow = shadowRange > 0 && away < shadowRange;
        mesh.geometry.setDrawRange(...shown[away < RANGE.near * reach ? 'near' : away < RANGE.mid * reach ? 'mid' : 'far']);
      }
    },
    dispose() {
      for (const material of Object.values(materials) as THREE.Material[]) material.dispose();
    },
  };
}

interface Piece {
  mesh: PackedMesh;
  /** Where a fixed mesh has its zero point. */
  at?: [number, number, number];
  copy?: Copy;
}

interface TileSource {
  kind: StreetMeshKind;
  origin: [number, number, number];
  pieces: Piece[];
}

/** What shares a mesh with the things that are always drawn. */
const WITH_SOLID: StreetMeshKind[] = ['near', 'mid', 'far'];

/** Sorts the fixed meshes and the copies of trees, lamps and cars into map squares. */
export function mergeTiles({ meshes, parts, copies, tiles: sizes }: StreetPack): TileSource[] {
  const tiles = new Map<string, TileSource>();
  const add = (kind: StreetMeshKind, x: number, y: number, z: number, piece: Piece) => {
    const drawnAs = WITH_SOLID.includes(kind) ? 'solid' : kind;
    const [column, row] = [Math.floor(x / sizes[kind]), Math.floor(z / sizes[kind])];
    const key = `${drawnAs}_${column}_${row}`;
    let tile = tiles.get(key);
    if (!tile) {
      tile = { kind: drawnAs, origin: [(column + 0.5) * sizes[kind], Math.round(y), (row + 0.5) * sizes[kind]], pieces: [] };
      tiles.set(key, tile);
    }
    tile.pieces.push(piece);
  };
  for (const mesh of meshes) add(mesh.kind, ...mesh.at, { mesh, at: mesh.at });
  for (const copy of copies) {
    for (const mesh of parts.get(copy.name) ?? []) add(mesh.kind, copy.x, copy.y, copy.z, { mesh, copy });
  }
  return [...tiles.values()];
}

function createTile({ kind, origin, pieces }: TileSource, { steps, kitSteps }: StreetPack, materials: StreetMaterials): Tile {
  const total = (count: (mesh: PackedMesh) => number) => pieces.reduce((n, { mesh }) => n + count(mesh), 0);
  const vertices = total((mesh) => mesh.vertices);
  const full = total((mesh) => mesh.indices);
  // The index begins with the details for close up, followed by what is left out far away, by what is always drawn (first what
  // throws shadows, then the paving) and by the shapes for far away. So whatever is wanted lies in one stretch.
  const near = total((mesh) => (mesh.kind === 'near' ? mesh.indices : 0));
  const always = near + total((mesh) => (mesh.kind === 'mid' ? mesh.indices : 0));
  const flat = always + total((mesh) => (WITH_SOLID.includes(mesh.kind) ? 0 : mesh.split));
  const far = full - total((mesh) => (mesh.kind === 'far' ? mesh.indices : 0));
  const position = new Int16Array(vertices * 4);
  const normal = new Int8Array(vertices * 4);
  const uv = new Int16Array(vertices * 2);
  const colour = new Uint8Array(vertices * 4);
  const index = vertices < 65536 ? new Uint16Array(full) : new Uint32Array(full);
  const next = { near: 0, mid: near, upright: always, flat, far };
  let v = 0;
  let reach = 0;
  for (const { mesh, at, copy } of pieces) {
    const [x, y, z] = mesh.position;
    const [nx, ny, nz] = mesh.normal;
    const cos = copy ? Math.cos(copy.yaw) : 1;
    const sin = copy ? Math.sin(copy.yaw) : 0;
    const wide = copy ? (copy.scale * steps) / kitSteps : 1;
    const high = copy ? wide * copy.tall : 1;
    const foot = copy ? [copy.x, copy.y, copy.z] : at!;
    const [dx, dy, dz] = foot.map((d, i) => (d - origin[i]) * steps);
    for (let i = 0; i < mesh.vertices; i++) {
      const p = v + i;
      position[p * 4] = Math.round((x[i] * cos + z[i] * sin) * wide + dx);
      position[p * 4 + 1] = Math.round(y[i] * high + dy);
      position[p * 4 + 2] = Math.round((z[i] * cos - x[i] * sin) * wide + dz);
      reach = Math.max(reach, Math.hypot(position[p * 4], position[p * 4 + 2]));
      normal[p * 4] = nx[i] * cos + nz[i] * sin;
      normal[p * 4 + 1] = ny[i];
      normal[p * 4 + 2] = nz[i] * cos - nx[i] * sin;
      uv[p * 2] = mesh.uv[0][i];
      uv[p * 2 + 1] = mesh.uv[1][i];
      const tint = copy && mesh.tinted?.[i] ? copy.tint : null;
      for (let c = 0; c < 3; c++) colour[p * 4 + c] = tint ? (mesh.colour[c][i] * tint[c]) / 255 : mesh.colour[c][i];
      colour[p * 4 + 3] = mesh.colour[3][i];
    }
    const part = mesh.kind === 'near' || mesh.kind === 'mid' || mesh.kind === 'far' ? mesh.kind : undefined;
    for (let i = 0; i < mesh.indices; i++) index[next[part ?? (i < mesh.split ? 'upright' : 'flat')]++] = mesh.index[i] + v;
    v += mesh.vertices;
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 4));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 4, true));
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geometry.setAttribute('color', new THREE.BufferAttribute(colour, 4, true));
  geometry.setIndex(new THREE.BufferAttribute(index, 1));
  geometry.computeBoundingSphere();
  const mesh = new THREE.Mesh(geometry, kind === 'fence' || kind === 'leaf' ? materials.cutout : materials[kind === 'paint' ? 'paint' : 'solid']);
  mesh.name = `street_${kind}`;
  mesh.position.set(...origin);
  mesh.scale.setScalar(1 / steps);
  mesh.updateMatrix();
  mesh.matrixAutoUpdate = false;
  mesh.receiveShadow = true;
  if (kind === 'solid') {
    let start = 0;
    let count = full;
    mesh.onBeforeShadow = () => {
      ({ start, count } = geometry.drawRange);
      geometry.setDrawRange(near, flat - near);
    };
    mesh.onAfterShadow = () => geometry.setDrawRange(start, count);
  }
  const shown: Tile['shown'] = { near: [0, far], mid: [near, far - near], far: [always, full - always] };
  return { mesh, kind, x: origin[0], z: origin[2], radius: reach / steps, shown };
}

function addColliders(solids: StreetSolid[], heightMap: HeightMap, physics: PhysicsWorld): void {
  const wall = { kind: 'building' } as const;
  for (const solid of solids) {
    if ('line' in solid) {
      const [x0, z0, x1, z1] = solid.line;
      const y0 = heightMap.sample(x0, z0);
      const y1 = heightMap.sample(x1, z1);
      const low = Math.min(y0, y1) - 0.5;
      const half = (Math.max(y0, y1) + solid.high - low) / 2;
      physics.createStaticBox((x0 + x1) / 2, low + half, (z0 + z1) / 2, Math.hypot(x1 - x0, z1 - z0) / 2, half, 0.12, wall, CG.STATIC_WORLD, -Math.atan2(z1 - z0, x1 - x0));
      continue;
    }
    const { outline, low, high } = solid;
    const n = outline.length;
    const vertices = new Float32Array(outline.flatMap(([x, z]) => [x, low, z, x, high, z]));
    const indices = new Uint32Array(outline.flatMap((_, i) => {
      const [a, b] = [i * 2, ((i + 1) % n) * 2];
      return [a, a + 1, b + 1, a, b + 1, b];
    }));
    physics.createStaticTrimesh(vertices, indices, wall, CG.STATIC_WORLD);
  }
}
