import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { SUN_OFFSET } from '../src/core/config/graphics';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { CG } from '../src/physics/collisionGroups';
import { createMapById } from '../src/world/MapRegistry';
import type { HeightMap } from '../src/world/HeightMap';
import { BREAKABLE_CENTRE } from '../src/world/Props';
import type { FenceDef } from '../src/world/mapData';
import { buildStreets } from '../src/world/streets/buildStreets';
import { createAreaTest, withoutReplaced } from '../src/world/streets/replaced';
import type { StreetAssets } from '../src/world/streets/streetAssets';
import { PackedMesh, StreetMeshKind, StreetPack, readStreetPack } from '../src/world/streets/streetPack';
import { buildVectorRoads } from '../src/world/VectorRoads';

const { readFileSync } = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
const { gunzipSync } = await vi.importActual<{ gunzipSync(data: Uint8Array): Uint8Array }>('node:zlib');

const file = new Uint8Array(gunzipSync(readFileSync(new URL('../src/assets/mikolow/streets.pack', import.meta.url))));
const pack = readStreetPack(file.buffer);
const map = createMapById('mikolow');
const roads = map.graph.edges.map((edge) => ({ edge, a: map.graph.getNode(edge.from)!, b: map.graph.getNode(edge.to)! }));

type Line = [x0: number, z0: number, x1: number, z1: number];

function distanceToLine(x: number, z: number, [ax, az, bx, bz]: Line): number {
  const [dx, dz] = [bx - ax, bz - az];
  const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
  return Math.hypot(ax + dx * t - x, az + dz * t - z);
}

/** How far a place is from the middle of a road. A roundabout is a ring and not straight from node to node. */
function distanceToRoad(x: number, z: number, { edge, a, b }: (typeof roads)[number]): number {
  const ring = edge.roundaboutCenter;
  return ring ? Math.abs(Math.hypot(x - ring.x, z - ring.z) - ring.radius) : distanceToLine(x, z, [a.x, a.z, b.x, b.z]);
}

/** Points along a line, half a metre apart. */
function pointsAlong([x0, z0, x1, z1]: Line): Array<[number, number]> {
  const steps = Math.max(1, Math.ceil(Math.hypot(x1 - x0, z1 - z0) * 2));
  return Array.from({ length: steps + 1 }, (_, i) => [x0 + ((x1 - x0) * i) / steps, z0 + ((z1 - z0) * i) / steps]);
}

/** The walls and fences that stop cars. Those of the railway bridge hang above the road. */
const barriers = pack.solids.flatMap((solid): Line[] => {
  if ('line' in solid) return [solid.line];
  const { outline } = solid;
  if (solid.low > map.heightMap.sample(...outline[0]) + 3.5) return [];
  return outline.map(([x, z], i) => [x, z, ...outline[(i + 1) % outline.length]]);
});

