import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { EventBus } from '../../core/EventBus';
import { Shift } from '../../gameplay/Shift';
import { numberShows } from '../../powers/numbers';
import { PowerManager } from '../../powers/PowerManager';
import { PowerSense } from '../../powers/PowerTypes';
import { ArcadeVehicle } from '../ArcadeVehicle';
import { PowerMaterialName, getPowerPiece, powerPieceNames, wornMaterials } from '../PowerModels';
import { Cape } from './Cape';
import { MOVES } from './moves';
import { Joint, Rig } from './Rig';
import { DECK_RISE, ROOF, STANDING_PARTS, TOY_SCALE, arrangeShelf } from './shelf';
import { Sway } from './Sway';

/** What the parts react to, looked at once per frame. */
export interface PartsState {
  powers: PowerManager;
  sense: PowerSense;
  shift: Shift;
  vehicle: ArcadeVehicle;
  /** Where the next stop is, seen from the driver: 0 = straight ahead, positive = to the right. Null without one. */
  stopBearing: number | null;
}

export interface Happenings {
  horn: number;
  pickup: number;
  delivery: number;
  nearMiss: number;
  crash: number;
}

/** What a movement gets to work with. */
export interface Moment extends PartsState {
  dt: number;
  time: number;
  /** Seconds since these last happened */
  since: Happenings;
  sway: Sway;
  /** From the middle of each wheel up to the body above it, in metres */
  wheelGap: readonly number[];
  counter(id: string): number;
}

/** Where on the taxi the parts are hung up. */
export interface Mounts {
  /** Leans and squats with the body; y = 0 is the road */
  body: THREE.Object3D;
  /** Steer and go up and down with the wheels, but do not spin */
  hubs: THREE.Object3D[];
  /** Spin with the wheels */
  wheels: THREE.Object3D[];
}

const SPINNING = new Set(['wheel', 'spokes']);
const HANGING = new Set(['ram', 'spring', 'axle']);
/** Pieces that several powers share. */
const BORROWED: Record<string, Array<[string, string]>> = {
  monster_raxi: [
    ['spring', 'moon_springs__spring'],
    ['axle', 'hydraulics__ram'],
  ],
  wrap_film: [['film', 'bubble_wrap__film']],
};
/** Seconds between two new pieces that pop up */
const STAGGER = 0.09;

/**
 * Bolts the parts of the owned powers onto the taxi and moves them.
 *
 * However many there are, they are drawn in at most four goes: all pieces are merged into one skinned
 * mesh per material, and every piece is stuck to a bone of its own, which hangs from the body or from a wheel.
 */
export class PowerParts {
  /** How far the load on the roof rises above it, for the camera */
  public loadHeight = 0;
  private readonly rigs = new Map<string, Rig>();
  private readonly meshes: THREE.SkinnedMesh[] = [];
  private readonly rack = new Rig('rack');
  private skeleton: THREE.Skeleton | null = null;
  private cape: Cape | null = null;
  private disguise: THREE.Material | null = null;
  private key = '';
  private time = 0;
  private readonly sway = new Sway();
  private readonly since: Happenings = { horn: 99, pickup: 99, delivery: 99, nearMiss: 99, crash: 99 };
  private readonly unsubscribe: Array<() => void>;

  constructor(
    private readonly mounts: Mounts,
    events: EventBus
  ) {
    this.mounts.body.add(this.rack.root);
    const note = (what: keyof Happenings) => () => {
      this.since[what] = 0;
    };
    this.unsubscribe = [
      events.on('vehicle:horn', note('horn')),
      events.on('fare:pickup', note('pickup')),
      events.on('fare:delivered', note('delivery')),
      events.on('style:nearMiss', note('nearMiss')),
      events.on('safety:collision', note('crash')),
    ];
  }

  dispose(): void {
    for (const off of this.unsubscribe) off();
    this.cape?.dispose();
    this.dropMeshes();
  }

  /** Mounts what is new and takes off what is gone. */
  setOwned(powers: PowerManager): void {
    const owned = powers.getOwnedList();
    const parts = [...owned.map(({ def, stacks }) => ({ id: def.id, stacks })), ...signsFor(powers).map((id) => ({ id, stacks: 1 }))];
    const key = parts.map((o) => `${o.id}:${o.stacks}`).join(' ');
    if (key === this.key) return;
    this.key = key;

    const ids = parts.map((o) => o.id);
    for (const [id, rig] of this.rigs) {
      if (ids.includes(id)) continue;
      this.takeOff(rig);
      this.rigs.delete(id);
    }
    let fresh = 0;
    for (const { id, stacks } of parts) {
      let rig = this.rigs.get(id);
      if (!rig) {
        rig = new Rig(id);
        this.rigs.set(id, rig);
        this.mounts.body.add(rig.root);
      }
      fresh += this.mount(rig, stacks, fresh);
    }
    this.hangCape(ids.includes('rush_hour_hero'));
    this.shareOutPlaces(ids);
    this.rebuild();
  }

