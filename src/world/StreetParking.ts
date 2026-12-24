import * as THREE from 'three';
import { BayRowDef, MapDefinition } from './mapData';
import { markPaved } from './PavedGround';

type Point = [number, number];

const ASPHALT = 0x575d64;
const PAVING = 0xd0d2d5;
const PAVING_JOINT = 0xb2b5b9;
const KERB = 0xdfe2e4;
const LINE = 0xf1f4f4;
const DISABLED_BLUE = 0x2563b0;
const POST = 0x8c9299;

const LINE_WIDTH = 0.16;
const KERB_WIDTH = 0.18;
const KERB_HEIGHT = 0.13;

/** Outline of a bay row's asphalt (front edge first), in world (x, z). */
export function bayRowOutline(row: BayRowDef): Point[] {
  const f = bayRowFrame(row);
  return [f.at(0, 0), f.at(f.length, 0), f.at(f.length, row.depth), f.at(0, row.depth)];
}

/** Local frame of a bay row: u runs along the street from bay 0, v runs away from the street. */
export function bayRowFrame(row: BayRowDef) {
  const length = row.bayWidths.reduce((sum, w) => sum + w, 0);
  const at = (u: number, v: number): Point => [
    row.origin[0] + row.along[0] * u + row.inward[0] * v,
    row.origin[1] + row.along[1] * u + row.inward[1] * v,
  ];
  return { length, at };
}

/**
 * Rows of parking bays that open straight onto a street: asphalt bays with painted dividers, a
 * raised kerb round the three closed sides, paving behind them and a parking sign.
 * Purely visual (one mesh for the ground, one for kerbs and signs), like the other car parks.
 * Rows that are part of a modelled street (`isRepaved`) are left out.
 */
export function buildStreetParking(map: MapDefinition, isRepaved?: (x: number, z: number) => boolean): THREE.Group | null {
  const rows = map.landmarks
    .flatMap((lm) => lm.bayRows ?? [])
    .filter((row) => {
      const { length, at } = bayRowFrame(row);
      return !isRepaved?.(...at(length / 2, row.depth / 2));
    });
  if (rows.length === 0) return null;

  const hm = map.heightMap;
  const group = new THREE.Group();
  group.name = 'streetParking';
  const flat = new MeshBuffer();
  const solid = new MeshBuffer();

  for (const row of rows) {
    const { length, at } = bayRowFrame(row);
    const lineY = 0.1;

    /** Ground-hugging quad between two (u, v) corners, split so that it follows the slope. */
    const patch = (u0: number, v0: number, u1: number, v1: number, color: number, lift: number) => {
      const nu = Math.max(1, Math.ceil(Math.abs(u1 - u0) / 2));
      const nv = Math.max(1, Math.ceil(Math.abs(v1 - v0) / 2));
      for (let i = 0; i < nu; i++) {
        for (let j = 0; j < nv; j++) {
          const ua = u0 + ((u1 - u0) * i) / nu;
          const ub = u0 + ((u1 - u0) * (i + 1)) / nu;
          const va = v0 + ((v1 - v0) * j) / nv;
          const vb = v0 + ((v1 - v0) * (j + 1)) / nv;
          const corners = [at(ua, va), at(ub, va), at(ub, vb), at(ua, vb)].map(
            ([x, z]) => new THREE.Vector3(x, hm.sample(x, z) + lift, z)
          );
          flat.quad(corners, color);
        }
      }
    };

    /** Box standing on the ground, sides parallel to the row. */
    const box = (
      u0: number, v0: number, u1: number, v1: number, y0: number, y1: number, color: number
    ) => {
      const c = [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)];
      const low = c.map(([x, z]) => new THREE.Vector3(x, hm.sample(x, z) + y0, z));
      const high = c.map(([x, z]) => new THREE.Vector3(x, hm.sample(x, z) + y1, z));
      solid.quad(high, color);
      for (let i = 0; i < 4; i++) {
        const j = (i + 1) % 4;
        solid.quad([low[i], low[j], high[j], high[i]], color);
      }
    };
    const kerb = (u0: number, v0: number, u1: number, v1: number) => {
      const steps = Math.max(1, Math.ceil(Math.max(u1 - u0, v1 - v0) / 2));
      const alongU = u1 - u0 > v1 - v0;
      for (let i = 0; i < steps; i++) {
        const a = i / steps;
        const b = (i + 1) / steps;
        if (alongU) box(u0 + (u1 - u0) * a, v0, u0 + (u1 - u0) * b, v1, -0.1, KERB_HEIGHT, KERB);
        else box(u0, v0 + (v1 - v0) * a, u1, v0 + (v1 - v0) * b, -0.1, KERB_HEIGHT, KERB);
      }
    };

    // Paving: a strip at each end that joins the street's pavement to the path behind the bays
    const { side, behind } = row.paving;
    const back = row.depth + KERB_WIDTH;
    patch(-side, 0, 0, back, PAVING, 0.075);
    patch(length, 0, length + side, back, PAVING, 0.075);
    const slabs = Math.round(length + side * 2);
    for (let i = 0; i < slabs; i++) {
      const slab = (length + side * 2) / slabs;
      const u = -side + slab * i;
      const far = back + behind[0] + ((behind[1] - behind[0]) * (i + 0.5)) / slabs;
      patch(u, back, u + slab, far, PAVING, 0.075);
      patch(u - 0.02, back, u + 0.02, far, PAVING_JOINT, 0.085);
    }

    // Asphalt, a flush kerb line where the bays meet the street, and the painted lines
    patch(0, 0, length, row.depth, ASPHALT, 0.075);
    let u = 0;
    row.bayWidths.forEach((width, i) => {
      if (row.disabledBays?.includes(i)) {
        patch(u, 0.25, u + width, row.depth, DISABLED_BLUE, 0.085);
        wheelchairSymbol(patch, u + width / 2, row.depth * 0.5, lineY);
      }
      if (i > 0) patch(u - LINE_WIDTH / 2, 0.25, u + LINE_WIDTH / 2, row.depth, LINE, lineY);
      u += width;
    });
    patch(0, 0.25, LINE_WIDTH, row.depth, LINE, lineY);
    patch(length - LINE_WIDTH, 0.25, length, row.depth, LINE, lineY);

    kerb(-KERB_WIDTH, 0.2, 0, back);
    kerb(length, 0.2, length + KERB_WIDTH, back);
    kerb(0, row.depth, length, back);

    // Blue "P" sign on the paving at the first bay's end, facing the street
    const su = -side * 0.55;
    const sv = row.depth * 0.75;
    box(su - 0.04, sv, su + 0.04, sv + 0.08, 0, 2.95, POST);
    box(su - 0.36, sv - 0.05, su + 0.36, sv, 2.2, 2.92, DISABLED_BLUE);
    // Seen from the street, +u is to the viewer's left
    const letter = (l: number, b: number, r: number, t: number) =>
      box(su - r, sv - 0.07, su - l, sv - 0.05, 2.2 + b, 2.2 + t, LINE);
    letter(-0.17, 0.1, -0.07, 0.62);
    letter(-0.07, 0.53, 0.14, 0.62);
    letter(-0.07, 0.29, 0.14, 0.38);
    letter(0.08, 0.29, 0.18, 0.62);
  }

  const ground = flat.toMesh(true);
  const raised = solid.toMesh(false);
  raised.castShadow = true;
  group.add(markPaved(ground), raised);
  return group;
}