describe('Modelled streets of Mikołów', () => {
  it('come out of the file whole, with a model for every tree, lamp and car', () => {
    for (const mesh of [...pack.meshes, ...[...pack.parts.values()].flat()]) {
      expect(mesh.indices % 3).toBe(0);
      expect(mesh.split % 3).toBe(0);
      expect(mesh.split).toBeLessThanOrEqual(mesh.indices);
      expect((mesh.index as Uint32Array).reduce((most, i) => Math.max(most, i), 0)).toBeLessThan(mesh.vertices);
    }
    expect(pack.copies.length).toBeGreaterThan(5000);
    expect([...new Set(pack.copies.map((copy) => copy.name))].filter((name) => !pack.parts.has(name))).toEqual([]);
    const missing = pack.copies.filter(({ x, y, z, yaw, scale, tall }) => ![x, y, z, yaw, scale, tall].every(Number.isFinite) || scale <= 0 || tall <= 0);
    expect(missing).toEqual([]);
  });

  it('put no wall or fence on a street, only parked cars with two wheels', () => {
    const onStreet = barriers.flatMap((line) =>
      roads.flatMap((road) => {
        const { edge, a, b } = road;
        const reach = edge.width / 2 - 0.3;
        if (Math.min(line[0], line[2]) > Math.max(a.x, b.x) + reach || Math.max(line[0], line[2]) < Math.min(a.x, b.x) - reach) return [];
        const hit = pointsAlong(line).find(([x, z]) => distanceToRoad(x, z, road) < reach);
        return hit ? [`${edge.name} at ${hit.map((v) => v.toFixed(1))}`] : [];
      })
    );
    expect(onStreet).toEqual([]);
  });

  it('let fences end at the walls of houses', () => {
    const houses = pack.solids.flatMap((solid) => {
      if ('line' in solid) return [];
      const { outline } = solid;
      const isInside = createAreaTest([outline]);
      const walls = outline.map(([x, z], i): Line => [x, z, ...outline[(i + 1) % outline.length]]);
      return [(x: number, z: number) => isInside(x, z) && walls.every((wall) => distanceToLine(x, z, wall) > 0.3)];
    });
    const indoors = pack.solids.flatMap((solid) => {
      if (!('line' in solid)) return [];
      const points = pointsAlong(solid.line);
      const isCut = houses.some((isInside) => points.filter((point) => isInside(...point)).length > 3);
      return isCut ? [`${solid.line}`] : [];
    });
    expect(indoors).toEqual([]);
  });

  it('put no tree, lamp or bin on a street', () => {
    const onStreet = pack.copies.flatMap(({ name, x, z }) =>
      roads.filter((road) => distanceToRoad(x, z, road) < road.edge.width / 2).map(({ edge }) => `${name} on ${edge.name} at ${x.toFixed(1)}, ${z.toFixed(1)}`)
    );
    expect(onStreet).toEqual([]);
  });

  it('leave room around waiting passengers, garages and ramps', () => {
    const near = (x: number, z: number, room: number) => barriers.filter((line) => distanceToLine(x, z, line) < room).map((line) => `${line.map((v) => v.toFixed(1))}`);
    expect(map.sidewalkSpots.flatMap((spot) => near(spot.x, spot.z, 0.35).map((line) => `${spot.x},${spot.z}: ${line}`))).toEqual([]);
    expect(map.garages.flatMap((garage) => near(garage.x, garage.z, 9))).toEqual([]);
    expect(map.ramps.flatMap((ramp) => near(ramp.x, ramp.z, ramp.length))).toEqual([]);
  });

  it('stand beside the landmarks that the game had before, not on them', () => {
    const parts = map.landmarks.flatMap((landmark) => (landmark.footprintParts ?? []).map((part) => ({ id: landmark.id, isInside: createAreaTest([part.polygon]) })));
    const inside = parts.flatMap(({ id, isInside }) => pack.copies.filter(({ x, z }) => isInside(x, z)).map(({ name }) => `${name} in ${id}`));
    expect(inside).toEqual([]);
    for (const solid of pack.solids) {
      if ('line' in solid) continue;
      const xs = solid.outline.map(([x]) => x);
      const zs = solid.outline.map(([, z]) => z);
      const isInHouse = createAreaTest([solid.outline]);
      let [all, taken] = [0, 0];
      for (let x = Math.min(...xs) + 0.5; x < Math.max(...xs); x++) {
        for (let z = Math.min(...zs) + 0.5; z < Math.max(...zs); z++) {
          if (!isInHouse(x, z)) continue;
          all++;
          if (parts.some(({ isInside }) => isInside(x, z))) taken++;
        }
      }
      expect(taken, `square metres of the house at ${solid.outline[0]}`).toBeLessThanOrEqual(all * 0.1);
    }
  });

  it('take the place of the generated houses and fences there, and of nothing else', () => {
    const isReplaced = createAreaTest(pack.replaced);
    const left = withoutReplaced(map, isReplaced);
    expect(left.customBuildings!.length).toBeLessThan(map.customBuildings!.length - 400);
    expect(left.customBuildings!.some((b) => isReplaced(b.x, b.z))).toBe(false);
    expect(map.garages.filter((g) => isReplaced(g.x, g.z))).toEqual([]);
  });
});

