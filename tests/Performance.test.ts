import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { CG } from '../src/physics/collisionGroups';
import { TrafficLights } from '../src/traffic/TrafficLights';
import { createMapDefinition } from '../src/world/mapData';
import {
  makeDistanceCulled,
  mergeStaticChildMeshes,
  splitGeometryIntoTiles,
  tileLargeStaticMeshes,
  tileStaticInstancedMeshes,
  updateDistanceCulling,
} from '../src/world/StaticBatching';

function triangleSet(geo: THREE.BufferGeometry): string[] {
  const pos = geo.attributes.position;
  const idx = geo.index;
  const tris: string[] = [];
  const count = idx ? idx.count : pos.count;
  for (let i = 0; i < count; i += 3) {
    const verts: string[] = [];
    for (let k = 0; k < 3; k++) {
      const v = idx ? idx.getX(i + k) : i + k;
      verts.push(`${pos.getX(v).toFixed(3)},${pos.getY(v).toFixed(3)},${pos.getZ(v).toFixed(3)}`);
    }
    tris.push(verts.join('|'));
  }
  return tris.sort();
}

describe('Static mesh tiling', () => {
  it('splits a map-wide geometry into tiles containing exactly the original triangles', () => {
    const geo = new THREE.PlaneGeometry(2000, 2000, 40, 40);
    geo.rotateX(-Math.PI / 2);
    const colors = new Float32Array(geo.attributes.position.count * 3).map((_, i) => (i % 7) / 7);
    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

    const tiles = splitGeometryIntoTiles(geo, 500);
    expect(tiles.length).toBe(16);

    const merged = tiles.flatMap((t) => triangleSet(t)).sort();
    expect(merged).toEqual(triangleSet(geo));
    for (const t of tiles) {
      expect(Object.keys(t.attributes).sort()).toEqual(['color', 'normal', 'position', 'uv']);
      expect(t.boundingSphere!.radius).toBeLessThan(500);
    }
  });

  it('keeps the original mesh object as an empty, non-rendering container', () => {
    const root = new THREE.Group();
    const geo = new THREE.PlaneGeometry(2000, 2000, 40, 40);
    geo.rotateX(-Math.PI / 2);
    const mat = new THREE.MeshLambertMaterial();
    const mesh = new THREE.Mesh(geo, mat);
    mesh.receiveShadow = true;
    mesh.renderOrder = 1;
    root.add(mesh);

    tileLargeStaticMeshes(root, { tileSize: 500 });
    expect(mesh.parent).toBe(root);
    expect(mesh.geometry.attributes.position).toBeUndefined();
    expect(mesh.layers.mask).toBe(0);
    expect(mesh.children.length).toBe(16);
    for (const tile of mesh.children as THREE.Mesh[]) {
      expect(tile.material).toBe(mat);
      expect(tile.receiveShadow).toBe(true);
      expect(tile.renderOrder).toBe(1);
      expect(tile.frustumCulled).toBe(true);
    }
  });

  it('splits instanced props into culled cells while preserving every instance and colour', () => {
    const root = new THREE.Group();
    const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshLambertMaterial(), 100);
    inst.frustumCulled = false;
    inst.castShadow = true;
    const m = new THREE.Matrix4();
    for (let i = 0; i < 100; i++) {
      m.makeTranslation((i % 10) * 150 - 700, 0, Math.floor(i / 10) * 150 - 700);
      inst.setMatrixAt(i, m);
      inst.setColorAt(i, new THREE.Color(i / 100, 0, 0));
    }
    root.add(inst);

    const cells = tileStaticInstancedMeshes(root, 500);
    expect(inst.parent).toBeNull();
    expect(cells.length).toBeGreaterThan(1);
    expect(cells.reduce((n, c) => n + c.count, 0)).toBe(100);
    const reds: number[] = [];
    const c = new THREE.Color();
    for (const cell of cells) {
      expect(cell.frustumCulled).toBe(true);
      expect(cell.castShadow).toBe(true);
      expect(cell.boundingSphere).not.toBeNull();
      for (let i = 0; i < cell.count; i++) {
        cell.getColorAt(i, c);
        reds.push(Math.round(c.r * 100));
      }
    }
    expect(reds.sort((a, b) => a - b)).toEqual([...Array(100).keys()]);

    const culled = makeDistanceCulled(cells);
    updateDistanceCulling(culled, -700, -700, 300);
    const visible = cells.filter((cell) => cell.visible).length;
    expect(visible).toBeGreaterThan(0);
    expect(visible).toBeLessThan(cells.length);
  });

  it('merges rigid sub-meshes per material but leaves kept and mirrored meshes alone', () => {
    const group = new THREE.Group();
    const red = new THREE.MeshBasicMaterial({ color: 0xff0000 });
    const blue = new THREE.MeshBasicMaterial({ color: 0x0000ff });
    const a = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), red);
    a.position.set(2, 0, 0);
    const b = new THREE.Mesh(new THREE.SphereGeometry(0.5), red);
    b.position.set(-2, 0, 0);
    const c = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), blue);
    const flame = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), red);
    const mirrored = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), red);
    mirrored.scale.set(-1, 1, 1);
    group.add(a, b, c, flame, mirrored);

    mergeStaticChildMeshes(group, [flame]);
    const meshes = group.children as THREE.Mesh[];
    expect(meshes.length).toBe(4);
    expect(meshes).toContain(c);
    expect(meshes).toContain(flame);
    expect(meshes).toContain(mirrored);
    const merged = meshes.find((m) => m !== c && m !== flame && m !== mirrored)!;
    expect(merged.material).toBe(red);
    merged.geometry.computeBoundingBox();
    expect(merged.geometry.boundingBox!.min.x).toBeCloseTo(-2.5);
    expect(merged.geometry.boundingBox!.max.x).toBeCloseTo(2.5);
  });
});

