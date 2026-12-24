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

  let nonFinite = 0;
  for (let i = 0; i < pos.count; i++) {
    if (
      !Number.isFinite(pos.getX(i)) ||
      !Number.isFinite(pos.getY(i)) ||
      !Number.isFinite(pos.getZ(i)) ||
      !Number.isFinite(norm.getX(i)) ||
      !Number.isFinite(norm.getY(i)) ||
      !Number.isFinite(norm.getZ(i))
    ) {
      nonFinite++;
    }
  }
  expect(nonFinite, `${label} finite positions/normals`).toBe(0);

  geo.computeBoundingSphere();
  expect(geo.boundingSphere, `${label} boundingSphere`).not.toBeNull();
  expect(Number.isFinite(geo.boundingSphere!.radius), `${label} boundingSphere radius finite`).toBe(true);

  const indexArr = idx!.array;
  let inverted = 0;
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
    if (ny < 0) inverted++;
  }
  expect(inverted, `${label} upward-facing triangles`).toBe(0);
}

describe('VectorRoads intersection & bend geometry', () => {
  for (const mapId of ['mikolow'] as const) {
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
      const rbCenters: Array<{ cx: number; cz: number; maxR: number; outerRingMinR: number }> = [];
      const rbById = new Map<string, Array<(typeof map.graph.edges)[number]>>();
      for (const e of map.graph.edges) {
        if (e.isRoundabout && e.roundaboutId) {
          rbNodeIds.add(e.from);
          rbNodeIds.add(e.to);
          const list = rbById.get(e.roundaboutId) ?? [];
          list.push(e);
          rbById.set(e.roundaboutId, list);
        }
      }
      for (const rbEdges of rbById.values()) {
        const s = new Set<string>();
        let sumW = 0;
        for (const e of rbEdges) {
          s.add(e.from);
          s.add(e.to);
          sumW += e.width;
        }
        const ns = Array.from(s)
          .map((id) => map.graph.getNode(id)!)
          .filter(Boolean);
        const cx = ns.reduce((acc, n) => acc + n.x, 0) / ns.length;
        const cz = ns.reduce((acc, n) => acc + n.z, 0) / ns.length;
        const halfRing = Math.max(7.0, sumW / rbEdges.length) * 0.5;
        const radii = ns.map((n) => Math.hypot(n.x - cx, n.z - cz));
        rbCenters.push({
          cx,
          cz,
          maxR: Math.max(...radii) + halfRing + 14,
          outerRingMinR: Math.min(...radii) + halfRing - 0.5,
        });
      }
      const intersectionNodes = Array.from(map.graph.nodes.values()).filter((n) => {
        if (rbNodeIds.has(n.id)) return false;
        const deg = map.graph.edges.filter(
          (e) => !e.isShortcut && !e.isRoundabout && (e.from === n.id || e.to === n.id)
        ).length;
        return deg === 1 || deg >= 3;
      });

      let badWidths = 0;
      let badOutward = 0;
      for (let i = 0; i < fPos.count; i += 2) {
        const ix = fPos.getX(i);
        const iz = fPos.getZ(i);
        const ox = fPos.getX(i + 1);
        const oz = fPos.getZ(i + 1);
        const curbW = fStyle.getY(i);
        if (curbW <= 0.1) continue;

        if (Math.hypot(ox - ix, oz - iz) < curbW - 0.05) {
          badWidths++;
        }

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
        const nearRb = rbCenters.find((rb) => Math.hypot(ix - rb.cx, iz - rb.cz) <= rb.maxR);
        if (nearestDist < 18 && secondDist > 30 && !nearRb) {
          const dIn = Math.hypot(ix - nx, iz - nz);
          const dOut = Math.hypot(ox - nx, oz - nz);
          if (dOut <= dIn) badOutward++;
        } else if (nearRb && nearestDist > 18) {
          // Outer roundabout curbs must never fold inward into the roundabout ring
          const dOut = Math.hypot(ox - nearRb.cx, oz - nearRb.cz);
          if (dOut < nearRb.outerRingMinR) badOutward++;
        }
      }
      expect(badWidths, `${mapId} fillet widths >= curbW`).toBe(0);
      expect(badOutward, `${mapId} fillets extend outward`).toBe(0);
    });
  }

  it('keeps non-roundabout road ribbons strictly outside Mikołów roundabout asphalt rings', () => {
    const map = createMapById('mikolow');
    const group = buildVectorRoads(map);

    const roadMesh = group.getObjectByName('vectorRoads') as THREE.Mesh;
    expect(roadMesh).toBeDefined();
    const pos = roadMesh.geometry.getAttribute('position') as THREE.BufferAttribute;
    const flags = roadMesh.geometry.getAttribute('aRoadFlags') as THREE.BufferAttribute;

    // Collect roundabout centers and radii from graph
    const rbGroups = new Map<string, Array<(typeof map.graph.edges)[number]>>();
    for (const e of map.graph.edges) {
      if (e.isRoundabout && e.roundaboutId) {
        const list = rbGroups.get(e.roundaboutId) ?? [];
        list.push(e);
        rbGroups.set(e.roundaboutId, list);
      }
    }

    const rbs: Array<{
      id: string;
      cx: number;
      cz: number;
      halfRing: number;
      sampleR: (ang: number) => number;
      maxR: number;
    }> = [];
    for (const [id, rbEdges] of rbGroups.entries()) {
      const nodeIds = new Set<string>();
      let sumW = 0;
      for (const e of rbEdges) {
        nodeIds.add(e.from);
        nodeIds.add(e.to);
        sumW += e.width;
      }
      const nodes = Array.from(nodeIds)
        .map((nid) => map.graph.getNode(nid)!)
        .filter(Boolean);
      const center = rbEdges[0].roundaboutCenter;
      const cx = center ? center.x : nodes.reduce((s, n) => s + n.x, 0) / nodes.length;
      const cz = center ? center.z : nodes.reduce((s, n) => s + n.z, 0) / nodes.length;
      const polar = nodes
        .map((n) => ({ ang: Math.atan2(n.z - cz, n.x - cx), rad: Math.hypot(n.x - cx, n.z - cz) }))
        .sort((a, b) => a.ang - b.ang);
      const halfRing = Math.max(7.0, sumW / rbEdges.length) * 0.5;
      const maxR = Math.max(...polar.map((p) => p.rad)) + halfRing + 2;
      const sampleR = (ang: number): number => {
        let a = ang;
        while (a < polar[0].ang) a += Math.PI * 2;
        while (a >= polar[0].ang + Math.PI * 2) a -= Math.PI * 2;
        for (let i = 0; i < polar.length; i++) {
          const p0 = polar[i];
          const p1 = polar[(i + 1) % polar.length];
          const a0 = p0.ang;
          const a1 = i + 1 < polar.length ? p1.ang : p1.ang + Math.PI * 2;
          if (a >= a0 && a <= a1) {
            const t = (a - a0) / Math.max(0.0001, a1 - a0);
            return p0.rad + (p1.rad - p0.rad) * t;
          }
        }
        return polar[0].rad;
      };
      rbs.push({ id, cx, cz, halfRing, sampleR, maxR });
    }

    expect(rbs.length).toBeGreaterThanOrEqual(7);

    // Check every non-roundabout vertex (flags.x >= -0.5) stays outside every roundabout asphalt ring
    const intrusions: string[] = [];
    for (let i = 0; i < pos.count; i++) {
      if (flags.getX(i) < -0.5) continue; // roundabout ring vertex itself
      const vx = pos.getX(i);
      const vz = pos.getZ(i);
      for (const rb of rbs) {
        if (Math.abs(vx - rb.cx) > rb.maxR || Math.abs(vz - rb.cz) > rb.maxR) continue;
        const d = Math.hypot(vx - rb.cx, vz - rb.cz);
        const rMid = rb.sampleR(Math.atan2(vz - rb.cz, vx - rb.cx));
        const rIn = Math.max(1.2, rMid - rb.halfRing);
        const rOut = rMid + rb.halfRing;
        if (d > rIn + 0.25 && d < rOut - 0.15) {
          intrusions.push(
            `${rb.id} v[${i}](${vx.toFixed(1)},${vz.toFixed(1)}) d=${d.toFixed(2)} inside [${rIn.toFixed(1)},${rOut.toFixed(1)}]`
          );
        }
      }
    }
    expect(intrusions, `Approach vertices intruding into roundabout rings: ${intrusions.slice(0, 10).join('; ')}`).toEqual([]);
  });
});