describe('The surroundings of the station', () => {
  it('carry the taxi along the railway embankment and over its viaduct, high above the road', async () => {
    await PhysicsWorld.initRapier();
    const physics = new PhysicsWorld();
    const texture = new THREE.DataArrayTexture(new Uint8Array(4), 1, 1, 1);
    buildStreets({ pack: { ...pack, meshes: [], copies: [], wires: [], solids: [] }, surfaces: texture, cutouts: texture }, map.heightMap, physics);
    const bridge = map.railwayBridges![0];
    const [ux, uz] = [Math.sin(bridge.yaw), Math.cos(bridge.yaw)];
    const heights = Array.from({ length: 41 }, (_, i) => {
      const [x, z] = [bridge.x + ux * (i - 20) * 2, bridge.z + uz * (i - 20) * 2];
      const from = map.heightMap.sample(bridge.x, bridge.z) + 30;
      physics.setStreamingFocus(() => ({ x, z }));
      physics.step(1 / 60);
      const hit = physics.castRay({ x, y: from, z }, { x: 0, y: -1, z: 0 }, 60, CG.STATIC_WORLD);
      return hit ? from - hit.toi : -Infinity;
    });
    const steps = heights.slice(1).map((y, i) => Math.abs(y - heights[i]));
    expect(Math.max(...steps)).toBeLessThan(0.4);
    expect(heights[20] - map.heightMap.sample(bridge.x, bridge.z)).toBeGreaterThan(bridge.clearance);
    physics.dispose();
  });

  it('bring their ground along, so that the game leaves out its own there', () => {
    const isRepaved = createAreaTest(pack.repaved);
    expect(isRepaved(map.spawn!.x, map.spawn!.z)).toBe(true);
    const own = buildVectorRoads(map, isRepaved);
    const whole = buildVectorRoads(map);
    const size = (group: THREE.Object3D) => {
      let triangles = 0;
      group.traverse((o) => { if (o instanceof THREE.Mesh) triangles += (o.geometry.index?.count ?? o.geometry.getAttribute('position').count) / 3; });
      return triangles;
    };
    expect(size(own)).toBeLessThan(size(whole));
    expect(pack.landmarks.every((id) => map.landmarks.some((landmark) => landmark.id === id))).toBe(true);
  });
});

describe('Fences at the edge of a modelled street', () => {
  const square: Array<[number, number]> = [[0, 0], [10, 0], [10, 10], [0, 10]];
  const isReplaced = createAreaTest([square]);
  const rest = (points: Array<[number, number]>) => withoutReplaced({ ...map, fences: [{ points } as FenceDef] }, isReplaced).fences!.map((f) => f.points);

  it('are cut where the street begins', () => {
    const [before, after] = rest([[-10, 5], [20, 5]]);
    expect(before[0]).toEqual([-10, 5]);
    expect(before.at(-1)![0]).toBeCloseTo(0, -0.5);
    expect(after[0][0]).toBeCloseTo(10, -0.5);
    expect(after.at(-1)).toEqual([20, 5]);
  });

  it('stay whole beside it and go inside it', () => {
    expect(rest([[-10, 12], [20, 12], [20, 30]])).toEqual([[[-10, 12], [20, 12], [20, 30]]]);
    expect(rest([[2, 5], [8, 5], [8, 8]])).toEqual([]);
  });
});

