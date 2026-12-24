import RAPIER from '@dimforge/rapier3d-compat';
import * as THREE from 'three';
import { SUN_OFFSET } from '../../core/config/graphics';
import { CG } from '../../physics/collisionGroups';
import type { PhysicsWorld } from '../../physics/PhysicsWorld';
import type { WorldView } from '../CityBuilder';
import layers from '../../assets/mikolow/streetLayers.json';
import type { HeightMap } from '../HeightMap';
import type { PavedGround } from '../PavedGround';
import { BREAKABLE_CENTRE, OwnProps } from '../Props';
import { Sight } from '../town/Sight';
import { buildWires } from '../town/buildTown';
import type { StreetAssets } from './streetAssets';
import { StreetMaterials, createStreetMaterials } from './streetMaterials';
import type { Copy, PackedMesh, StreetMeshKind, StreetPack, StreetSolid } from './streetPack';

export interface Streets {
  group: THREE.Group;
  /** The wheeled bins, which the taxi can knock over. */
  loose: OwnProps;
  updateVisibility(x: number, z: number, drawDistance: number, view?: WorldView): void;
  dispose(): void;
}

/** How far from the camera things are drawn, at the draw distance of the medium preset. */
const RANGE = { near: 60, leaf: 70, mid: 115, fence: 150, paint: 200 };
const MEDIUM_DRAW_DISTANCE = 620;

/** The kit part that does not become one with the street around it. */
const LOOSE_PART = 'loose_bin';

/** A stretch of the index: where it starts and how many indices it has. */
type Stretch = [start: number, count: number];

interface Tile {
  mesh: THREE.Mesh;
  kind: StreetMeshKind;
  /** The ball that everything in it fits into, and how tall the tile is. */
  x: number;
  y: number;
  z: number;
  radius: number;
  height: number;
  /** What a solid square shows close up, further on and far away. */
  shown: { near: Stretch; mid: Stretch; far: Stretch };
}

/** The modelled streets of Mikołów: one mesh per map square for what is always drawn, smaller squares for the details. */
export function buildStreets(assets: StreetAssets, heightMap: HeightMap, physics: PhysicsWorld): Streets {
  const materials = createStreetMaterials(assets);
  const group = new THREE.Group();
  group.name = 'streets';
  const tiles = mergeTiles(assets.pack).map((source) => createTile(source, assets.pack, materials, heightMap));
  for (const { mesh } of tiles) group.add(mesh);
  const points = assets.pack.wires.flatMap((wire) => wire.slice(1).flatMap((end, i) => [...wire[i], ...end]));
  if (points.length > 0) group.add(buildWires(new Float32Array(points)));
  addColliders(assets.pack.solids, heightMap, physics);
  for (const { points, faces } of assets.pack.banks) {
    const bank = physics.createStaticTrimesh(new Float32Array(points.flat()), new Uint32Array(faces.flat()), { kind: 'ground' }, CG.STATIC_WORLD);
    // The wheels have their own grip. A taxi whose floor touches the edge of a platform would come to a halt otherwise.
    bank.setFriction(0);
    bank.setFrictionCombineRule(RAPIER.CoefficientCombineRule.Min);
  }

  const sight = new Sight();
  return {
    group,
    loose: looseThings(assets.pack, materials.solid),
    updateVisibility(x, z, drawDistance, view) {
      const reach = drawDistance / MEDIUM_DRAW_DISTANCE;
      if (view) sight.follow(view);
      for (const { mesh, kind, x: tileX, y: tileY, z: tileZ, radius, height, shown } of tiles) {
        const away = Math.hypot(tileX - x, tileZ - z) - radius;
        if (kind === 'fence' || kind === 'leaf' || kind === 'paint') {
          mesh.visible = away < RANGE[kind] * reach;
          continue;
        }
        mesh.visible = away < drawDistance;
        mesh.castShadow = sight.castsIntoView(tileX, tileY, tileZ, radius, height);
        mesh.geometry.setDrawRange(...shown[away < RANGE.near * reach ? 'near' : away < RANGE.mid * reach ? 'mid' : 'far']);
      }
    },
    dispose() {
      for (const material of Object.values(materials) as THREE.Material[]) material.dispose();
    },
  };
}

