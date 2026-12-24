import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { PartField, PartRule } from '../src/world/town/PartField';
import { Sight } from '../src/world/town/Sight';
import { TownMaterials } from '../src/world/town/townMaterials';

const material = new THREE.MeshBasicMaterial();
const materials = { solid: material, part: material, cutout: material, cutoutDepth: material, sign: material, crown: { solid: material, cutout: material } } as unknown as TownMaterials;
const kit = new Map(['post', 'post_far', 'post_shade'].map((name) => [name, { solid: new THREE.BoxGeometry(0.4, 2, 0.4).translate(0, 1, 0) }]));
const DRAW_DISTANCE = 620;

/** Copies of one part at the given spots, all with their front towards +z. */
function fieldOf(rule: PartRule, spots: Array<[x: number, z: number]>): { look: (heading: number, x?: number, z?: number) => { drawn: Record<string, string[]>; casting: string[] } } {
  const field = new PartField(materials);
  const matrices = new Float32Array(spots.length * 16);
  spots.forEach(([x, z], i) => new THREE.Matrix4().makeTranslation(x, 0, z).toArray(matrices, i * 16));
  field.add('post', kit, { matrices, tints: new Uint8Array(spots.length * 3).fill(255) }, rule);
  const camera = new THREE.PerspectiveCamera(65, 16 / 9, 0.1, 900);
  const sun = new THREE.DirectionalLight();
  sun.castShadow = true;
  sun.shadow.camera.right = 120;
  const sight = new Sight();
  const places = (mesh: THREE.InstancedMesh, count: number): string[] =>
    Array.from({ length: count }, (_, i) => `${mesh.instanceMatrix.array[i * 16 + 12]},${mesh.instanceMatrix.array[i * 16 + 14]}`).sort();
  return {
    /** What is drawn when the camera stands at (x, z) and looks along `heading` degrees, 0 = towards -z. */
    look(heading, x = 0, z = 0) {
      camera.position.set(x, 2, z);
      camera.rotation.set(0, (-heading * Math.PI) / 180, 0);
      sun.target.position.set(x, 0, z);
      sun.position.set(x + 110, 185, z + 80);
      field.update(sight, sight.follow({ camera, sun }), DRAW_DISTANCE);
      const drawn: Record<string, string[]> = {};
      let casting: string[] = [];
      for (const mesh of field.group.children as THREE.InstancedMesh[]) {
        if (mesh.castShadow) {
          expect(mesh.count).toBe(0);
          mesh.onBeforeShadow(null!, null!, null!, null!, null!, null!, null!);
          casting = places(mesh, mesh.visible ? mesh.count : 0);
          mesh.onAfterShadow(null!, null!, null!, null!, null!, null!, null!);
          expect(mesh.count).toBe(0);
        } else drawn[mesh.name] = places(mesh, mesh.visible ? mesh.count : 0);
      }
      return { drawn, casting };
    },
  };
}

describe('Repeated parts of a town', () => {
  it('draws the copies in view, each with the model for its distance', () => {
    const field = fieldOf({ range: 60, simpler: [{ part: 'post_far', range: 200 }] }, [[0, -30], [0, -59], [0, -61], [0, -190], [0, -210], [0, 30], [80, 0]]);
    expect(field.look(0).drawn).toEqual({ post: ['0,-30', '0,-59'], post_far: ['0,-190', '0,-61'] });
    expect(field.look(180).drawn).toEqual({ post: ['0,30'], post_far: [] });
    expect(field.look(0, 0, -100).drawn.post).toEqual([]);
  });

  it('keeps what lies just outside the view until it looks again', () => {
    const field = fieldOf({ range: 200 }, [[0, -100]]);
    for (let heading = -45; heading <= 45; heading += 1) expect(field.look(heading).drawn.post, `${heading} degrees`).toHaveLength(1);
  });

  it('lets a copy outside the view cast its shadow into it', () => {
    // The sun is in the south-east, so shadows fall to the north-west.
    const field = fieldOf({ range: 200, shadow: { range: 200, part: 'post_shade' } }, [[0, -20], [0, 6.5], [0, 60], [0, -160]]);
    const { drawn, casting } = field.look(0);
    expect(drawn.post).toEqual(['0,-160', '0,-20']);
    expect(casting).toEqual(['0,-20', '0,6.5']);
  });

  it('leaves out windows that face the other way', () => {
    const field = fieldOf({ range: 200, front: true }, [[0, -40]]);
    expect(field.look(0).drawn.post).toHaveLength(1);
    expect(field.look(180, 0, -80).drawn.post).toHaveLength(0);
  });
});

describe('Shadows that fall into view', () => {
  it('reach further from a tall thing than from a low one of the same width', () => {
    const camera = new THREE.PerspectiveCamera(65, 16 / 9, 0.1, 900);
    camera.position.set(0, 2, 0);
    const sun = new THREE.DirectionalLight();
    sun.castShadow = true;
    sun.shadow.camera.right = 120;
    sun.position.set(110, 185, 80);
    const sight = new Sight();
    sight.follow({ camera, sun });
    const behind = 25;
    expect(sight.castsIntoView(0, 0, behind, 10)).toBe(true);
    expect(sight.castsIntoView(0, 0, behind, 10, 20)).toBe(true);
    expect(sight.castsIntoView(0, 0, behind, 10, 3)).toBe(false);
    expect(sight.castsIntoView(0, 0, -behind, 10, 3)).toBe(true);
  });
});
