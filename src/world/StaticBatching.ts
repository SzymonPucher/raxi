import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

/**
 * Render-side spatial partitioning for large static world geometry.
 *
 * The terrain, vector-road and prop meshes are built as a handful of map-wide meshes
 * (one terrain mesh, one road mesh, one InstancedMesh for every tree on the map, …).
 * That keeps draw calls low but defeats frustum culling: a mesh whose bounding sphere
 * spans the whole 2–4 km map is always "in view", so every one of its triangles is
 * vertex-shaded and clipped every frame, and map-wide instanced crowns are even drawn
 * into the shadow map in full.
 *
 * These helpers split such meshes into square tiles (exactly the same triangles,
 * attributes and materials — just regrouped), so three.js' per-object frustum culling
 * (camera and shadow camera) and front-to-back sorting can do their job.
 */

export interface TileOptions {
  /** Tile edge length in world units (metres). */
  tileSize: number;
  /** Only meshes whose bounding-sphere radius exceeds this are tiled. */
  minRadius: number;
  /** Only meshes with at least this many triangles are tiled. */
  minTriangles: number;
}

const DEFAULT_TILE_OPTIONS: TileOptions = {
  tileSize: 800,
  minRadius: 300,
  minTriangles: 1000,
};

const EMPTY_GEOMETRY_KEY = '__raxiTiledEmpty';

function triangleCount(geo: THREE.BufferGeometry): number {
  const pos = geo.attributes.position;
  if (!pos) return 0;
  return geo.index ? geo.index.count / 3 : pos.count / 3;
}

/**
 * Splits an (indexed or non-indexed) geometry into per-tile geometries keyed by the
 * XZ-centroid of each triangle. Every attribute is copied generically (custom shader
 * attributes included), so the visual output is identical.
 */
export function splitGeometryIntoTiles(
  geo: THREE.BufferGeometry,
  tileSize: number
): THREE.BufferGeometry[] {
  const pos = geo.attributes.position as THREE.BufferAttribute;
  const index = geo.index;
  const triCount = triangleCount(geo);
  const vIdx = (t: number, k: number): number => (index ? index.getX(t * 3 + k) : t * 3 + k);

  // 1. Bucket triangles by the tile containing their centroid
  const buckets = new Map<string, number[]>();
  for (let t = 0; t < triCount; t++) {
    const a = vIdx(t, 0);
    const b = vIdx(t, 1);
    const c = vIdx(t, 2);
    const cx = (pos.getX(a) + pos.getX(b) + pos.getX(c)) / 3;
    const cz = (pos.getZ(a) + pos.getZ(b) + pos.getZ(c)) / 3;
    const key = `${Math.floor(cx / tileSize)}_${Math.floor(cz / tileSize)}`;
    let list = buckets.get(key);
    if (!list) {
      list = [];
      buckets.set(key, list);
    }
    list.push(t);
  }

  // 2. Build a compact indexed geometry per tile
  const attrNames = Object.keys(geo.attributes);
  const vertexCount = pos.count;
  const remap = new Int32Array(vertexCount).fill(-1);
  const out: THREE.BufferGeometry[] = [];

  for (const tris of buckets.values()) {
    const used: number[] = [];
    const newIndex = new Uint32Array(tris.length * 3);
    for (let i = 0; i < tris.length; i++) {
      for (let k = 0; k < 3; k++) {
        const v = vIdx(tris[i], k);
        let r = remap[v];
        if (r < 0) {
          r = used.length;
          remap[v] = r;
          used.push(v);
        }
        newIndex[i * 3 + k] = r;
      }
    }

    const tileGeo = new THREE.BufferGeometry();
    for (const name of attrNames) {
      const src = geo.attributes[name] as THREE.BufferAttribute;
      const itemSize = src.itemSize;
      const srcArr = src.array as THREE.TypedArray;
      const ArrayCtor = srcArr.constructor as new (n: number) => THREE.TypedArray;
      const dst = new ArrayCtor(used.length * itemSize);
      for (let i = 0; i < used.length; i++) {
        const so = used[i] * itemSize;
        const d = i * itemSize;
        for (let s = 0; s < itemSize; s++) dst[d + s] = srcArr[so + s];
      }
      tileGeo.setAttribute(name, new THREE.BufferAttribute(dst, itemSize, src.normalized));
    }
    tileGeo.setIndex(
      new THREE.BufferAttribute(
        used.length > 65535 ? newIndex : new Uint16Array(newIndex),
        1
      )
    );
    tileGeo.computeBoundingSphere();
    tileGeo.computeBoundingBox();
    out.push(tileGeo);

    for (let i = 0; i < used.length; i++) remap[used[i]] = -1;
  }

  return out;
}

/**
 * Walks `root` and tiles every large, static, single-material mesh in place.
 *
 * The original Mesh object is kept in the scene graph (so any code holding a reference to it
 * can still toggle `.visible`, and `disposeObject3D` still reaches its tiles), but its geometry
 * is swapped for an empty one and the tiles are attached as children with identity transforms.
 */
