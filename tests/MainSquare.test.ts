import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { Rng } from '../src/core/Rng';
import { PhysicsWorld, RAPIER } from '../src/physics/PhysicsWorld';
import { PedestriansManager } from '../src/traffic/Pedestrians';
import { getLocationLabel } from '../src/ui/hud/HUD';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { MainSquare, buildMainSquare, registerMainSquareModel } from '../src/world/MainSquare';
import { createMapById } from '../src/world/MapRegistry';
import { planShopfronts } from '../src/world/Shopfronts';
import { findPedestrianArea } from '../src/world/mapData';

const map = createMapById('mikolow');
const inZone = (x: number, z: number) => findPedestrianArea(map, x, z) !== null;

/** Points every half metre along a line, both ends included. */
function pointsAlong(
  [ax, az]: readonly number[],
  [bx, bz]: readonly number[]
): Array<[number, number]> {
  const steps = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) * 2));
  return Array.from({ length: steps + 1 }, (_, i) => [
    ax + ((bx - ax) * i) / steps,
    az + ((bz - az) * i) / steps,
  ]);
}

function taxiAt(x: number, z: number): ArcadeVehicle {
  return {
    currPosition: new THREE.Vector3(x, map.heightMap.sample(x, z), z),
    forwardDir: new THREE.Vector3(0, 0, 1),
    speed: 0,
    isGhost: false,
  } as unknown as ArcadeVehicle;
}

describe('Car-free Rynek, ul. Jana Pawła II and ul. Krakowska', () => {
  it('has no road across it, and so no traffic and no routes', () => {
    for (const e of map.graph.edges) {
      const a = map.graph.getNode(e.from)!;
      const b = map.graph.getNode(e.to)!;
      const inside = pointsAlong([a.x, a.z], [b.x, b.z]).filter(([x, z]) => inZone(x, z));
      // A street that leads up to the zone may just reach over its edge
      expect(inside.length / 2, `${e.from}->${e.to} (${e.name})`).toBeLessThan(3);
    }
  });

  it('keeps the start point, passenger stops and roadside fences out', () => {
    expect(inZone(map.spawn!.x, map.spawn!.z)).toBe(false);
    for (const lm of map.landmarks) expect(inZone(lm.curbX, lm.curbZ), lm.id).toBe(false);
    for (const s of map.sidewalkSpots) expect(inZone(s.x, s.z), s.address).toBe(false);
    for (const f of map.fences ?? []) {
      for (let i = 1; i < f.points.length; i++) {
        const inside = pointsAlong(f.points[i - 1], f.points[i]).filter(([x, z]) => inZone(x, z));
        expect(inside, `${f.style} from ${f.points[0]}`).toEqual([]);
      }
    }
  });

  it('is named on the HUD although it has no road', () => {
    expect(getLocationLabel(map, 57, 130, 0).street).toBe('Rynek');
    expect(getLocationLabel(map, 110, 8, 0).street).toBe('ul. Jana Pawła II');
    expect(getLocationLabel(map, 60, 237, 0).street).toBe('ul. Krakowska');
  });

  it('draws a crowd to the square and the street', () => {
    for (const [x, z] of [
      [57, 130],
      [118, -30],
    ]) {
      const peds = new PedestriansManager(map);
      const rng = new Rng(2002);
      for (let i = 0; i < 60; i++) peds.update(0.1, taxiAt(x, z), [], [], rng, i * 0.1, false);
      const strolling = peds.getActivePedestrians().filter((p) => inZone(p.x, p.z));
      expect(strolling.length, `around ${x}, ${z}`).toBeGreaterThan(10);
    }
  });

  it('puts shopfronts and doors on house walls that look onto it, side by side', () => {
    const fronts = planShopfronts(map);
    expect(fronts.filter((f) => f.kind === 'shop').length).toBeGreaterThan(80);
    expect(fronts.filter((f) => f.kind === 'door').length).toBeGreaterThan(40);
    const width = (f: (typeof fronts)[number]) => (f.kind === 'shop' ? 4.75 : 2.375) * f.scaleX;
    fronts.forEach((f, i) => {
      const out = [-Math.sin(f.yaw), -Math.cos(f.yaw)];
      expect(
        inZone(f.x + out[0], f.z + out[1]),
        `front at ${f.x.toFixed(1)}, ${f.z.toFixed(1)}`
      ).toBe(true);
      expect(Math.abs(f.scaleY - 1)).toBeLessThan(0.25);
      for (const other of fronts.slice(i + 1)) {
        if (Math.abs(other.yaw - f.yaw) > 0.01) continue;
        const gap = Math.hypot(other.x - f.x, other.z - f.z) - (width(f) + width(other)) / 2;
        expect(gap, `fronts at ${f.x.toFixed(1)}, ${f.z.toFixed(1)}`).toBeGreaterThan(-0.01);
      }
    });
  });
});

