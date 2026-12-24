import * as THREE from 'three';
import { CG } from '../../physics/collisionGroups';
import { PhysicsWorld } from '../../physics/PhysicsWorld';
import { ROAD_SURFACE_LIFT, VehicleModelName, getVehicleModel } from '../../vehicle/VehicleModels';
import { buildGarages, updateGarageVisibility } from '../Garages';
import { CityBuildResult, buildRamps, createRoadWorks } from '../CityBuilder';
import { WorldArea } from '../HeightMap';
import { MapDefinition } from '../mapData';
import { PavedGround } from '../PavedGround';
import { BREAKABLE_CENTRE, OwnProps, PropsManager } from '../Props';
import { DistanceCulledObject, makeDistanceCulled, updateDistanceCulling } from '../StaticBatching';
import { createCityTextures } from '../textures/ProceduralTextures';
import { PartCopies, PartField, PartRule } from './PartField';
import { Sight } from './Sight';
import { TownHeightMap } from './TownHeightMap';
import { PartArrays, TownAssets } from './townAssets';
import { SKY_HAZE, TownMaterials, createTownMaterials } from './townMaterials';

/** Where the arrays inside placements.pack start and how long they are. */
export interface PlacementIndex {
  /** First copy and number of copies per part. */
  assets: Record<string, [first: number, count: number]>;
  sections: Record<'position' | 'box' | 'wire' | 'rotation' | 'scale' | 'tint', [offset: number, length: number]>;
}

export type ParkedCar = [x: number, y: number, z: number, yaw: number, model: string, colour: string];

/** The fixed scenery of a modelled town, next to the MapDefinition that the game rules use. */
export interface TownScenery {
  /** Names of the textures: filled surfaces first, then those with holes. */
  surfaces: readonly string[];
  firstCutout: number;
  placements: PlacementIndex;
  parked: ParkedCar[];
  /** Tiles of the coarse terrain grid (metres per tile) that need the full 4 m grid. */
  terrainTile: number;
  waterLevel: number;
  /** Trees and other parts: how far away they are drawn and whether they cast shadows. */
  rules: (part: string) => PartRule;
}

/** Loose parts that the taxi can knock over. They become physics bodies instead of scenery. */
const LOOSE_PART = 'bin_wheelie';
/** Invisible walls stop the taxi this far from the edge of the ground. */
const EDGE = 60;

export function buildTown(map: MapDefinition, scenery: TownScenery, assets: TownAssets, physics: PhysicsWorld): CityBuildResult {
  const heightMap = map.heightMap as TownHeightMap;
  const root = new THREE.Group();
  const textures = createCityTextures();
  const materials = createTownMaterials(assets, (surface) => scenery.surfaces.indexOf(surface), scenery.firstCutout);

  const sky = new THREE.Mesh(new THREE.IcosahedronGeometry(10, 2), materials.sky);
  sky.name = 'sky';
  sky.frustumCulled = false;
  sky.renderOrder = 2;
  root.add(sky);

  const culled = addFixedMeshes(root, assets, materials);
  const houses = culled.filter(({ object }) => object.name.startsWith('house'));
  const terrain = buildTownTerrain(heightMap, scenery, materials.terrain);
  terrain.group.add(buildCaps(heightMap, assets, materials.terrain));
  root.add(terrain.group);
  culled.push(...makeDistanceCulled(terrain.group.children));

  addGroundColliders(map, terrain.physics, assets, physics);
  const data = readPlacements(assets.placements, scenery.placements);
  addBoxColliders(data.boxes, physics);
  root.add(buildWires(data.wires));

  const field = new PartField(materials);
  for (const [name, [first, count]] of Object.entries(scenery.placements.assets)) {
    if (name !== LOOSE_PART) field.add(name, assets.kit, data.copies(first, count), scenery.rules(name));
  }
  addParkedCars(field, scenery.parked, assets, physics);
  root.add(field.group);
  const sight = new Sight();

  root.add(buildRamps(map.ramps, map, textures, physics));
  const garages = buildGarages(map.garages, map, physics);
  root.add(garages);

  const props = new PropsManager(map, physics, looseParts(assets, data, scenery, materials.solid));
  root.add(props.group);

  const { group: roadWorksBarricades, setRoadWorksVisible } = createRoadWorks(map, textures);
  root.add(roadWorksBarricades);

  const paved = pavedGround(map, scenery, assets, data);
  paved.addMarked(garages);

  return {
    root,
    chunks: [],
    props,
    textures,
    paved,
    roadWorksBarricades,
    fogColor: SKY_HAZE,
    // Pavements and pale walls brighten the shaded side of the houses.
    skyLight: { sky: 0xdfeffa, ground: 0x9c967f, strength: 1.0 },
    updateVisibility(x, z, drawDistance, shadowRange = 150, view) {
      updateDistanceCulling(culled, x, z, drawDistance);
      updateGarageVisibility(garages, x, z, drawDistance, shadowRange);
      props.updateVisibility(x, z, drawDistance);
      if (!view) return;
      const changed = sight.follow(view);
      field.update(sight, changed, drawDistance);
      if (changed) for (const { object, x, y, z, radius } of houses) object.castShadow = sight.castsIntoView(x, y, z, radius);
    },
    setRoadWorksVisible,
    dispose() {
      materials.dispose();
      for (const texture of [assets.surfaces, assets.cutouts, assets.signs, assets.ground, assets.sky]) texture.dispose();
    },
  };
}

