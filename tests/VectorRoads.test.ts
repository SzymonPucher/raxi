import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { createMapById } from '../src/world/MapRegistry';
import { buildVectorRoads } from '../src/world/VectorRoads';

function assertGeometryValidAndUpward(mesh: THREE.Mesh, label: string): void {
  const geo = mesh.geometry;
  const pos = geo.getAttribute('position') as THREE.BufferAttribute;
  const norm = geo.getAttribute('normal') as THREE.BufferAttribute;
  const idx = geo.getIndex();

  expect(pos, `${label} position attribute`).toBeDefined();
  expect(norm, `${label} normal attribute`).toBeDefined();
  expect(idx, `${label} index buffer`).toBeDefined();
  expect(pos.count, `${label} vertex count`).toBeGreaterThan(0);

  for (let i = 0; i < pos.count; i++) {
    expect(Number.isFinite(pos.getX(i)), `${label} finite X[${i}]`).toBe(true);
    expect(Number.isFinite(pos.getY(i)), `${label} finite Y[${i}]`).toBe(true);
    expect(Number.isFinite(pos.getZ(i)), `${label} finite Z[${i}]`).toBe(true);
    expect(Number.isFinite(norm.getX(i)), `${label} finite NX[${i}]`).toBe(true);
    expect(Number.isFinite(norm.getY(i)), `${label} finite NY[${i}]`).toBe(true);
    expect(Number.isFinite(norm.getZ(i)), `${label} finite NZ[${i}]`).toBe(true);
  }

  geo.computeBoundingSphere();
  expect(geo.boundingSphere, `${label} boundingSphere`).not.toBeNull();
  expect(Number.isFinite(geo.boundingSphere!.radius), `${label} boundingSphere radius finite`).toBe(true);

  const indexArr = idx!.array;
  for (let t = 0; t < indexArr.length; t += 3) {
    const i0 = indexArr[t];
    const i1 = indexArr[t + 1];
    const i2 = indexArr[t + 2];
    const x0 = pos.getX(i0);
    const z0 = pos.getZ(i0);
    const x1 = pos.getX(i1);
    const z1 = pos.getZ(i1);
    const x2 = pos.getX(i2);
    const z2 = pos.getZ(i2);
    const ny = (z1 - z0) * (x2 - x0) - (x1 - x0) * (z2 - z0);
    expect(ny, `${label} tri ${t / 3} upward winding`).toBeGreaterThanOrEqual(0);
  }
}

describe('VectorRoads intersection & bend geometry', () => {
  for (const mapId of ['raxi_city', 'mikolow'] as const) {
    it(`builds clean, upward-facing, NaN-free vector road & intersection meshes for ${mapId}`, () => {
      const map = createMapById(mapId);
      const group = buildVectorRoads(map);

      const meshes: THREE.Mesh[] = [];
      group.traverse((obj) => {
        if ((obj as THREE.Mesh).isMesh) meshes.push(obj as THREE.Mesh);
      });
      expect(meshes.length).toBeGreaterThanOrEqual(3);

      for (const m of meshes) {
        assertGeometryValidAndUpward(m, `${mapId}:${m.name || 'mesh'}`);
      }

      // Verify every paired (inner, outer) vertex in intersectionFillets extends outward away from its intersection node
      const filletMesh = meshes.find((m) => m.name === 'intersectionFillets');
      expect(filletMesh).toBeDefined();
      const fPos = filletMesh!.geometry.getAttribute('position') as THREE.BufferAttribute;
      const fStyle = filletMesh!.geometry.getAttribute('aFilletStyle') as THREE.BufferAttribute;
      expect(fStyle).toBeDefined();
      expect(fPos.count % 2).toBe(0);

      const rbNodeIds = new Set<string>();
      for (const e of map.graph.edges) {
        if (e.isRoundabout) {
          rbNodeIds.add(e.from);
          rbNodeIds.add(e.to);
        }
      }
      const intersectionNodes = Array.from(map.graph.nodes.values()).filter((n) => {
        if (rbNodeIds.has(n.id)) return false;
        const deg = map.graph.edges.filter(
          (e) => !e.isShortcut && !e.isRoundabout && (e.from === n.id || e.to === n.id)
        ).length;
        return deg === 1 || deg >= 3;
      });

      for (let i = 0; i < fPos.count; i += 2) {
        const ix = fPos.getX(i);
        const iz = fPos.getZ(i);
        const ox = fPos.getX(i + 1);
        const oz = fPos.getZ(i + 1);
        const curbW = fStyle.getY(i);
        if (curbW <= 0.1) continue;

        expect(Math.hypot(ox - ix, oz - iz), `${mapId} fillet pair ${i / 2} width`).toBeGreaterThanOrEqual(
          curbW - 0.05
        );

        let nearestDist = Infinity;
        let secondDist = Infinity;
        let nx = 0;
        let nz = 0;
        for (const node of intersectionNodes) {
          const d = Math.hypot(node.x - ix, node.z - iz);
          if (d < nearestDist) {
            secondDist = nearestDist;
            nearestDist = d;
            nx = node.x;
            nz = node.z;
          } else if (d < secondDist) {
            secondDist = d;
          }
        }
        if (secondDist > 30) {
          const dIn = Math.hypot(ix - nx, iz - nz);
          const dOut = Math.hypot(ox - nx, oz - nz);
          expect(dOut, `${mapId} fillet pair ${i / 2} extends outward`).toBeGreaterThan(dIn);
        }
      }
    });
  }
});
