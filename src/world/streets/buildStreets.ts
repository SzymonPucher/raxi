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

/** How far from the camera the parts of a tile are drawn, at the draw distance of the medium preset. */
const NEAR_RANGE = 75;
const LEAF_RANGE = 85;
const FENCE_RANGE = 170;
const MEDIUM_DRAW_DISTANCE = 620;

interface Tile {
  mesh: THREE.Mesh;
  kind: StreetMeshKind;
  x: number;
  z: number;
  radius: number;
  split: number;
  count: number;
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
      for (const tile of tiles) {
        const away = Math.hypot(tile.x - x, tile.z - z) - tile.radius;
        if (tile.kind === 'solid') {
          tile.mesh.visible = away < drawDistance;
          tile.mesh.castShadow = shadowRange > 0 && away < shadowRange;
        } else if (tile.kind === 'cut') {
          tile.mesh.visible = away < FENCE_RANGE * reach;
          // The fences come first in the mesh, so from further away only those are drawn.
          tile.mesh.geometry.setDrawRange(0, away < LEAF_RANGE * reach ? tile.count : tile.split);
          if (away >= LEAF_RANGE * reach && tile.split === 0) tile.mesh.visible = false;
        } else {
          tile.mesh.visible = away < (tile.kind === 'near' ? NEAR_RANGE : FENCE_RANGE) * reach;
        }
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

/** Sorts the copies of trees, lamps and cars into the squares of the fixed meshes. */
export function mergeTiles({ meshes, parts, copies, tile, nearTile }: StreetPack): TileSource[] {
  const tiles = new Map<string, TileSource>();
  const sizeOf = (kind: StreetMeshKind) => (kind === 'solid' || kind === 'paint' ? tile : nearTile);
  const keyOf = (kind: StreetMeshKind, x: number, z: number) => `${kind}_${Math.floor(x / sizeOf(kind))}_${Math.floor(z / sizeOf(kind))}`;
  for (const mesh of meshes) {
    tiles.set(keyOf(mesh.kind, mesh.at[0], mesh.at[2]), { kind: mesh.kind, origin: mesh.at, pieces: [{ mesh, at: mesh.at }] });
  }
  for (const copy of copies) {
    for (const mesh of parts.get(copy.name) ?? []) {
      const key = keyOf(mesh.kind, copy.x, copy.z);
      let target = tiles.get(key);
      if (!target) {
        const size = sizeOf(mesh.kind);
        const origin = [(Math.floor(copy.x / size) + 0.5) * size, Math.round(copy.y), (Math.floor(copy.z / size) + 0.5) * size];
        tiles.set(key, (target = { kind: mesh.kind, origin: origin as [number, number, number], pieces: [] }));
      }
      target.pieces.push({ mesh, copy });
    }
  }
  return [...tiles.values()];
}

function createTile({ kind, origin, pieces }: TileSource, { steps, kitSteps }: StreetPack, materials: StreetMaterials): Tile {
  const vertices = pieces.reduce((n, p) => n + p.mesh.vertices, 0);
  const count = pieces.reduce((n, p) => n + p.mesh.indices, 0);
  const split = pieces.reduce((n, p) => n + p.mesh.split, 0);
  const position = new Int16Array(vertices * 4);
  const normal = new Int8Array(vertices * 4);
  const uv = new Int16Array(vertices * 2);
  const colour = new Uint8Array(vertices * 4);
  const index = vertices < 65536 ? new Uint16Array(count) : new Uint32Array(count);
  let v = 0;
  let front = 0;
  let back = split;
  let reach = 0;
  for (const { mesh, copy } of pieces) {
    const [x, y, z] = mesh.position;
    const [nx, ny, nz] = mesh.normal;
    const cos = copy ? Math.cos(copy.yaw) : 1;
    const sin = copy ? Math.sin(copy.yaw) : 0;
    const wide = copy ? (copy.scale * steps) / kitSteps : 1;
    const high = copy ? wide * copy.tall : 1;
    const [dx, dy, dz] = copy ? [copy.x - origin[0], copy.y - origin[1], copy.z - origin[2]].map((d) => d * steps) : [0, 0, 0];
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
    for (let i = 0; i < mesh.indices; i++) {
      if (i < mesh.split) index[front++] = mesh.index[i] + v;
      else index[back++] = mesh.index[i] + v;
    }
    v += mesh.vertices;
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 4));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 4, true));
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geometry.setAttribute('color', new THREE.BufferAttribute(colour, 4, true));
  geometry.setIndex(new THREE.BufferAttribute(index, 1));
  geometry.computeBoundingSphere();
  const mesh = new THREE.Mesh(geometry, kind === 'cut' ? materials.cutout : kind === 'paint' ? materials.paint : materials.solid);
  mesh.name = `street_${kind}`;
  mesh.position.set(...origin);
  mesh.scale.setScalar(1 / steps);
  mesh.updateMatrix();
  mesh.matrixAutoUpdate = false;
  mesh.receiveShadow = true;
  if (kind === 'solid') {
    // Only what stands on the ground throws a shadow; the paving behind it in the mesh does not.
    mesh.onBeforeShadow = () => geometry.setDrawRange(0, split);
    mesh.onAfterShadow = () => geometry.setDrawRange(0, count);
  }
  return { mesh, kind, x: origin[0], z: origin[2], radius: reach / steps, split, count };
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