/** Lays the verges, lawns, drives and yards of the modelled streets over the paving that is already there. */
export function addStreetGround({ meshes, steps, banks }: Pick<StreetPack, 'meshes' | 'steps' | 'banks'>, paved: PavedGround): void {
  const pavings = new Set(layers.pavings);
  // Lawns first, because drives and paths lie on them
  for (const wanted of [false, true]) {
    for (const { kind, at, split, indices, index, position, colour } of meshes) {
      if (kind !== 'solid') continue;
      const x = (i: number) => position[0][index[i]] / steps + at[0];
      const z = (i: number) => position[2][index[i]] / steps + at[2];
      for (let i = split; i < indices; i += 3) {
        if (pavings.has(colour[3][index[i]]) !== wanted) continue;
        paved.addTriangle(x(i), z(i), x(i + 1), z(i + 1), x(i + 2), z(i + 2), wanted);
      }
    }
    for (const { points, faces, paved: last } of banks) {
      for (const [a, b, c] of wanted ? faces.slice(faces.length - last) : faces.slice(0, faces.length - last)) {
        paved.addTriangle(points[a][0], points[a][2], points[b][0], points[b][2], points[c][0], points[c][2], wanted);
      }
    }
  }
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
    if (copy.name === LOOSE_PART) continue;
    for (const mesh of parts.get(copy.name) ?? []) add(mesh.kind, copy.x, copy.y, copy.z, { mesh, copy });
  }
  return [...tiles.values()];
}

/** How much the ground rises per metre to the east and to the south, over the length of a car. */
function slopeAt(heightMap: HeightMap, x: number, z: number): [number, number] {
  const rise = (dx: number, dz: number) => (heightMap.sample(x + dx, z + dz) - heightMap.sample(x - dx, z - dz)) / 3;
  return [rise(1.5, 0), rise(0, 1.5)];
}

function createTile({ kind, origin, pieces }: TileSource, { steps, kitSteps }: StreetPack, materials: StreetMaterials, heightMap: HeightMap): Tile {
  const total = (count: (mesh: PackedMesh) => number) => pieces.reduce((n, { mesh }) => n + count(mesh), 0);
  const indicesOf = (wanted: StreetMeshKind) => total((mesh) => (mesh.kind === wanted ? mesh.indices : 0));
  const vertices = total((mesh) => mesh.vertices);
  // The index begins with the details for close up, followed by what is left out far away, by what is always drawn and by the
  // shapes for far away. So whatever is wanted lies in one stretch. At the end is a list of its own for the shadow map.
  const near = indicesOf('near');
  const always = near + indicesOf('mid');
  const full = total((mesh) => mesh.indices);
  const far = full - indicesOf('far');
  const position = new Int16Array(vertices * 4);
  const normal = new Int8Array(vertices * 4);
  const uv = new Int16Array(vertices * 2);
  const colour = new Uint8Array(vertices * 4);
  const index = new (vertices < 65536 ? Uint16Array : Uint32Array)(full + total((mesh) => mesh.split));
  const next = { near: 0, mid: near, always, far };
  let shadows = full;
  let v = 0;
  for (const { mesh, at, copy } of pieces) {
    const [x, y, z] = mesh.position;
    const [nx, ny, nz] = mesh.normal;
    const cos = copy ? Math.cos(copy.yaw) : 1;
    const sin = copy ? Math.sin(copy.yaw) : 0;
    const wide = copy ? (copy.scale * steps) / kitSteps : 1;
    const high = copy ? wide * copy.tall : 1;
    const foot = copy ? [copy.x, copy.y, copy.z] : at!;
    // Parked cars stand on all four wheels, everything else stands upright.
    const [east, south] = copy?.name.startsWith('car_') ? slopeAt(heightMap, copy.x, copy.z) : [0, 0];
    const [dx, dy, dz] = foot.map((d, i) => (d - origin[i]) * steps);
    for (let i = 0; i < mesh.vertices; i++) {
      const p = v + i;
      const px = (x[i] * cos + z[i] * sin) * wide;
      const pz = (z[i] * cos - x[i] * sin) * wide;
      position[p * 4] = Math.round(px + dx);
      position[p * 4 + 1] = Math.round(y[i] * high + px * east + pz * south + dy);
      position[p * 4 + 2] = Math.round(pz + dz);
      normal[p * 4] = nx[i] * cos + nz[i] * sin;
      normal[p * 4 + 1] = ny[i];
      normal[p * 4 + 2] = nz[i] * cos - nx[i] * sin;
      uv[p * 2] = mesh.uv[0][i];
      uv[p * 2 + 1] = mesh.uv[1][i];
      const tint = copy && mesh.tinted?.[i] ? copy.tint : null;
      for (let c = 0; c < 3; c++) colour[p * 4 + c] = tint ? (mesh.colour[c][i] * tint[c]) / 255 : mesh.colour[c][i];
      colour[p * 4 + 3] = mesh.colour[3][i];
    }
    const part = mesh.kind === 'near' || mesh.kind === 'mid' || mesh.kind === 'far' ? mesh.kind : 'always';
    for (let i = 0; i < mesh.indices; i++) index[next[part]++] = mesh.index[i] + v;
    for (let i = 0; i < mesh.split; i += 3) {
      const a = mesh.index[i] + v;
      const b = mesh.index[i + 1] + v;
      const c = mesh.index[i + 2] + v;
      if (facesSun(position, a * 4, b * 4, c * 4)) continue;
      index[shadows++] = a;
      index[shadows++] = b;
      index[shadows++] = c;
    }
    v += mesh.vertices;
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 4));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 4, true));
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geometry.setAttribute('color', new THREE.BufferAttribute(colour, 4, true));
  geometry.setIndex(new THREE.BufferAttribute(index.slice(0, shadows), 1));
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  const mesh = new THREE.Mesh(geometry, kind === 'fence' || kind === 'leaf' ? materials.cutout : materials[kind === 'paint' ? 'paint' : 'solid']);
  mesh.name = `street_${kind}`;
  mesh.position.set(...origin);
  mesh.scale.setScalar(1 / steps);
  mesh.updateMatrix();
  mesh.matrixAutoUpdate = false;
  mesh.receiveShadow = true;
  if (kind === 'solid') {
    // Drawn before everything else, houses and hedges save the work for what they hide.
    mesh.renderOrder = -1;
    let start = 0;
    let count = full;
    mesh.onBeforeShadow = () => {
      ({ start, count } = geometry.drawRange);
      geometry.setDrawRange(full, shadows - full);
    };
    mesh.onAfterShadow = () => geometry.setDrawRange(start, count);
  }
  const { center, radius } = geometry.boundingSphere!.clone().applyMatrix4(mesh.matrix);
  const height = (geometry.boundingBox!.max.y - geometry.boundingBox!.min.y) / steps;
  const shown: Tile['shown'] = { near: [0, far], mid: [near, far - near], far: [always, full - always] };
  return { mesh, kind, x: center.x, y: center.y, z: center.z, radius, height, shown };
}

