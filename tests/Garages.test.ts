import { describe, expect, it, vi } from 'vitest';
import * as THREE from 'three';
import { setGarageName } from '../src/world/Garages';
import { createMapById } from '../src/world/MapRegistry';

const { readFileSync } = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');

interface Gltf {
  nodes: Array<{ name: string; mesh: number }>;
  meshes: Array<{ primitives: Array<{ attributes: Record<string, number>; material: number }> }>;
  materials: Array<{ name: string }>;
  accessors: Array<{ min?: number[]; max?: number[] }>;
}

function readModel(): Gltf {
  const file = new Uint8Array(readFileSync(new URL('../src/assets/models/garage.glb', import.meta.url)));
  const length = new DataView(file.buffer).getUint32(12, true);
  return JSON.parse(new TextDecoder().decode(file.subarray(20, 20 + length))) as Gltf;
}

/** From the middle of a garage to beyond the concrete in front of it, short of any street. */
const WAY = 10.9;

describe('Garages', () => {
  const gltf = readModel();
  const partsOf = (name: string) => {
    const node = gltf.nodes.find((n) => n.name === name);
    expect(node, name).toBeDefined();
    return gltf.meshes[node!.mesh].primitives;
  };

  it('has every part of the garage and every sign, with the colours the game reads', () => {
    for (const name of ['Garage', 'GarageInside', 'GarageGlow', 'NameGarage', 'NameTaniArmani', 'GarageFloor', 'GarageLines']) {
      for (const part of partsOf(name)) expect(part.attributes.COLOR_0).toBeDefined();
    }
    for (const name of ['Pickup1', 'Pickup2', 'Pickup3', 'Dropoff', 'Repair']) {
      const parts = partsOf(name);
      expect(parts.map((p) => gltf.materials[p.material].name)).toContain('Tint');
      // Signs stand on their tip
      const lowest = Math.min(...parts.map((p) => gltf.accessors[p.attributes.POSITION].min![1]));
      expect(Math.abs(lowest)).toBeLessThan(0.05);
    }
    expect(partsOf('Garage').map((p) => gltf.materials[p.material].name)).toContain('Paint');
  });

  it('shows one name at a time', () => {
    const root = new THREE.Group();
    const [garage, taniArmani] = ['NameGarage', 'NameTaniArmani'].map((name) => {
      const part = new THREE.Object3D();
      part.name = name;
      root.add(part);
      return part;
    });
    setGarageName(root, false);
    expect([garage.visible, taniArmani.visible]).toEqual([true, false]);
    setGarageName(root, true);
    expect([garage.visible, taniArmani.visible]).toEqual([false, true]);
  });

  it('keeps fences off the way from the street into every garage in Mikołów', () => {
    const map = createMapById('mikolow');
    for (const g of map.garages) {
      const cos = Math.cos(g.yaw);
      const sin = Math.sin(g.yaw);
      const crossing = (map.fences ?? []).filter((f) =>
        f.points.slice(1).some(([bx, bz], i) => {
          const [ax, az] = f.points[i];
          for (let t = 0; t <= 1; t += 0.01) {
            const x = ax + (bx - ax) * t - g.x;
            const z = az + (bz - az) * t - g.z;
            const ahead = x * sin + z * cos;
            if (Math.abs(x * cos - z * sin) < 4.5 && ahead > 0 && ahead < WAY) return true;
          }
          return false;
        })
      );
      expect(crossing, g.id).toEqual([]);
    }
  });
});