  private hangCape(owned: boolean): void {
    if (owned && !this.cape) {
      this.cape = new Cape();
      this.mounts.body.add(this.cape.mesh);
    } else if (!owned && this.cape) {
      this.cape.dispose();
      this.cape = null;
    }
  }

  /** Adds the pieces of a power up to this many copies. Returns how many are new. */
  private mount(rig: Rig, stacks: number, before: number): number {
    if (rig.stacks >= stacks) return 0;
    let added = 0;
    const add = (label: string, pieceName: string, part: string) => {
      const standing = STANDING_PARTS.has(rig.id);
      const mounts = SPINNING.has(part) ? this.mounts.wheels : HANGING.has(part) ? this.mounts.hubs : null;
      if (mounts && !standing) {
        rig.wheels.set(
          label,
          mounts.map((mount, i) => {
            const joint = new Joint(getPowerPiece(pieceName), before * STAGGER);
            // Modelled for the right-hand side
            joint.rotation.y = this.mounts.hubs[i].position.x < 0 ? Math.PI : 0;
            mount.add(joint);
            return joint;
          })
        );
      } else {
        const piece = getPowerPiece(pieceName)!;
        const joint = new Joint(piece, (before + added) * STAGGER);
        if (part === '' && !standing) joint.centreOn(middleOf(piece.geometry.values()).add(piece.pivot));
        rig.joints.set(label, joint);
        rig.root.add(joint);
      }
      added++;
    };
    if (rig.stacks === 0 && STANDING_PARTS.has(rig.id)) {
      const foot = new Joint(getPowerPiece('rack_foot'), before * STAGGER);
      rig.joints.set('foot', foot);
      rig.root.add(foot);
    }
    for (const name of powerPieceNames()) {
      const { power, copy, part } = readName(name);
      if (power !== rig.id || copy > stacks || copy <= rig.stacks) continue;
      add(copy > 1 ? `${copy}${part && `.${part}`}` : part || 'still', name, part);
    }
    if (rig.stacks === 0) for (const [part, name] of BORROWED[rig.id] ?? []) add(part, name, part);
    rig.stacks = stacks;
    return added;
  }

  private takeOff(rig: Rig): void {
    rig.root.removeFromParent();
    for (const joint of rig.all()) joint.removeFromParent();
  }

  /** Finds a place for everything that stands on its own feet, and puts up the racks it takes. */
  private shareOutPlaces(ids: string[]): void {
    const layout = arrangeShelf(ids, (id) => STANDING_PARTS.has(id));
    let n = 0;
    for (const [id, { x, y, z }] of layout.places) {
      const rig = this.rigs.get(id)!;
      const isNew = rig.stand < 0;
      rig.place.set(x, y, z);
      if (isNew) rig.root.position.copy(rig.place);
      rig.stand = n++ % this.sway.stands.length;
    }
    this.loadHeight = layout.top - ROOF;

    const { joints, root } = this.rack;
    const used = new Set<string>();
    const put = (name: string, piece: string, place: (joint: Joint) => void) => {
      used.add(name);
      let joint = joints.get(name);
      if (!joint) {
        if (!getPowerPiece(piece)) return;
        joint = new Joint(getPowerPiece(piece));
        joints.set(name, joint);
        root.add(joint);
      }
      place(joint);
    };
    layout.carriers.forEach(({ x, y, z }, i) => {
      put(`step${i}`, 'rack_carrier', (joint) => joint.rest.set(x, y, z));
    });
    layout.decks.forEach((floor, i) => {
      const below = i === 0 ? ROOF : layout.decks[i - 1];
      put(`deck${i}`, 'rack_deck', (joint) => {
        joint.rest.set(0, below, 0.55);
        joint.tall = (floor - below) / DECK_RISE;
      });
    });
    for (const [name, joint] of joints) {
      if (used.has(name)) continue;
      joint.removeFromParent();
      joints.delete(name);
    }
  }

  private dropMeshes(): void {
    for (const mesh of this.meshes) {
      mesh.removeFromParent();
      mesh.geometry.dispose();
    }
    this.meshes.length = 0;
    this.skeleton?.dispose();
    this.skeleton = null;
  }

  private *joints(): Iterable<Joint> {
    yield* this.rack.all();
    for (const rig of this.rigs.values()) yield* rig.all();
  }