describe('Static collider streaming', () => {
  it('only keeps small static colliders near the focus enabled, and re-enables them on approach', async () => {
    await PhysicsWorld.initRapier();
    const physics = new PhysicsWorld();
    const near = physics.createStaticBox(10, 1, 10, 1, 1, 1, { kind: 'building' }, CG.STATIC_WORLD);
    const far = physics.createStaticBox(900, 1, 900, 1, 1, 1, { kind: 'building' }, CG.STATIC_WORLD);
    const huge = physics.createStaticBox(0, 1, -1000, 1000, 1, 5, { kind: 'building' }, CG.STATIC_WORLD);
    const tri = physics.createStaticTrimesh(
      new Float32Array([600, 0, 600, 604, 0, 600, 600, 0, 604]),
      new Uint32Array([0, 1, 2]),
      { kind: 'building' },
      CG.STATIC_WORLD
    );

    // Without a focus everything stays live.
    physics.step(1 / 60);
    expect([near, far, huge, tri].every((c) => c.isEnabled())).toBe(true);

    const focus = { x: 0, z: 0 };
    physics.setStreamingFocus(() => focus);
    physics.step(1 / 60);
    expect(near.isEnabled()).toBe(true);
    expect(far.isEnabled()).toBe(false);
    expect(tri.isEnabled()).toBe(false);
    expect(huge.isEnabled()).toBe(true); // world-bounds walls are never streamed

    focus.x = 880;
    focus.z = 880;
    // Raycasts refresh streaming too (e.g. the wheel rays right after a teleport)...
    physics.castRay({ x: 900, y: 10, z: 900 }, { x: 0, y: -1, z: 0 }, 20, CG.STATIC_WORLD);
    expect(far.isEnabled()).toBe(true);
    // ...and the collider is queryable after the next physics step.
    physics.step(1 / 60);
    const hit = physics.castRay({ x: 900, y: 10, z: 900 }, { x: 0, y: -1, z: 0 }, 20, CG.STATIC_WORLD);
    expect(hit).not.toBeNull();
    expect(near.isEnabled()).toBe(false);
    expect(tri.isEnabled()).toBe(false);

    physics.setStreamingFocus(null);
    expect([near, far, huge, tri].every((c) => c.isEnabled())).toBe(true);
    physics.dispose();
  });
});

describe('Instanced traffic lights', () => {
  it('renders every signal with 3 instanced meshes and keeps phase colours in sync', () => {
    const map = createMapDefinition();
    const lights = new TrafficLights(map);
    const signals = [...map.graph.nodes.values()].filter((n) => n.hasTrafficLight);
    expect(signals.length).toBeGreaterThan(0);
    expect(lights.group.children.length).toBe(3);
    const bulbs = lights.group.children[2] as THREE.InstancedMesh;
    expect(bulbs.count).toBe(signals.length * 8);

    const node = signals[0];
    const c = new THREE.Color();
    const expectBulbs = (first: number, hex: number) => {
      for (let i = first; i < first + 2; i++) {
        bulbs.getColorAt(i, c);
        expect(c.getHex()).toBe(hex);
      }
    };
    lights.reset();
    // Find a time where the first signal is N-S green, then E-W green.
    for (let t = 0; t < 200; t++) {
      const phase = lights.getPhase(node.id);
      if (phase === 'ns_green') {
        expectBulbs(0, 0x00e676); // N-S bulbs of pole 1
        expectBulbs(2, 0xff1744); // E-W bulbs of pole 1
      } else if (phase === 'ew_green') {
        expectBulbs(0, 0xff1744);
        expectBulbs(2, 0x00e676);
      }
      lights.update(0.5);
    }
  });
});
