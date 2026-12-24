import * as THREE from 'three';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { createEmptyInputState } from '../src/input/Actions';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { StatSystem } from '../src/powers/StatSystem';
import { ChaseCamera } from '../src/camera/ChaseCamera';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { Rumble } from '../src/vehicle/Rumble';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';
import { createMapById } from '../src/world/MapRegistry';
import { PavedGround } from '../src/world/PavedGround';
import { addStreetGround } from '../src/world/streets/buildStreets';
import { readStreetPack } from '../src/world/streets/streetPack';
import { buildVectorRoads } from '../src/world/VectorRoads';

const { readFileSync } = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
const { gunzipSync } = await vi.importActual<{ gunzipSync(data: Uint8Array): Uint8Array }>('node:zlib');

const DT = 1 / 60;

interface Drive {
  isPavedAt?: (x: number, z: number) => boolean;
  /** Speed at the start in m/s */
  speed?: number;
  brake?: boolean;
  boost?: boolean;
}

/** Drives straight ahead (towards -z) on flat ground and returns the forward speed after every step. */
function drive(seconds: number, { isPavedAt, speed = 0, brake = false, boost = false }: Drive): { speeds: number[]; x: number } {
  const physics = new PhysicsWorld();
  const taxi = new ArcadeVehicle(physics, new VehicleStats(new StatSystem()), new HeightMap(6000, 12, () => 0), new THREE.Vector3(0, 0.75, 0));
  if (isPavedAt) taxi.isPavedAt = isPavedAt;
  taxi.body.setLinvel({ x: 0, y: 0, z: -speed }, true);
  const input = { ...createEmptyInputState(), throttle: brake ? 0 : 1, brake: brake ? 1 : 0 };
  const speeds: number[] = [];
  for (let i = 0; i < seconds / DT; i++) {
    taxi.step(DT, input, { allowControl: true, boost: boost ? 'nitro' : null });
    taxi.capturePreStepVelocity();
    physics.step(DT);
    taxi.clampPostStepVelocity();
    taxi.syncFromBody();
    speeds.push(taxi.velocity.dot(taxi.forwardDir));
  }
  const { x } = taxi.currPosition;
  physics.dispose();
  return { speeds, x };
}

const last = (values: number[]) => values[values.length - 1];
const grass = () => false;

describe('Driving off-road', () => {
  beforeAll(async () => {
    await PhysicsWorld.initRapier();
  });

  it.each([
    ['forwards', {}],
    ['with a boost', { boost: true }],
    ['in reverse', { brake: true }],
  ])('halves the top speed %s', (_, how) => {
    const road = last(drive(40, how).speeds);
    const field = last(drive(40, { ...how, isPavedAt: grass }).speeds);
    expect(Math.abs(road)).toBeGreaterThan(8);
    expect(field / road).toBeCloseTo(0.5, 1);
  });

  it('halves the acceleration', () => {
    const at = 0.5 / DT;
    const road = drive(1, {}).speeds[at];
    const field = drive(1, { isPavedAt: grass }).speeds[at];
    expect(field / road).toBeGreaterThan(0.45);
    expect(field / road).toBeLessThan(0.55);
  });

  it('slows a fast taxi down smoothly and lets it go again on the road', () => {
    // 200 m of field between two stretches of road
    const { speeds } = drive(14, { speed: 40, isPavedAt: (_, z) => z > -40 || z < -240 });
    const drops = speeds.slice(1).map((v, i) => speeds[i] - v);
    expect(Math.max(...drops)).toBeLessThan(0.4);
    expect(Math.min(...speeds)).toBeLessThan(30);
    expect(last(speeds)).toBeGreaterThan(35);
  });

  it('costs half as much with two wheels on the verge, without pulling the taxi there', () => {
    const { speeds, x } = drive(40, { isPavedAt: (at) => at < 0 });
    expect(last(speeds) / last(drive(40, {}).speeds)).toBeCloseTo(0.75, 1);
    expect(Math.abs(x)).toBeLessThan(0.3);
  });
});

