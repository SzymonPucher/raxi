import * as THREE from 'three';
import { PhysicsWorld } from '../physics/PhysicsWorld';
import { CG } from '../physics/collisionGroups';
import { paintedModel } from './garageModels';
import { GarageDef, MapDefinition } from './mapData';
import { markPaved } from './PavedGround';

/** Plaster colours, one after another, so that no two garages of a town look the same. */
const WALL_COLORS = [0xf3e7cc, 0xc9563f, 0x6fa3a0, 0xd9dde0];

/** The buildings at both sides of the bay: inner and outer edge, half depth and height. */
const WING = { inner: 4.5, outer: 7.57, halfDepth: 6.07, top: 5.6 };
/** Walls continue this far below the ground, as in the model. */
const SUNK = 1.8;
/** Where the concrete in front of the garage ends. */
const APRON_END = 10.5;
const FLOOR_LIFT = 0.05;
const LINES_LIFT = 0.07;
const INSIDE_RANGE = 220;

/**
 * Raxi garages: a workshop to drive into from the front and out at the back. The building stands
 * level, while its floor, the concrete around it and the way to the street follow the terrain, which
 * is what the taxi drives on.
 */
export function buildGarages(
  garages: GarageDef[],
  map: MapDefinition,
  physics: PhysicsWorld
): THREE.Group {
  const group = new THREE.Group();
  group.name = 'Garages';
  const solid = new THREE.MeshLambertMaterial({ vertexColors: true });
  const lamplit = new THREE.MeshBasicMaterial({ vertexColors: true });
  const ground = new THREE.MeshLambertMaterial({
    vertexColors: true,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });
  const paint = ground.clone();
  paint.polygonOffsetFactor = paint.polygonOffsetUnits = -4;

  garages.forEach((g, index) => {
    const baseY = map.heightMap.sample(g.x, g.z);
    const cos = Math.cos(g.yaw);
    const sin = Math.sin(g.yaw);
    const toWorld = (x: number, z: number): [number, number] => [
      g.x + x * cos + z * sin,
      g.z - x * sin + z * cos,
    ];

    const root = new THREE.Group();
    root.position.set(g.x, baseY, g.z);
    root.rotation.y = g.yaw;
    group.add(root);
    const add = (geometry: THREE.BufferGeometry | null, material: THREE.Material, name = ''): void => {
      if (!geometry) return;
      const mesh = new THREE.Mesh(geometry, material);
      mesh.name = name;
      mesh.castShadow = material === solid;
      mesh.receiveShadow = material !== lamplit;
      root.add(material === ground ? markPaved(mesh) : mesh);
    };
    const drape = (geometry: THREE.BufferGeometry, lift: number): THREE.BufferGeometry => {
      const out = geometry.clone();
      const pos = out.getAttribute('position');
      for (let i = 0; i < pos.count; i++) {
        const [x, z] = toWorld(pos.getX(i), pos.getZ(i));
        pos.setY(i, map.heightMap.sample(x, z) - baseY + lift);
      }
      out.computeVertexNormals();
      out.computeBoundingSphere();
      return out;
    };

    add(paintedModel('Garage', WALL_COLORS[index % WALL_COLORS.length]), solid, 'Garage');
    add(paintedModel('GarageInside'), lamplit, 'GarageInside');
    add(paintedModel('GarageGlow'), lamplit);
    add(paintedModel('NameGarage'), lamplit, 'NameGarage');
    add(paintedModel('NameTaniArmani'), lamplit, 'NameTaniArmani');
    const floor = paintedModel('GarageFloor');
    const lines = paintedModel('GarageLines');
    if (floor) add(drape(floor, FLOOR_LIFT), ground);
    if (lines) add(drape(lines, LINES_LIFT), paint);
    // The scenery of Czernica has its own paved ways to the garages
    if (floor && map.id !== 'czernica') {
      const end = distanceToStreet(map, toWorld);
      if (end) add(drape(driveway(APRON_END, end), FLOOR_LIFT), ground);
    }

    const height = WING.top + SUNK;
    const halfWidth = (WING.outer - WING.inner) / 2;
    for (const side of [-1, 1]) {
      const [x, z] = toWorld((side * (WING.inner + WING.outer)) / 2, 0);
      physics.createStaticBox(
        x,
        baseY + height / 2 - SUNK,
        z,
        halfWidth,
        height / 2,
        WING.halfDepth,
        { kind: 'building' },
        CG.STATIC_WORLD,
        g.yaw
      );
    }
  });

  setGarageName(group, false);
  return group;
}

/** Which name stands over the entrances of every garage below `root`: TANI ARMANI or GARAGE. */
export function setGarageName(root: THREE.Object3D, taniArmani: boolean): void {
  root.traverse((part) => {
    if (part.name === 'NameGarage') part.visible = !taniArmani;
    if (part.name === 'NameTaniArmani') part.visible = taniArmani;
  });
}

/** Leaves out what is too far away to be seen: whole garages, and sooner what is inside them. */
export function updateGarageVisibility(
  garages: THREE.Group,
  x: number,
  z: number,
  drawDistance: number,
  shadowRange: number
): void {
  for (const garage of garages.children) {
    const away = Math.hypot(garage.position.x - x, garage.position.z - z);
    garage.visible = away < drawDistance + 20;
    for (const part of garage.children) {
      if (part.name === 'GarageInside') part.visible = away < INSIDE_RANGE;
      if (part.name === 'Garage') part.castShadow = away < shadowRange + 20;
    }
  }
}

/** How far straight ahead of the garage the nearest street begins, or null if there is none. */
function distanceToStreet(
  map: MapDefinition,
  toWorld: (x: number, z: number) => [number, number]
): number | null {
  for (let ahead = APRON_END; ahead < 26; ahead += 0.5) {
    const [x, z] = toWorld(0, ahead);
    for (const edge of map.graph.edges) {
      const a = map.graph.nodes.get(edge.from);
      const b = map.graph.nodes.get(edge.to);
      if (!a || !b) continue;
      const dx = b.x - a.x;
      const dz = b.z - a.z;
      const t = ((x - a.x) * dx + (z - a.z) * dz) / (dx * dx + dz * dz || 1);
      const near = Math.min(1, Math.max(0, t));
      if (Math.hypot(a.x + dx * near - x, a.z + dz * near - z) < edge.width / 2) return ahead;
    }
  }
  return null;
}

/** Concrete slabs from the garage to the street, a little wider at the street. */
function driveway(from: number, to: number): THREE.BufferGeometry {
  const length = to - from;
  if (length < 0.5) return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([], 3));
  const rows = Math.max(1, Math.round(length / 1.5));
  const shades = [0xa6a49d, 0x9e9c95, 0xadaba4].map((hex) => new THREE.Color(hex));
  const position: number[] = [];
  const color: number[] = [];
  const index: number[] = [];
  const halfAt = (t: number): number => 4.4 + 1.8 * t * t;
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < 4; i++) {
      const base = position.length / 3;
      const shade = shades[((i * 5 + j * 3) % 7) % 3];
      for (const [du, dv] of [[0, 1], [1, 1], [1, 0], [0, 0]]) {
        const t = (j + dv) / rows;
        position.push(((i + du) / 2 - 1) * halfAt(t), 0, from + length * t);
        color.push(shade.r, shade.g, shade.b);
      }
      index.push(base, base + 1, base + 2, base, base + 2, base + 3);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  geometry.setIndex(index);
  return geometry;
}