function addFixedMeshes(root: THREE.Group, assets: TownAssets, materials: TownMaterials): DistanceCulledObject[] {
  const meshes: THREE.Mesh[] = [];
  for (const [name, source] of assets.town) {
    const material = name.startsWith('paint')
      ? materials.paint
      : name === 'water'
        ? materials.water
        : name === 'caps' || name === 'path'
          ? null
          : materials.solid;
    if (!material) continue;
    const mesh = new THREE.Mesh(source.geometry, material);
    mesh.name = name;
    mesh.applyMatrix4(source.matrixWorld);
    mesh.receiveShadow = true;
    // The map never moves, so its matrices need computing only once.
    mesh.matrixAutoUpdate = false;
    root.add(mesh);
    meshes.push(mesh);
  }
  return makeDistanceCulled(meshes);
}

/** Surfaces to drive or walk on. The rest is grass, soil and the track bed. */
const PAVINGS = new Set(['Asphalt', 'Pavers', 'Setts', 'Slabs', 'GridPavers', 'Concrete', 'Gravel']);

/** The streets, and whatever else is paved in the models: pavements, drives, yards. */
export function pavedGround(
  { graph, heightMap }: Pick<MapDefinition, 'graph' | 'heightMap'>,
  scenery: Pick<TownScenery, 'surfaces' | 'placements'>,
  assets: Pick<TownAssets, 'town' | 'kit'>,
  { copies }: Pick<Placements, 'copies'>
): PavedGround {
  const paved = new PavedGround(heightMap.area);
  paved.addStreets(graph);
  const layers = new Set([...PAVINGS].map((name) => scenery.surfaces.indexOf(name)));
  const add = (geometry: THREE.BufferGeometry, matrix: THREE.Matrix4) => {
    const surface = geometry.getAttribute('surface');
    paved.addGeometry(geometry, matrix, ([a, b, c], vertex) => {
      if (!layers.has(surface.getX(vertex))) return false;
      // Neither walls nor what stands higher than a kerb, such as steps and flat roofs
      const flat = Math.abs((b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x)) > 0.5 * _side.subVectors(b, a).cross(_other.subVectors(c, a)).length();
      return flat && [a, b, c].every(({ x, y, z }) => Math.abs(y - heightMap.sample(x, z)) < 0.3);
    });
  };
  for (const [name, mesh] of assets.town) {
    if (name.startsWith('cell')) add(mesh.geometry, mesh.matrixWorld);
  }
  // The yards of the places that are modelled whole
  const matrix = new THREE.Matrix4();
  for (const [name, [first, count]] of Object.entries(scenery.placements.assets)) {
    const geometry = name.startsWith('lm_') ? assets.kit.get(name)?.solid : undefined;
    if (!geometry) continue;
    const { matrices } = copies(first, count);
    for (let i = 0; i < count; i++) add(geometry, matrix.fromArray(matrices, i * 16));
  }
  return paved;
}

const _side = new THREE.Vector3();
const _other = new THREE.Vector3();