/** Things that move are single meshes, each with a geometry in the colour of its copy. */
function looseThings({ parts, copies, kitSteps }: StreetPack, material: THREE.Material): OwnProps {
  const inTurns = (columns: ArrayLike<number>[]) => Array.from(columns[0], (_, i) => columns.map((column) => column[i])).flat();
  const items = copies.flatMap(({ name, x, z, yaw, tint }) =>
    (name === LOOSE_PART ? parts.get(name)! : []).map((mesh) => {
      const [red, green, blue, picture] = mesh.colour;
      const colour = [red, green, blue].map((column, c) => column.map((v, i) => (mesh.tinted?.[i] ? (v * tint[c]) / 255 : v)));
      const [px, py, pz] = mesh.position.map((column) => Array.from(column, (v) => v / kitSteps));
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.Float32BufferAttribute(inTurns([px, py.map((y) => y - BREAKABLE_CENTRE), pz]), 3));
      geometry.setAttribute('normal', new THREE.Int8BufferAttribute(inTurns(mesh.normal), 3, true));
      geometry.setAttribute('uv', new THREE.Int16BufferAttribute(inTurns(mesh.uv), 2));
      geometry.setAttribute('color', new THREE.Uint8BufferAttribute(inTurns([...colour, picture]), 4, true));
      geometry.setIndex(new THREE.BufferAttribute(mesh.index, 1));
      return { geometry, x, z, yaw };
    })
  );
  return { material, items };
}

const [SUN_X, SUN_Y, SUN_Z] = SUN_OFFSET;

/** The shadow map takes only what faces away from the sun, which always stands in the same place. */
function facesSun(p: Int16Array, a: number, b: number, c: number): boolean {
  const ux = p[b] - p[a];
  const uy = p[b + 1] - p[a + 1];
  const uz = p[b + 2] - p[a + 2];
  const wx = p[c] - p[a];
  const wy = p[c + 1] - p[a + 1];
  const wz = p[c + 2] - p[a + 2];
  return (uy * wz - uz * wy) * SUN_X + (uz * wx - ux * wz) * SUN_Y + (ux * wy - uy * wx) * SUN_Z > 0;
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