describe('Map squares of the modelled streets', () => {
  /** An upright square, 2 by 2 metres, of two triangles that face east (towards the sun) or west (away from it). */
  function panel(kind: StreetMeshKind, facing: 'east' | 'west', casting: boolean): PackedMesh & { at: [number, number, number] } {
    const index = facing === 'east' ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3];
    const column = (...values: number[]) => new Int16Array(values);
    const flat = (value: number) => new Int8Array(4).fill(value);
    const shade = () => new Uint8Array(4).fill(200);
    return {
      kind,
      at: [20, 0, 20],
      vertices: 4,
      indices: 6,
      split: casting ? 6 : 0,
      position: [column(0, 0, 0, 0), column(0, 200, 200, 0), column(0, 0, -200, -200)],
      normal: [flat(facing === 'east' ? 127 : -127), flat(0), flat(0)],
      uv: [column(0, 0, 0, 0), column(0, 0, 0, 0)],
      colour: [shade(), shade(), shade(), shade()],
      index: new Uint16Array(index),
    };
  }
  const tiles = { solid: 128, near: 128, mid: 128, far: 128, paint: 256, fence: 256, leaf: 64 };
  const small: StreetPack = {
    steps: 100,
    kitSteps: 100,
    tiles,
    names: ['car_test', 'loose_bin'],
    wires: [],
    solids: [],
    replaced: [],
    repaved: [],
    landmarks: [],
    banks: [],
    parts: new Map([
      ['car_test', [{ ...panel('paint', 'west', false), tinted: new Uint8Array(4) }]],
      ['loose_bin', [{ ...panel('solid', 'west', true), tinted: new Uint8Array([1, 1, 0, 0]) }]],
    ]),
    copies: [
      { name: 'car_test', x: 20, y: 2, z: 20, yaw: Math.PI / 2, scale: 1, tall: 1, tint: [255, 255, 255] },
      { name: 'loose_bin', x: 30, y: 3, z: 25, yaw: 1, scale: 1, tall: 1, tint: [255, 51, 0] },
    ],
    meshes: [
      panel('far', 'west', true),
      panel('solid', 'west', true),
      panel('near', 'west', false),
      panel('mid', 'west', false),
      panel('solid', 'east', true),
      panel('leaf', 'west', false),
    ],
  };
  const texture = new THREE.DataArrayTexture(new Uint8Array(4), 1, 1, 1);
  const physics = { createStaticBox: vi.fn(), createStaticTrimesh: vi.fn() } as unknown as PhysicsWorld;
  /** Ground that rises by 10 cm per metre to the east. */
  const slope = { sample: (x: number) => x * 0.1 } as unknown as HeightMap;
  const streets = buildStreets({ pack: small, surfaces: texture, cutouts: texture } as StreetAssets, slope, physics);
  const solid = streets.group.children.find((child) => child.name === 'street_solid') as THREE.Mesh;
  const leaf = streets.group.children.find((child) => child.name === 'street_leaf') as THREE.Mesh;

  /** The numbers of the panels that a stretch of the index draws, in the order in which they were packed. */
  function panels(): number[] {
    const { start, count } = solid.geometry.drawRange;
    const index = Array.from(solid.geometry.index!.array.slice(start, start + count));
    return [...new Set(index.map((i) => Math.floor(i / 4)))].sort();
  }
  const [FAR, WALL, NEAR, MID, SUNNY_WALL] = [0, 1, 2, 3, 4];

  it('show fine details close up and simple shapes far away', () => {
    const at = (distance: number) => {
      streets.updateVisibility(20, 20 + distance, 620);
      return solid.visible ? panels() : null;
    };
    expect(at(30)).toEqual([WALL, NEAR, MID, SUNNY_WALL]);
    expect(at(90)).toEqual([WALL, MID, SUNNY_WALL]);
    expect(at(300)).toEqual([FAR, WALL, SUNNY_WALL]);
    expect(at(700)).toBeNull();
  });

  it('leave out leaves far away', () => {
    streets.updateVisibility(20, 50, 620);
    expect(leaf.visible).toBe(true);
    streets.updateVisibility(20, 150, 620);
    expect(leaf.visible).toBe(false);
  });

  it('stand parked cars on all four wheels, also on a slope', () => {
    const car = streets.group.children.find((child) => child.name === 'street_paint') as THREE.Mesh;
    const position = car.geometry.getAttribute('position');
    const corners = Array.from({ length: 4 }, (_, i) => new THREE.Vector3().fromBufferAttribute(position, i).applyMatrix4(car.matrix));
    // Turned by a quarter, the panel runs from the middle of the car to 2 m west of it.
    const wheels = corners.filter(({ y }) => y < 2.5);
    expect(wheels.map(({ x }) => x).sort()).toEqual([18, 20]);
    for (const { x, y } of wheels) expect(y).toBeCloseTo(slope.sample(x, 20), 2);
  });

  it('leave out the bins that the taxi can knock over', () => {
    const { items } = streets.loose;
    expect(items.map(({ x, z, yaw }) => [x, z, yaw])).toEqual([[30, 25, 1]]);
    const { position, color } = items[0].geometry.attributes;
    // The game moves them by their middle, so they are centred on that.
    expect(Array.from({ length: 4 }, (_, i) => position.getY(i))).toEqual([0, 2, 2, 0].map((y) => expect.closeTo(y - BREAKABLE_CENTRE, 5)));
    const painted = Array.from({ length: 4 }, (_, i) => [color.array[i * 4], color.array[i * 4 + 1], color.array[i * 4 + 2]]);
    expect(painted).toEqual([[200, 40, 0], [200, 40, 0], [200, 200, 200], [200, 200, 200]]);
    expect(panels()).not.toContain(5);
  });

  it('give the shadow map only what throws shadows and faces away from the sun', () => {
    expect(SUN_OFFSET[0]).toBeGreaterThan(0);
    streets.updateVisibility(20, 50, 620);
    const shown = panels();
    solid.onBeforeShadow(null!, null!, null!, null!, null!, null!, null!);
    expect(panels()).toEqual([FAR, WALL]);
    solid.onAfterShadow(null!, null!, null!, null!, null!, null!, null!);
    expect(panels()).toEqual(shown);
  });
});