export function tileLargeStaticMeshes(root: THREE.Object3D, options: Partial<TileOptions> = {}): number {
  const opts = { ...DEFAULT_TILE_OPTIONS, ...options };
  const candidates: THREE.Mesh[] = [];

  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh || (mesh as unknown as THREE.InstancedMesh).isInstancedMesh) return;
    if ((mesh as unknown as THREE.SkinnedMesh).isSkinnedMesh) return;
    if (Array.isArray(mesh.material)) return;
    const geo = mesh.geometry;
    if (!geo || geo.userData[EMPTY_GEOMETRY_KEY]) return;
    if (geo.groups.length > 1 || Object.keys(geo.morphAttributes).length > 0) return;
    if (!geo.attributes.position || triangleCount(geo) < opts.minTriangles) return;
    if (!geo.boundingSphere) geo.computeBoundingSphere();
    if (!geo.boundingSphere || geo.boundingSphere.radius < opts.minRadius) return;
    candidates.push(mesh);
  });

  let tiles = 0;
  for (const mesh of candidates) {
    const srcGeo = mesh.geometry;
    const parts = splitGeometryIntoTiles(srcGeo, opts.tileSize);
    if (parts.length <= 1) {
      for (const p of parts) p.dispose();
      continue;
    }
    for (const part of parts) {
      const tile = new THREE.Mesh(part, mesh.material);
      tile.castShadow = mesh.castShadow;
      tile.receiveShadow = mesh.receiveShadow;
      tile.renderOrder = mesh.renderOrder;
      tile.layers.mask = mesh.layers.mask;
      tile.customDepthMaterial = mesh.customDepthMaterial;
      tile.customDistanceMaterial = mesh.customDistanceMaterial;
      tile.frustumCulled = true;
      tile.matrixAutoUpdate = false;
      tile.updateMatrix();
      mesh.add(tile);
      tiles++;
    }
    const empty = new THREE.BufferGeometry();
    empty.userData[EMPTY_GEOMETRY_KEY] = true;
    mesh.geometry = empty;
    // The container itself draws nothing: an empty layer mask keeps it out of the render &
    // shadow lists entirely (children are still traversed and rendered on their own layers).
    mesh.layers.disableAll();
    mesh.frustumCulled = false;
    mesh.castShadow = false;
    srcGeo.dispose();
  }
  return tiles;
}

/**
 * Splits a static InstancedMesh into one InstancedMesh per `cellSize` XZ cell (by instance
 * translation), each with a proper bounding sphere and frustum culling enabled.
 */
export function splitInstancedMesh(mesh: THREE.InstancedMesh, cellSize: number): THREE.InstancedMesh[] {
  const buckets = new Map<string, number[]>();
  const m = mesh.instanceMatrix.array as Float32Array;
  for (let i = 0; i < mesh.count; i++) {
    const x = m[i * 16 + 12];
    const z = m[i * 16 + 14];
    const key = `${Math.floor(x / cellSize)}_${Math.floor(z / cellSize)}`;
    let list = buckets.get(key);
    if (!list) {
      list = [];
      buckets.set(key, list);
    }
    list.push(i);
  }

  const out: THREE.InstancedMesh[] = [];
  const mat4 = new THREE.Matrix4();
  const color = new THREE.Color();
  for (const ids of buckets.values()) {
    const cell = new THREE.InstancedMesh(mesh.geometry, mesh.material, ids.length);
    for (let i = 0; i < ids.length; i++) {
      mesh.getMatrixAt(ids[i], mat4);
      cell.setMatrixAt(i, mat4);
      if (mesh.instanceColor) {
        mesh.getColorAt(ids[i], color);
        cell.setColorAt(i, color);
      }
    }
    cell.instanceMatrix.needsUpdate = true;
    if (cell.instanceColor) cell.instanceColor.needsUpdate = true;
    cell.castShadow = mesh.castShadow;
    cell.receiveShadow = mesh.receiveShadow;
    cell.renderOrder = mesh.renderOrder;
    cell.frustumCulled = true;
    cell.computeBoundingSphere();
    cell.computeBoundingBox();
    out.push(cell);
  }
  return out;
}

/**
 * Replaces every map-wide static InstancedMesh under `root` with per-cell InstancedMeshes.
 * Only meshes whose instances span more than one cell are touched.
 */
export function tileStaticInstancedMeshes(root: THREE.Object3D, cellSize = 500): THREE.InstancedMesh[] {
  const candidates: THREE.InstancedMesh[] = [];
  root.traverse((obj) => {
    const inst = obj as THREE.InstancedMesh;
    if (inst.isInstancedMesh && inst.count > 1 && inst.parent) candidates.push(inst);
  });

  const cells: THREE.InstancedMesh[] = [];
  for (const inst of candidates) {
    const parts = splitInstancedMesh(inst, cellSize);
    if (parts.length <= 1) {
      for (const p of parts) p.dispose();
      continue;
    }
    const parent = inst.parent!;
    const group = new THREE.Group();
    group.name = inst.name;
    group.position.copy(inst.position);
    group.quaternion.copy(inst.quaternion);
    group.scale.copy(inst.scale);
    for (const p of parts) group.add(p);
    const idx = parent.children.indexOf(inst);
    parent.children[idx] = group;
    group.parent = parent;
    inst.parent = null;
    // Geometry & material are shared with the cells, so only the old instance buffers go.
    inst.dispose();
    cells.push(...parts);
  }
  return cells;
}