interface TerrainSurface {
  group: THREE.Group;
  physics: { vertices: Float32Array; indices: Uint32Array };
}

/**
 * Terrain on two grids. Most of the ground is flat within a large tile and needs two triangles
 * there; tiles with a river bank or the road cut keep the fine grid.
 */
export function terrainTriangles(heightMap: TownHeightMap, tile: number, bed: number): Array<{ positions: number[]; indices: number[] }> {
  const { area, cellSize: cell, gridWidth: grid, heights } = heightMap;
  const steps = Math.round(tile / cell);
  const block = 5;
  const blocks = new Map<string, { positions: number[]; indices: number[] }>();
  const at = (ix: number, iz: number) => heights[iz * grid + ix];

  for (let tz = 0; tz < heightMap.rows / steps; tz++) {
    for (let tx = 0; tx < heightMap.columns / steps; tx++) {
      const ix = tx * steps;
      const iz = tz * steps;
      let coarse = true;
      let drowned = true;
      for (let j = 0; j <= steps; j++) {
        for (let i = 0; i <= steps; i++) {
          const x = area.minX + (ix + i) * cell;
          const z = area.minZ + (iz + j) * cell;
          const y = at(ix + i, iz + j);
          if (Math.abs(y - heightMap.natural.sample(x, z)) > 0.02) coarse = false;
          if (y > bed) drowned = false;
        }
      }
      if (drowned) continue;
      const key = `${Math.floor(tx / block)}_${Math.floor(tz / block)}`;
      let out = blocks.get(key);
      if (!out) blocks.set(key, (out = { positions: [], indices: [] }));
      const stride = coarse ? steps : 1;
      const row = steps / stride + 1;
      const base = out.positions.length / 3;
      for (let j = 0; j <= steps; j += stride) {
        for (let i = 0; i <= steps; i += stride) {
          out.positions.push(area.minX + (ix + i) * cell, at(ix + i, iz + j), area.minZ + (iz + j) * cell);
        }
      }
      for (let j = 0; j < row - 1; j++) {
        for (let i = 0; i < row - 1; i++) {
          const a = base + j * row + i;
          out.indices.push(a, a + row, a + 1, a + row, a + row + 1, a + 1);
        }
      }
    }
  }
  return [...blocks.values()];
}

/** A piece of open ground; its texture coordinates spread the ground picture over the whole map. */
function groundMesh(positions: ArrayLike<number>, indices: number[], area: WorldArea, material: THREE.Material): THREE.Mesh {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  const uv: number[] = [];
  for (let i = 0; i < positions.length; i += 3) {
    uv.push((positions[i] - area.minX) / (area.maxX - area.minX), (positions[i + 2] - area.minZ) / (area.maxZ - area.minZ));
  }
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  const mesh = new THREE.Mesh(geometry, material);
  mesh.receiveShadow = true;
  // Last of the solid things, so that streets and houses in front save the work of shading it.
  mesh.renderOrder = 1;
  return mesh;
}

/** The ground right beside the walls of the road cut, where the terrain grid had to be lowered. */
function buildCaps(heightMap: TownHeightMap, assets: TownAssets, material: THREE.Material): THREE.Mesh {
  const { vertices, indices } = worldGeometry(assets, 'caps');
  return groundMesh(vertices, Array.from(indices), heightMap.area, material);
}

function worldGeometry(assets: TownAssets, name: string): { vertices: Float32Array; indices: Uint32Array } {
  const source = assets.town.get(name);
  if (!source) throw new Error(`The town has no "${name}" surface`);
  const position = source.geometry.getAttribute('position');
  const point = new THREE.Vector3();
  const vertices = new Float32Array(position.count * 3);
  for (let i = 0; i < position.count; i++) {
    point.fromBufferAttribute(position, i).applyMatrix4(source.matrixWorld).toArray(vertices, i * 3);
  }
  return { vertices, indices: new Uint32Array(source.geometry.index!.array) };
}

