import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { ChunkBuilder } from '../src/world/Chunks';

/** Builds one chunk and returns its only mesh. */
function build(fill: (chunks: ChunkBuilder) => void): THREE.BufferGeometry {
  const chunks = new ChunkBuilder(100);
  chunks.registerMaterial('fence', new THREE.MeshBasicMaterial());
  fill(chunks);
  let found: THREE.BufferGeometry | undefined;
  chunks.build().root.traverse((object) => {
    if ((object as THREE.Mesh).isMesh) found = (object as THREE.Mesh).geometry;
  });
  return found!;
}

/** Whether every triangle faces the side that its normals point to. */
function facesOutwards(geometry: THREE.BufferGeometry): boolean {
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  const corner = (i: number) => new THREE.Vector3().fromBufferAttribute(position, i);
  const index = geometry.index!.array;
  for (let i = 0; i < index.length; i += 3) {
    const [a, b, c] = [corner(index[i]), corner(index[i + 1]), corner(index[i + 2])];
    const facing = b.sub(a).cross(c.sub(a));
    if (facing.dot(new THREE.Vector3().fromBufferAttribute(normal, index[i])) <= 0) return false;
  }
  return true;
}

const size = (geometry: THREE.BufferGeometry) => {
  geometry.computeBoundingBox();
  return geometry.boundingBox!.getSize(new THREE.Vector3());
};

describe('Fence parts in map chunks', () => {
  it('draws an upright bar with three sides that face outwards', () => {
    const bar = build((chunks) => chunks.addUprightBar('fence', 10, 20, 1, 2.5, 0.02, 0.4, 0xffffff));
    expect(bar.index!.count / 3).toBe(6);
    expect(facesOutwards(bar)).toBe(true);
    expect(size(bar).y).toBeCloseTo(1.5);
    expect(size(bar).x).toBeLessThanOrEqual(0.04);
  });

  it('draws a rail through all its joints with four sides that face outwards', () => {
    const rail = build((chunks) => chunks.addRail('fence', [{ x: 0, y: 1, z: 0 }, { x: 3, y: 2, z: 4 }, { x: 6, y: 1.5, z: 8 }], 0.06, 0.08, 0xffffff));
    expect(rail.index!.count / 3).toBe(16);
    expect(facesOutwards(rail)).toBe(true);
    expect(size(rail).y).toBeCloseTo(1.08);
  });

  it('shares the corners of boxes and of models it is given', () => {
    const box = build((chunks) => {
      chunks.addOrientedBox(0, 0, 'fence', 0, 1, 0, 1, 2, 1, 0.3, 0xffffff, 0);
      chunks.addGeometry(5, 5, 'fence', new THREE.BoxGeometry(1, 1, 1));
      chunks.addGeometry(8, 8, 'fence', new THREE.BoxGeometry(1, 1, 1).toNonIndexed());
    });
    expect(facesOutwards(box)).toBe(true);
    const fromBoxes = box.getAttribute('position').count;
    expect(fromBoxes).toBeLessThanOrEqual(24 + 24 + 36);
  });
});