/** Simplified wheelchair symbol, read from the street. */
function wheelchairSymbol(
  patch: (u0: number, v0: number, u1: number, v1: number, color: number, lift: number) => void,
  u: number,
  v: number,
  lift: number
): void {
  // Rows from the front (near the street) to the back; x to the reader's right is -u
  const rows = ['.XXXX..', 'X....X.', 'X....XX', 'X..XXX.', '.X.X...', '...XXX.', '...X...', '...X...', '...XX..', '...XX..'];
  const cell = 0.2;
  rows.forEach((line, r) => {
    [...line].forEach((ch, c) => {
      if (ch !== 'X') return;
      const cu = u - (c - 3) * cell;
      const cv = v + (r - 5) * cell;
      patch(cu - cell / 2, cv, cu + cell / 2, cv + cell, LINE, lift);
    });
  });
}

/** Collects coloured quads for one mesh. */
class MeshBuffer {
  private readonly positions: number[] = [];
  private readonly colors: number[] = [];

  quad(corners: THREE.Vector3[], color: number): void {
    const c = new THREE.Color(color);
    // Wind level quads so that they face up, whichever way their corners run
    const [a, b, d] = corners;
    const facesDown = (b.z - a.z) * (d.x - a.x) - (b.x - a.x) * (d.z - a.z) < 0;
    for (const i of facesDown ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3]) {
      this.positions.push(corners[i].x, corners[i].y, corners[i].z);
      this.colors.push(c.r, c.g, c.b);
    }
  }

  toMesh(onGround: boolean): THREE.Mesh {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(this.positions, 3));
    geo.setAttribute('color', new THREE.Float32BufferAttribute(this.colors, 3));
    geo.computeVertexNormals();
    const mesh = new THREE.Mesh(
      geo,
      new THREE.MeshLambertMaterial({
        vertexColors: true,
        side: onGround ? THREE.FrontSide : THREE.DoubleSide,
        // In front of the street's own pavement, which runs underneath the bays
        polygonOffset: onGround,
        polygonOffsetFactor: onGround ? -4 : 0,
        polygonOffsetUnits: onGround ? -4 : 0,
      })
    );
    mesh.receiveShadow = true;
    return mesh;
  }
}