export interface DistanceCulledObject {
  object: THREE.Object3D;
  x: number;
  y: number;
  z: number;
  radius: number;
}

/** World-space XZ bounding circles for objects that should follow chunk draw-distance culling. */
export function makeDistanceCulled(objects: THREE.Object3D[]): DistanceCulledObject[] {
  const out: DistanceCulledObject[] = [];
  const sphere = new THREE.Sphere();
  for (const o of objects) {
    const inst = o as THREE.InstancedMesh;
    const mesh = o as THREE.Mesh;
    o.updateWorldMatrix(true, false);
    if (inst.isInstancedMesh) {
      if (!inst.boundingSphere) inst.computeBoundingSphere();
      sphere.copy(inst.boundingSphere!);
    } else if (mesh.isMesh) {
      if (!mesh.geometry.boundingSphere) mesh.geometry.computeBoundingSphere();
      sphere.copy(mesh.geometry.boundingSphere!);
    } else {
      continue;
    }
    sphere.applyMatrix4(o.matrixWorld);
    out.push({ object: o, x: sphere.center.x, y: sphere.center.y, z: sphere.center.z, radius: sphere.radius });
  }
  return out;
}

/**
 * Hides objects whose bounding circle lies entirely beyond `maxDist` from the viewer — the same
 * draw-distance policy the building chunks already use (everything there is fully fogged).
 */
export function updateDistanceCulling(items: DistanceCulledObject[], x: number, z: number, maxDist: number): void {
  for (let i = 0; i < items.length; i++) {
    const it = items[i];
    const dx = it.x - x;
    const dz = it.z - z;
    const lim = maxDist + it.radius;
    it.object.visible = dx * dx + dz * dz <= lim * lim;
  }
}

/**
 * Merges the direct Mesh children of `group` that share a material (and shadow flags) into a
 * single Mesh per material. Intended for rigid multi-part models (the taxi body, wheels,
 * waiting-passenger figures) built from dozens of tiny primitives, each of which would
 * otherwise cost its own draw call (and shadow-map draw call) every frame.
 *
 * Meshes in `keep`, meshes with children, mirrored (negative-scale) meshes and meshes whose
 * geometry layout doesn't match the rest of their bucket are left untouched.
 */
export function mergeStaticChildMeshes(group: THREE.Object3D, keep: Iterable<THREE.Object3D> = []): number {
  const keepSet = new Set(keep);
  const buckets = new Map<string, THREE.Mesh[]>();
  for (const child of group.children) {
    const mesh = child as THREE.Mesh;
    if (!mesh.isMesh || keepSet.has(mesh) || mesh.children.length > 0) continue;
    if ((mesh as unknown as THREE.InstancedMesh).isInstancedMesh || Array.isArray(mesh.material)) continue;
    // (Geometry groups are ignored by three.js for single-material meshes, so they don't matter.)
    if (!mesh.visible) continue;
    if (Object.keys(mesh.geometry.morphAttributes).length > 0) continue;
    mesh.updateMatrix();
    if (mesh.matrix.determinant() <= 0) continue;
    const attrs = Object.keys(mesh.geometry.attributes).sort().join(',');
    const key = `${mesh.material.uuid}|${mesh.castShadow}|${mesh.receiveShadow}|${mesh.renderOrder}|${attrs}`;
    let list = buckets.get(key);
    if (!list) {
      list = [];
      buckets.set(key, list);
    }
    list.push(mesh);
  }

  let removed = 0;
  for (const list of buckets.values()) {
    if (list.length < 2) continue;
    const geos: THREE.BufferGeometry[] = [];
    for (const m of list) {
      // Normalise to non-indexed so primitives with and without indices merge together.
      const g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone();
      g.applyMatrix4(m.matrix);
      geos.push(g);
    }
    const merged = mergeGeometries(geos, false);
    for (const g of geos) g.dispose();
    if (!merged) continue;
    merged.computeBoundingSphere();
    const first = list[0];
    const out = new THREE.Mesh(merged, first.material);
    out.castShadow = first.castShadow;
    out.receiveShadow = first.receiveShadow;
    out.renderOrder = first.renderOrder;
    out.name = first.name;
    const idx = group.children.indexOf(first);
    for (const m of list) group.remove(m);
    group.add(out);
    // Keep roughly the original child order (matters only for equal-depth transparent sorting).
    group.children.splice(group.children.indexOf(out), 1);
    group.children.splice(Math.min(idx, group.children.length), 0, out);
    removed += list.length - 1;
  }
  return removed;
}