function buildTownTerrain(heightMap: TownHeightMap, scenery: TownScenery, material: THREE.Material): TerrainSurface {
  const group = new THREE.Group();
  group.name = 'terrain';
  const vertices: number[] = [];
  const indices: number[] = [];
  for (const block of terrainTriangles(heightMap, scenery.terrainTile, scenery.waterLevel - 0.5)) {
    group.add(groundMesh(block.positions, block.indices, heightMap.area, material));
    const base = vertices.length / 3;
    for (const v of block.positions) vertices.push(v);
    for (const i of block.indices) indices.push(base + i);
  }
  return { group, physics: { vertices: new Float32Array(vertices), indices: new Uint32Array(indices) } };
}

function addGroundColliders(map: MapDefinition, terrain: TerrainSurface['physics'], assets: TownAssets, physics: PhysicsWorld): void {
  physics.createStaticTrimesh(terrain.vertices, terrain.indices, { kind: 'ground' }, CG.GROUND);
  // The ground beside the road cut and the lowered footpath: the terrain grid is too low there.
  for (const name of ['caps', 'path']) {
    const { vertices, indices } = worldGeometry(assets, name);
    physics.createStaticTrimesh(vertices, indices, { kind: 'ground' }, CG.GROUND);
  }
  const { minX, maxX, minZ, maxZ } = map.heightMap.area;
  const [x, z] = [(minX + maxX) / 2, (minZ + maxZ) / 2];
  const [reachX, reachZ] = [(maxX - minX) / 2 - EDGE, (maxZ - minZ) / 2 - EDGE];
  const wall = { kind: 'building' } as const;
  for (const side of [-1, 1]) {
    physics.createStaticBox(x, 20, z + side * reachZ, reachX, 40, 10, wall, CG.STATIC_WORLD);
    physics.createStaticBox(x + side * reachX, 20, z, 10, 40, reachZ, wall, CG.STATIC_WORLD);
  }
}

interface Placements {
  copies(first: number, count: number): PartCopies;
  position(copy: number): { x: number; z: number; yaw: number };
  /** Red, green and blue, 0 to 255. */
  tint(copy: number): { r: number; g: number; b: number };
  boxes: Float32Array;
  wires: Float32Array;
}

const ANGLE_STEPS = 10000;
const SCALE_STEPS = 1000;

export function readPlacements(file: ArrayBuffer, { sections }: PlacementIndex): Placements {
  const position = new Float32Array(file, ...sections.position);
  const rotation = new Int16Array(file, ...sections.rotation);
  const scale = new Uint16Array(file, ...sections.scale);
  const tint = new Uint8Array(file, ...sections.tint);
  const matrix = new THREE.Matrix4();
  const at = new THREE.Vector3();
  const turn = new THREE.Quaternion();
  const angles = new THREE.Euler(0, 0, 0, 'YXZ');
  const size = new THREE.Vector3();
  return {
    copies(first, count) {
      const matrices = new Float32Array(count * 16);
      const tints = new Uint8Array(count * 3);
      for (let i = 0; i < count; i++) {
        const k = first + i;
        at.fromArray(position, k * 3);
        angles.set(rotation[k * 2 + 1] / ANGLE_STEPS, rotation[k * 2] / ANGLE_STEPS, 0);
        size.fromArray(scale, k * 3).divideScalar(SCALE_STEPS);
        matrix.compose(at, turn.setFromEuler(angles), size).toArray(matrices, i * 16);
        tints.set(tint.subarray(k * 4, k * 4 + 3), i * 3);
      }
      return { matrices, tints };
    },
    position: (k) => ({ x: position[k * 3], z: position[k * 3 + 2], yaw: rotation[k * 2] / ANGLE_STEPS }),
    tint: (k) => ({ r: tint[k * 4], g: tint[k * 4 + 1], b: tint[k * 4 + 2] }),
    boxes: new Float32Array(file, ...sections.box),
    wires: new Float32Array(file, ...sections.wire),
  };
}

function addBoxColliders(boxes: Float32Array, physics: PhysicsWorld): void {
  for (let i = 0; i < boxes.length; i += 7) {
    const [x, y, z, hx, hy, hz, yaw] = boxes.subarray(i, i + 7);
    physics.createStaticBox(x, y, z, hx, hy, hz, { kind: 'building' }, CG.STATIC_WORLD, yaw);
  }
}

