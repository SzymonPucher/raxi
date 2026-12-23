import { describe, expect, it, vi } from 'vitest';
import { AVAILABLE_MAPS, createMapById } from '../src/world/MapRegistry';
import { CZERNICA_SCENERY } from '../src/world/maps/czernicaData';
import { TownHeightMap } from '../src/world/town/TownHeightMap';
import { readPlacements } from '../src/world/town/buildTown';

const { readFileSync } = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
const { gunzipSync } = await vi.importActual<{ gunzipSync(data: Uint8Array): Uint8Array }>('node:zlib');

/** A file of the map, copied so that it starts at the beginning of its buffer. */
const asset = (name: string) => new Uint8Array(readFileSync(new URL(`../src/assets/czernica/${name}`, import.meta.url)));
const gunzip = (name: string) => new Uint8Array(gunzipSync(asset(name))).buffer;

/** Names of the objects in a binary glTF file. */
function objectNames(name: string): Set<string> {
  const file = asset(name);
  const length = new DataView(file.buffer).getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(file.subarray(20, 20 + length))) as { nodes: Array<{ name: string }> };
  return new Set(json.nodes.map((node) => node.name));
}

const map = createMapById('czernica');
const graph = map.graph;
const spawn = map.spawn!;
const heightMap = map.heightMap as TownHeightMap;
const { boxes } = readPlacements(gunzip('placements.pack'), CZERNICA_SCENERY.placements);

/** Boxes by the 20 m squares they reach into. */
const CELL = 20;
const nearby = new Map<string, number[]>();
for (let i = 0; i < boxes.length; i += 7) {
  const reach = Math.hypot(boxes[i + 3], boxes[i + 5]) + 2;
  for (let cx = Math.floor((boxes[i] - reach) / CELL); cx <= Math.floor((boxes[i] + reach) / CELL); cx++) {
    for (let cz = Math.floor((boxes[i + 2] - reach) / CELL); cz <= Math.floor((boxes[i + 2] + reach) / CELL); cz++) {
      const key = `${cx}_${cz}`;
      nearby.set(key, [...(nearby.get(key) ?? []), i]);
    }
  }
}

/** The collision box, if any, that a car would touch with its middle at this point. */
function blockedBy(x: number, z: number, margin = 0.3): number[] | undefined {
  const floor = heightMap.sample(x, z);
  for (const i of nearby.get(`${Math.floor(x / CELL)}_${Math.floor(z / CELL)}`) ?? []) {
    const [bx, by, bz, hx, hy, hz, yaw] = boxes.subarray(i, i + 7);
    const dx = x - bx;
    const dz = z - bz;
    const across = dx * Math.cos(yaw) - dz * Math.sin(yaw);
    const along = dx * Math.sin(yaw) + dz * Math.cos(yaw);
    if (Math.abs(across) > hx + margin || Math.abs(along) > hz + margin) continue;
    if (by - hy < floor + 1.4 && by + hy > floor + 0.25) return [bx, by, bz, hx, hy, hz, yaw];
  }
  return undefined;
}