describe('Road surfaces of Mikołów', () => {
  const map = createMapById('mikolow');
  const group = buildVectorRoads(map);
  const roads = (group.getObjectByName('vectorRoads') as THREE.Mesh).geometry;
  const ends = (edge: (typeof map.graph.edges)[number]) => ({ a: map.graph.getNode(edge.from)!, b: map.graph.getNode(edge.to)! });

  /** Distance of a spot from the middle line of a road, or infinity past its ends. */
  function distanceTo(edge: (typeof map.graph.edges)[number], x: number, z: number): number {
    const { a, b } = ends(edge);
    const [dx, dz] = [b.x - a.x, b.z - a.z];
    const t = ((x - a.x) * dx + (z - a.z) * dz) / (dx * dx + dz * dz);
    return t < 0 || t > 1 ? Infinity : Math.hypot(a.x + dx * t - x, a.z + dz * t - z);
  }

  /** The line mode of the asphalt closest to the middle of a road. */
  function linesOf(edge: (typeof map.graph.edges)[number]): number {
    const { a, b } = ends(edge);
    const [x, z] = [(a.x + b.x) / 2, (a.z + b.z) / 2];
    const pos = roads.getAttribute('position');
    const data = roads.getAttribute('aRoadData');
    let best = Infinity;
    let mode = NaN;
    for (let i = 0; i < pos.count; i++) {
      const away = Math.hypot(pos.getX(i) - x, pos.getZ(i) - z);
      if (away < best && Math.abs(data.getX(i)) <= edge.width / 2) {
        best = away;
        mode = roads.getAttribute('aRoadFlags').getX(i);
      }
    }
    return mode;
  }
  const longest = (name: string) => map.graph.edges.filter((edge) => edge.name === name).sort((p, q) => q.length - p.length)[0];

  it('have no painted lines in the old residential streets and two lanes on the main roads', () => {
    for (const name of ['ul. Stolarska', 'ul. Henryka Dąbrowskiego', 'ul. Stefana Okrzei', 'ul. Krótka', 'ul. Kwietna']) {
      expect(linesOf(longest(name)), name).toBe(-2);
    }
    for (const name of ['ul. Beskidzka', 'ul. Cieszyńska']) expect(linesOf(longest(name)), name).toBe(3);
  });

  it('have no pavement on the asphalt of the seven streets that were modelled after Street View', () => {
    const modelled = map.graph.edges.filter((edge) => /Stolarska|Dąbrowskiego|Okrzei|Krótka|Beskidzka|Cieszyńska|Kwietna/.test(edge.name ?? '') && !edge.isShortcut && !edge.isRoundabout);
    expect(new Set(modelled.map((edge) => edge.name)).size).toBe(7);
    const covered: Record<string, number> = {};
    for (const name of ['vectorRoads', 'intersectionFillets']) {
      const geometry = (group.getObjectByName(name) as THREE.Mesh).geometry;
      const pos = geometry.getAttribute('position');
      const data = geometry.getAttribute('aRoadData');
      const index = geometry.index!.array;
      for (let i = 0; i < index.length; i += 3) {
        const corners = [index[i], index[i + 1], index[i + 2]];
        const isAsphalt = data && Math.abs(corners.reduce((sum, k) => sum + data.getX(k), 0) / 3) < data.getW(corners[0]) / 2 + 0.05;
        if (isAsphalt) continue;
        const [p, q, r] = corners.map((k) => [pos.getX(k), pos.getZ(k)]);
        const [x, z] = [(p[0] + q[0] + r[0]) / 3, (p[1] + q[1] + r[1]) / 3];
        const street = modelled.find((edge) => distanceTo(edge, x, z) < edge.width / 2 - 0.35);
        if (!street) continue;
        const area = Math.abs((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])) / 2;
        covered[street.name!] = (covered[street.name!] ?? 0) + area;
      }
    }
    for (const [name, area] of Object.entries(covered)) expect(area, `square metres on ${name}`).toBeLessThan(3);
  });

  it('pass under the railway on ul. Cieszyńska', () => {
    const rails = (group.getObjectByName('railLines') as THREE.Mesh).geometry.getAttribute('position');
    let crossings = 0;
    for (let i = 0; i < rails.count; i++) {
      const [x, y, z] = [rails.getX(i), rails.getY(i), rails.getZ(i)];
      if (!map.graph.edges.some((edge) => edge.name === 'ul. Cieszyńska' && distanceTo(edge, x, z) < edge.width / 2)) continue;
      crossings++;
      expect(y - map.heightMap.sample(x, z), `height of the rails at ${x.toFixed(0)}, ${z.toFixed(0)}`).toBeGreaterThan(5);
    }
    expect(crossings).toBeGreaterThan(10);
  });
});