  /** Merges all pieces into one mesh per material. */
  private rebuild(): void {
    this.dropMeshes();
    const bones: Joint[] = [];
    const byMaterial = new Map<PowerMaterialName, THREE.BufferGeometry[]>();
    for (const joint of this.joints()) {
      if (!joint.piece) continue;
      const bone = bones.push(joint) - 1;
      for (const [material, geometry] of joint.piece.geometry) {
        const list = byMaterial.get(material) ?? [];
        byMaterial.set(material, list);
        list.push(stickTo(geometry, bone, joint.centre));
      }
    }
    if (bones.length === 0) return;
    this.skeleton = new THREE.Skeleton(
      bones,
      bones.map(() => new THREE.Matrix4())
    );
    const materials = wornMaterials();
    for (const [name, list] of byMaterial) {
      const mesh = new THREE.SkinnedMesh(mergeGeometries(list), materials[name]);
      for (const g of list) g.dispose();
      mesh.name = name;
      mesh.bind(this.skeleton, new THREE.Matrix4());
      mesh.frustumCulled = false;
      mesh.castShadow = name === 'Solid' || name === 'Metal';
      this.mounts.body.add(mesh);
      this.meshes.push(mesh);
    }
    this.wear(this.disguise);
  }

  /** Draws everything with this material instead of its own; null = back to normal. */
  wear(disguise: THREE.Material | null): void {
    this.disguise = disguise;
    const materials = wornMaterials();
    for (const mesh of this.meshes) mesh.material = disguise ?? materials[mesh.name as PowerMaterialName];
    this.cape?.wear(disguise);
  }

  update(dt: number, state: PartsState, wheelGap: readonly number[]): void {
    this.time += dt;
    for (const what of Object.keys(this.since) as Array<keyof Happenings>) this.since[what] += dt;
    this.sway.update(dt, state.vehicle);
    const now: Moment = {
      ...state,
      dt,
      time: this.time,
      since: this.since,
      sway: this.sway,
      wheelGap,
      counter: (id) => state.powers.getCounter(id),
    };
    this.cape?.update(dt, state.vehicle.speed * 3.6, this.sway);
    for (const joint of this.rack.all()) {
      joint.settle();
      joint.grow(dt);
    }
    for (const rig of this.rigs.values()) {
      if (rig.stand >= 0) this.standUp(rig, dt);
      for (const joint of rig.all()) joint.settle();
      MOVES[rig.id]?.(rig, now);
      for (const joint of rig.all()) joint.grow(dt);
    }
  }

  private standUp(rig: Rig, dt: number): void {
    const { x, z, squash } = this.sway.stands[rig.stand];
    rig.root.position.lerp(rig.place, 1 - Math.exp(-9 * dt));
    rig.root.rotation.set(x.value * 0.65, 0, z.value * 0.65);
    const bounce = squash.value * 0.65;
    rig.root.scale.set(1 - bounce * 0.5, 1 + bounce, 1 - bounce * 0.5).multiplyScalar(TOY_SCALE);
  }

  /** The bone of a moving piece, or null when the taxi has no such piece. */
  find(powerId: string, piece: string): THREE.Object3D | null {
    return this.rigs.get(powerId)?.joints.get(piece) ?? null;
  }
}

/** Numbers that show on the taxi whichever of their powers it has. */
function signsFor(powers: PowerManager): string[] {
  const signs: string[] = [];
  if (numberShows(powers, 'heat')) signs.push('hot_glow');
  if (numberShows(powers, 'scrap')) signs.push('scrap_pile');
  if (numberShows(powers, 'wrap') && !powers.has('bubble_wrap')) signs.push('wrap_film');
  return signs;
}

/** `power`, `power__part`, `power__2` or `power__2__part`; `copy` says with how many copies the piece turns up. */
export function readName(name: string): { power: string; copy: number; part: string } {
  const [power, ...rest] = name.split('__');
  const copy = /^[23]$/.test(rest[0] ?? '') ? Number(rest.shift()) : 1;
  return { power, copy, part: rest[0] ?? '' };
}

function middleOf(geometries: Iterable<THREE.BufferGeometry>): THREE.Vector3 {
  const box = new THREE.Box3();
  for (const geometry of geometries) {
    geometry.computeBoundingBox();
    box.union(geometry.boundingBox!);
  }
  return box.getCenter(new THREE.Vector3());
}

/** A copy of the geometry that follows one bone. */
function stickTo(source: THREE.BufferGeometry, bone: number, centre: THREE.Vector3): THREE.BufferGeometry {
  const geometry = source.clone();
  geometry.translate(-centre.x, -centre.y, -centre.z);
  const count = geometry.getAttribute('position').count;
  const index = new Uint16Array(count * 4);
  const weight = new Uint8Array(count * 4);
  for (let i = 0; i < count; i++) {
    index[i * 4] = bone;
    weight[i * 4] = 255;
  }
  geometry.setAttribute('skinIndex', new THREE.BufferAttribute(index, 4));
  geometry.setAttribute('skinWeight', new THREE.BufferAttribute(weight, 4, true));
  return geometry;
}