describe('Shaking off-road', () => {
  /** The strongest jolt in two seconds after one second to get going, at a frame rate. */
  const jolts = (speed: number, offRoad: number, fps = 60) => {
    const rumble = new Rumble();
    const seen: number[] = [];
    for (let i = 0; i < fps * 3; i++) {
      rumble.update(1 / fps, speed, offRoad);
      if (i > fps) seen.push(rumble.bounce);
    }
    return { most: Math.max(...seen.map(Math.abs)), turns: seen.filter((v, i) => i > 1 && (v - seen[i - 1]) * (seen[i - 1] - seen[i - 2]) < 0).length };
  };

  it('only happens on rough ground and in motion, and less with two wheels on the verge', () => {
    expect(jolts(20, 0).most).toBe(0);
    expect(jolts(0, 1).most).toBe(0);
    expect(jolts(20, 1).most).toBeGreaterThan(0.6);
    expect(jolts(20, 0.5).most).toBeCloseTo(jolts(20, 1).most / 2, 2);
    expect(jolts(4, 1).most).toBeLessThan(jolts(20, 1).most / 2);
  });

  it('has the same rhythm at 30 and at 144 frames per second', () => {
    expect(Math.abs(jolts(20, 1, 30).turns - jolts(20, 1, 144).turns)).toBeLessThanOrEqual(4);
  });

  it('leaves the view still when camera shake is turned off', async () => {
    await PhysicsWorld.initRapier();
    const physics = new PhysicsWorld();
    const taxi = new ArcadeVehicle(physics, new VehicleStats(new StatSystem()), new HeightMap(600, 12, () => 0), new THREE.Vector3(0, 0.75, 0));
    const turned = (shakeEnabled: boolean) => {
      const camera = new ChaseCamera(new THREE.PerspectiveCamera(), physics);
      camera.snapToVehicle(taxi);
      camera.shakeEnabled = shakeEnabled;
      camera.rumble = new Rumble();
      let most = 0;
      for (let i = 0; i < 120; i++) {
        camera.rumble.update(DT, 20, 1);
        camera.update(taxi, 1, DT, false);
        most = Math.max(most, Math.abs(camera.camera.rotation.z));
      }
      return most;
    };
    expect(turned(true)).toBeGreaterThan(0.002);
    expect(turned(false)).toBeLessThan(1e-6);
    physics.dispose();
  });
});

describe('What counts as paved', () => {
  it('fills shapes without gaps between their triangles', () => {
    const ground = new PavedGround({ minX: -50, maxX: 50, minZ: -50, maxZ: 50 });
    const middle = [1.3, -2.1];
    const ring = Array.from({ length: 23 }, (_, i) => [Math.cos((i / 23) * Math.PI * 2) * 30, Math.sin((i / 23) * Math.PI * 2) * 30]);
    ring.forEach(([x, z], i) => {
      const [nx, nz] = ring[(i + 1) % ring.length];
      ground.addTriangle(middle[0], middle[1], x, z, nx, nz);
    });
    for (let x = -49.9; x < 50; x += 0.37) {
      for (let z = -49.9; z < 50; z += 0.37) {
        const away = Math.hypot(x, z);
        if (away < 29) expect(ground.isPaved(x, z)).toBe(true);
        if (away > 31) expect(ground.isPaved(x, z)).toBe(false);
      }
    }
    expect(ground.isPaved(80, 0)).toBe(false);
  });

  it('is every street of Mikołów with its pavements, but not the lawns beside them', () => {
    const map = createMapById('mikolow');
    const pack = readStreetPack(new Uint8Array(gunzipSync(readFileSync(new URL('../src/assets/mikolow/streets.pack', import.meta.url)))).buffer);
    const ground = new PavedGround(map.heightMap.area);
    addStreetGround(pack, ground);
    ground.addStreets(map.graph);
    ground.addMarked(buildVectorRoads(map));

    let pavements = 0;
    for (const edge of map.graph.edges) {
      if (edge.isRoundabout) continue;
      const [a, b] = [map.graph.getNode(edge.from)!, map.graph.getNode(edge.to)!];
      const [x, z] = [(a.x + b.x) / 2, (a.z + b.z) / 2];
      const [rx, rz] = [-(b.z - a.z) / edge.length, (b.x - a.x) / edge.length];
      for (const side of [-0.4, 0, 0.4]) expect(ground.isPaved(x + rx * side * edge.width, z + rz * side * edge.width)).toBe(true);
      const beside = edge.width / 2 + 0.8;
      if ((edge.sidewalkRightWidth ?? 0) > 1.5 && ground.isPaved(x + rx * beside, z + rz * beside)) pavements++;
    }
    expect(pavements).toBeGreaterThan(100);

    // The meadow of Planty park and the middle of a roundabout
    const park = map.greenZones!.find((zone) => zone.kind === 'park')!;
    const inPark = park.polygon.reduce(([x, z], p) => [x + p[0] / park.polygon.length, z + p[1] / park.polygon.length], [0, 0]);
    expect(ground.isPaved(inPark[0], inPark[1])).toBe(false);
    const { x, z } = map.graph.edges.find((edge) => edge.roundaboutCenter)!.roundaboutCenter!;
    expect(ground.isPaved(x, z)).toBe(false);
  });
});