describe('Czernica map', () => {
  it('can be chosen next to Mikołów and has everything a shift needs', () => {
    expect(AVAILABLE_MAPS.map((m) => m.id)).toContain('czernica');
    expect(map.id).toBe('czernica');
    expect(map.garages).toHaveLength(4);
    expect(map.landmarks.map((l) => l.id)).toEqual(expect.arrayContaining(['ratusz_gmina', 'dworzec', 'kosciol', 'dzwonnica']));
    expect(map.sidewalkSpots.length).toBeGreaterThan(150);
    for (const spot of map.sidewalkSpots) {
      expect(spot.address).toBeTruthy();
      expect(graph.edgeMap.has(spot.edgeId)).toBe(true);
      expect(Math.abs(spot.y - heightMap.sample(spot.x, spot.z))).toBeLessThan(0.3);
    }
  });

  it('links every street, passenger spot and garage to the starting point', () => {
    const next = new Map<string, string[]>();
    for (const { from, to } of graph.edges) {
      next.set(from, [...(next.get(from) ?? []), to]);
      next.set(to, [...(next.get(to) ?? []), from]);
    }
    const start = graph.findNearestNode(spawn.x, spawn.z).id;
    const reached = new Set([start]);
    const queue = [start];
    for (let id = queue.pop(); id; id = queue.pop()) {
      for (const other of next.get(id) ?? []) {
        if (reached.has(other)) continue;
        reached.add(other);
        queue.push(other);
      }
    }
    const cutOff = graph.edges.filter((edge) => !reached.has(edge.from));
    expect(cutOff.map((edge) => edge.name)).toEqual([]);
  });

  it('reaches Jeszkowice as far as Truskawkowa', () => {
    const streets = new Set(graph.edges.map((edge) => edge.name));
    for (const name of ['ul. Jelczańska', 'ul. Główna', 'ul. Truskawkowa']) expect(streets).toContain(name);
    expect(map.sidewalkSpots.some((spot) => spot.address.startsWith('ul. Truskawkowa'))).toBe(true);
  });

  it('takes passengers to the addresses that are modelled whole', () => {
    const garden = map.landmarks.find((l) => l.id === 'centrum_ogrodnicze')!;
    for (const [model, place, address] of [
      ['centrum_ogrodnicze', { x: garden.x, z: garden.z }, garden.name],
      ['plac_jana_pawla_3', { x: 131, z: 96 }, 'ul. Jana Pawła II 3'],
      ['wroclawska_96', { x: -5.7, z: 168.6 }, 'ul. Wrocławska 96'],
    ] as const) {
      expect(CZERNICA_SCENERY.placements.assets).toHaveProperty(`lm_${model}`);
      const spot = map.sidewalkSpots.find((s) => s.address === address)!;
      expect(Math.hypot(spot.x - place.x, spot.z - place.z), address).toBeLessThan(25);
    }
  });

  it('leaves the track beside Jana Pawła II 3 open all the way into the tunnel greenhouse', () => {
    const way = [[152, 93.6], [144, 91.75], [119.4, 84.05], [96, 76.6], [77.5, 70.9], [72, 69.3], [68.8, 65.2], [65.4, 55.8], [54, 53], [42.6, 54.6], [34, 51], [30.4, 41], [28.6, 33.4], [31.2, 29.9], [38.4, 32.2], [66, 40.3]];
    const blocked: string[] = [];
    for (let i = 1; i < way.length; i++) {
      const [[ax, az], [bx, bz]] = [way[i - 1], way[i]];
      const steps = Math.ceil(Math.hypot(bx - ax, bz - az));
      for (let s = 0; s <= steps; s++) {
        const [x, z] = [ax + ((bx - ax) * s) / steps, az + ((bz - az) * s) / steps];
        if (blockedBy(x, z, 1)) blocked.push(`${x.toFixed(1)}, ${z.toFixed(1)}`);
      }
    }
    expect(blocked).toEqual([]);
  });

  it('starts the taxi on the road, facing along it', () => {
    const { x, z, yaw } = spawn;
    const at = graph.projectPoint(x, z, -Math.sin(yaw), -Math.cos(yaw), 20)!;
    expect(at.distFromCenter).toBeLessThan(at.halfWidth);
    expect(Math.abs(at.dirX * -Math.sin(yaw) + at.dirZ * -Math.cos(yaw))).toBeGreaterThan(0.98);
    expect(blockedBy(x, z, 1)).toBeUndefined();
  });

  it('keeps walls, fences and poles out of the lanes', () => {
    const blocked: string[] = [];
    for (const edge of graph.edges) {
      const a = graph.getNode(edge.from)!;
      const b = graph.getNode(edge.to)!;
      const length = Math.hypot(b.x - a.x, b.z - a.z);
      const [ux, uz] = [(b.x - a.x) / length, (b.z - a.z) / length];
      for (let s = 0; s <= length; s += 1.5) {
        for (const side of [-1, 0, 1]) {
          const off = side * (edge.width / 2 - 1.3);
          const [x, z] = [a.x + ux * s - uz * off, a.z + uz * s + ux * off];
          if (blockedBy(x, z)) blocked.push(`${edge.name} at ${x.toFixed(0)}, ${z.toFixed(0)}`);
        }
      }
    }
    expect(blocked).toEqual([]);
  });

  it('gives people ways to walk that are clear of fences, parked cars and the traffic', () => {
    const strolls = map.sidewalkSpots.flatMap((spot) => (spot.stroll ? [{ ends: spot.stroll, address: spot.address }] : []));
    expect(strolls.length).toBeGreaterThan(map.sidewalkSpots.length * 0.9);
    const inTheWay = new Set<string>();
    for (const { ends, address } of strolls) {
      const [fromX, fromZ, toX, toZ] = ends;
      const length = Math.hypot(toX - fromX, toZ - fromZ);
      const [ux, uz] = [(toX - fromX) / length, (toZ - fromZ) / length];
      for (let s = 0; s <= length; s += 0.5) {
        const [x, z] = [fromX + ux * s, fromZ + uz * s];
        const at = graph.projectPoint(x, z, ux, uz, 20)!;
        const car = CZERNICA_SCENERY.parked.some((parked) => Math.hypot(parked[0] - x, parked[2] - z) < 1.2);
        if (car || blockedBy(x, z, 0.2) || at.distFromCenter < at.halfWidth) inTheWay.add(address);
      }
    }
    expect([...inTheWay]).toEqual([]);
  });

  it('takes Wrocławska under the railway without a step, and leaves the ground beside it level', () => {
    const [x, z] = [-682, -144];
    const at = graph.projectPoint(x, z, 1, 0, 40)!;
    const under = heightMap.natural.sample(at.closestX, at.closestZ) - heightMap.sample(at.closestX, at.closestZ);
    expect(under).toBeGreaterThan(4);
    for (const side of [-1, 1]) {
      const [px, pz] = [at.closestX - at.dirZ * side * 16, at.closestZ + at.dirX * side * 16];
      expect(heightMap.sample(px, pz)).toBeCloseTo(heightMap.natural.sample(px, pz), 1);
    }
    for (const edge of graph.edges) {
      if (edge.name !== 'ul. Wrocławska') continue;
      const a = graph.getNode(edge.from)!;
      const b = graph.getNode(edge.to)!;
      const steps = Math.ceil(edge.length);
      let last = heightMap.sample(a.x, a.z);
      for (let i = 1; i <= steps; i++) {
        const y = heightMap.sample(a.x + ((b.x - a.x) * i) / steps, a.z + ((b.z - a.z) * i) / steps);
        expect(Math.abs(y - last)).toBeLessThan(0.2);
        last = y;
      }
    }
  });

  it('has a model for every placed part and for each of its simpler versions', () => {
    const kit = objectNames('kit.glb');
    for (const part of Object.keys(CZERNICA_SCENERY.placements.assets)) {
      const { simpler = [], shadowPart } = CZERNICA_SCENERY.rules(part);
      for (const name of [part, ...simpler.map((level) => level.part), ...(shadowPart ? [shadowPart] : [])]) expect(kit, part).toContain(name);
    }
  });

  it('leaves room to drive into every garage', () => {
    for (const garage of map.garages) {
      const [ux, uz] = [Math.sin(garage.yaw), Math.cos(garage.yaw)];
      let onRoad = false;
      for (let s = 0; s < 60 && !onRoad; s += 1) {
        const [x, z] = [garage.x + ux * s, garage.z + uz * s];
        expect(blockedBy(x, z, 0.9), `${garage.name}, ${s} m from the gate`).toBeUndefined();
        const at = graph.projectPoint(x, z, ux, uz, 20);
        onRoad = at !== null && at.distFromCenter < at.halfWidth;
      }
      expect(onRoad, garage.name).toBe(true);
    }
  });
});