/** Overhead lines, one pixel wide, fading out before they turn into a grey mesh over the town. */
export function buildWires(points: Float32Array): THREE.LineSegments {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(points.slice(), 3));
  const material = new THREE.LineBasicMaterial({ color: 0x23262a, transparent: true, depthWrite: false });
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vAway;')
      .replace('#include <project_vertex>', '#include <project_vertex>\n  vAway = - mvPosition.z;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vAway;')
      .replace('#include <color_fragment>', 'diffuseColor.a *= 0.85 * ( 1.0 - smoothstep( 25.0, 190.0, vAway ) );');
  };
  const wires = new THREE.LineSegments(geometry, material);
  wires.frustumCulled = false;
  return wires;
}

/** Tints are stored as square roots of the linear colour (see COLOUR_GAMMA). */
const tintByte = (srgb: number) => Math.round(255 * (srgb / 255) ** 1.1);

function addParkedCars(field: PartField, parked: ParkedCar[], assets: TownAssets, physics: PhysicsWorld): void {
  const byModel = new Map<string, ParkedCar[]>();
  for (const car of parked) byModel.set(car[4], [...(byModel.get(car[4]) ?? []), car]);
  const kit = new Map(assets.kit);
  for (const [name, cars] of byModel) {
    const model = getVehicleModel(name as VehicleModelName);
    if (!model) continue;
    const body = [...model.parts.entries()];
    const pieces = [...body.map(([, geometry]) => geometry), ...model.wheelCenters.map(() => model.wheelGeo)];
    const sum = (count: (g: THREE.BufferGeometry) => number) => pieces.reduce((n, g) => n + count(g), 0);
    const arrays = new PartArrays(sum((g) => g.getAttribute('position').count), sum((g) => (g.index ?? g.getAttribute('position')).count));
    for (const [slot, geometry] of body) arrays.add(geometry, 0, slot === 'Paint');
    for (const centre of model.wheelCenters) arrays.add(model.wheelGeo, 0, false, centre);
    const geometry = arrays.geometry();
    kit.set(name, { solid: geometry });

    geometry.computeBoundingBox();
    const box = geometry.boundingBox!;
    const half = box.getSize(new THREE.Vector3()).multiplyScalar(0.5);
    const matrices = new Float32Array(cars.length * 16);
    const tints = new Uint8Array(cars.length * 3);
    const matrix = new THREE.Matrix4();
    cars.forEach(([x, y, z, yaw, , colour], i) => {
      matrix.makeRotationY(yaw).setPosition(x, y + ROAD_SURFACE_LIFT, z).toArray(matrices, i * 16);
      tints.set([1, 3, 5].map((k) => tintByte(parseInt(`#${colour}`.slice(k, k + 2), 16))), i * 3);
      physics.createStaticBox(x, y + half.y, z, half.x, half.y, half.z, { kind: 'building' }, CG.STATIC_WORLD, yaw);
    });
    const far = `${name}_far`;
    field.add(name, kit, { matrices, tints }, { range: 42, simpler: [{ part: far, range: 300 }], shadow: { range: 120, part: far } });
  }
}

/** The bins, in one geometry per colour because single meshes have no colour of their own. */
function looseParts(assets: TownAssets, data: Placements, { placements }: TownScenery, material: THREE.Material): OwnProps {
  const [first, count] = placements.assets[LOOSE_PART] ?? [0, 0];
  const source = assets.kit.get(LOOSE_PART)?.solid;
  if (!source) throw new Error(`The town kit has no part "${LOOSE_PART}"`);
  const byColour = new Map<number, THREE.BufferGeometry>();
  const items: OwnProps['items'] = [];
  for (let copy = first; copy < first + count; copy++) {
    const tint = data.tint(copy);
    const key = tint.r * 65536 + tint.g * 256 + tint.b;
    let geometry = byColour.get(key);
    if (!geometry) {
      geometry = source.clone().translate(0, -BREAKABLE_CENTRE, 0);
      const colour = geometry.getAttribute('color');
      const surface = geometry.getAttribute('surface');
      for (let i = 0; i < colour.count; i++) {
        if (surface.getY(i) === 1) colour.setXYZ(i, tint.r / 255, tint.g / 255, tint.b / 255);
      }
      byColour.set(key, geometry);
    }
    items.push({ geometry, ...data.position(copy) });
  }
  return { material, items };
}