describe('Blender model of the square', () => {
  let square: MainSquare;
  const solids: Array<{ x: number; z: number; yaw: number; halfX: number; halfZ: number }> = [];

  /** Distance from a point to the nearest solid thing on the ground. */
  const clearance = (x: number, z: number) =>
    Math.min(
      ...solids.map((s) => {
        const p = new THREE.Vector3(x - s.x, 0, z - s.z).applyAxisAngle(
          new THREE.Vector3(0, 1, 0),
          -s.yaw
        );
        return Math.hypot(
          Math.max(0, Math.abs(p.x) - s.halfX),
          Math.max(0, Math.abs(p.z) - s.halfZ)
        );
      })
    );

  beforeAll(async () => {
    await PhysicsWorld.initRapier();
    // Typed by hand because the project does not depend on @types/node.
    const fs = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
    const file = fs.readFileSync(new URL('../src/assets/models/main_square.glb', import.meta.url));
    const picture = () => new THREE.Texture();
    registerMainSquareModel(await new GLTFLoader().parseAsync(new Uint8Array(file).buffer, ''), {
      pattern: picture(),
      shade: picture(),
      setts: picture(),
      mosaic: picture(),
      leaves: picture(),
      shops: picture(),
    });
    const physics = new PhysicsWorld();
    square = buildMainSquare(map, physics)!;
    physics.world.forEachCollider((c) => {
      const box = c.shape as RAPIER.Cuboid;
      const { x, z } = c.translation();
      const q = c.rotation();
      const yaw = new THREE.Euler().setFromQuaternion(
        new THREE.Quaternion(q.x, q.y, q.z, q.w),
        'YXZ'
      ).y;
      solids.push({ x, z, yaw, halfX: box.halfExtents.x, halfZ: box.halfExtents.z });
    });
  });

  it('is built from sound meshes', () => {
    expect(square.group.children.length).toBeGreaterThan(20);
    square.group.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.geometry.computeBoundingSphere();
      expect(Number.isFinite(mesh.geometry.boundingSphere!.radius)).toBe(true);
    });
  });

  it('paves the ground at the height of the terrain', () => {
    const paving = square.group.children.filter((o) =>
      (o as THREE.Mesh).geometry?.getAttribute('setts')
    ) as THREE.Mesh[];
    expect(paving.length).toBe(3);
    for (const { geometry } of paving) {
      const p = geometry.getAttribute('position');
      for (let i = 0; i < p.count; i++) {
        const above = p.getY(i) - map.heightMap.sample(p.getX(i), p.getZ(i));
        expect(above).toBeGreaterThan(0.02);
        expect(above).toBeLessThan(0.06);
      }
    }
  });

  it('leaves people room to stroll between benches, trees, the fountain and the shops', () => {
    expect(solids.length).toBeGreaterThan(300);
    for (const w of map.pedestrianZone!.walks) {
      const closest = Math.min(...pointsAlong(w.from, w.to).map(([x, z]) => clearance(x, z)));
      expect(closest, `${w.street}, walk from ${w.from}`).toBeGreaterThan(0.6);
    }
  });

  it('lets the taxi in through the gap in every row of bollards', () => {
    for (const [name, x, z] of [
      ['ul. Jana Pawła II, north end', 124, -119.5],
      ['alley to ul. św. Wojciecha', 132.5, 125],
      ['ul. Krakowska, west end', 3.8, 233.1],
      ['ul. Krakowska, east end', 114.8, 260.6],
      ['west of the town hall square', 10.2, 120.4],
    ] as const) {
      expect(clearance(x, z), name).toBeGreaterThan(1.4);
    }
  });
});
