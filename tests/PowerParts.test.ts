import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import cards from '../src/assets/powers/cards.json';
import { EventBus } from '../src/core/EventBus';
import { Shift } from '../src/gameplay/Shift';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { NUMBERS } from '../src/powers/numbers';
import { PowerManager } from '../src/powers/PowerManager';
import { defaultPowerRegistry } from '../src/powers/PowerRegistry';
import { IDLE_SENSE, PowerSense } from '../src/powers/PowerTypes';
import { StatSystem } from '../src/powers/StatSystem';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { getPowerPiece, powerPieceNames, registerPowerModels } from '../src/vehicle/PowerModels';
import { MOVES } from '../src/vehicle/parts/moves';
import { PowerParts, readName } from '../src/vehicle/parts/PowerParts';
import { DECK_RISE, ROOF, STANDING_PARTS, arrangeShelf } from '../src/vehicle/parts/shelf';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';
import { makeMockCtx } from './helpers/powerCtx';

const IDS = defaultPowerRegistry.all().map((p) => p.id);
/** Parts that show a number instead of a power */
const SIGNS = ['hot_glow', 'scrap_pile', 'wrap_film'];

let readText: (path: string) => string;

beforeAll(async () => {
  await PhysicsWorld.initRapier();
  // Typed by hand because the project does not depend on @types/node.
  const fs = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
  const read = (path: string) => fs.readFileSync(new URL(path, import.meta.url));
  readText = (path) => new TextDecoder().decode(read(path));
  registerPowerModels(await new GLTFLoader().parseAsync(new Uint8Array(read('../src/assets/models/powers.glb')).buffer, ''));
});

describe('Blender models of the powers', () => {
  it('has something to bolt on for every power, and nothing for powers that do not exist', () => {
    const owners = new Set(powerPieceNames().map((name) => readName(name).power));
    for (const id of IDS) expect(owners, id).toContain(id);
    for (const owner of owners) {
      if (!/^(road|rack)_/.test(owner) && !SIGNS.includes(owner)) expect(IDS).toContain(owner);
    }
  });

  it('never shows more copies than a power has stacks', () => {
    for (const name of powerPieceNames()) {
      const power = defaultPowerRegistry.get(readName(name).power);
      if (power) expect(readName(name).copy, name).toBeLessThanOrEqual(power.maxStacks);
    }
  });

  it('has a picture for every card', () => {
    expect(cards.powers).toEqual([...IDS].sort());
    expect(cards.columns * cards.rows).toBeGreaterThanOrEqual(IDS.length);
  });

  it('agrees with the game on which parts stand on their own feet', () => {
    const listed = (file: string, list: string) =>
      new RegExp(`^${list} = \\[([^\\]]*)\\]`, 'm').exec(readText(`../blender/${file}.py`))![1].split(/[\s,]+/).filter(Boolean);
    const standing = [
      ...listed('powers_shelf', 'SHELF'),
      ...listed('powers_combos', 'STANDING'),
      ...listed('powers_police', 'STANDING'),
    ];
    expect(new Set(standing)).toEqual(STANDING_PARTS);
  });
});

describe('The places on the taxi', () => {
  const standing = [...STANDING_PARTS];
  const arrange = (owned: string[]) => arrangeShelf(owned, (id) => STANDING_PARTS.has(id));

  it('gives everything a place of its own, however much there is', () => {
    for (let n = 0; n <= standing.length; n++) {
      const { places } = arrange(standing.slice(0, n));
      expect(places.size).toBe(n);
      const spots = [...places.values()];
      spots.forEach((a, i) =>
        spots.slice(i + 1).forEach((b) => {
          const apart = Math.abs(a.y - b.y) >= DECK_RISE - 1e-6 || Math.hypot(a.x - b.x, a.z - b.z) > 0.33;
          expect(apart, `${n} parts: ${JSON.stringify([a, b])}`).toBe(true);
        })
      );
    }
  });

  it('keeps the first parts off the roof storeys', () => {
    const { decks, top } = arrange(standing.slice(0, 9));
    expect(decks).toEqual([]);
    expect(top).toBeLessThan(ROOF + 0.4);
  });

  it('builds storeys only for what does not fit below', () => {
    expect(arrange(standing.slice(0, 15)).decks).toHaveLength(0);
    expect(arrange(standing.slice(0, 16)).decks).toHaveLength(1);
    const { decks, top } = arrange(standing.slice(0, 22));
    expect(decks).toHaveLength(2);
    // Includes the open umbrella on the upper deck.
    expect(top).toBeLessThan(ROOF + 1.35);
  });

  it('reserves the centre of the bonnet for the turbo and only fits occupied bumper steps', () => {
    expect(arrange(['tip_jar']).carriers).toHaveLength(0);
    expect(arrange(['smoke_screen']).carriers).toHaveLength(1);
    const { places, carriers, decks } = arrange(['turbocharger', ...standing.slice(0, 14)]);
    expect(carriers).toHaveLength(2);
    expect(decks).toHaveLength(1);
    for (const { x, z } of places.values()) if (z < 0) expect(Math.abs(x)).toBeGreaterThan(0.3);
  });

  it('puts what needs the sky above the rest', () => {
    const { places } = arrange([...standing.slice(0, 14), 'tractor_beam', 'storm_umbrella']);
    const highest = Math.max(...[...places.values()].map((p) => p.y));
    expect(places.get('storm_umbrella')!.y).toBe(highest);
  });

  it('leaves the middle of the boot to the rocket', () => {
    const { places } = arrange(['rocket_booster', 'tip_jar', 'time_bank', 'disco_ball']);
    for (const { x, z } of places.values()) expect(Math.abs(x) > 0.3 || z < 1.6).toBe(true);
  });
});

describe('PowerParts', () => {
  function build(ids: string[]) {
    const events = new EventBus();
    const body = new THREE.Object3D();
    const corners = [-0.8, 0.8].flatMap((x) => [-1.42, 1.42].map((z) => new THREE.Vector3(x, 0.36, z)));
    const hubs = corners.map((c) => new THREE.Object3D().translateX(c.x).translateY(c.y).translateZ(c.z));
    const wheels = hubs.map((hub) => {
      const wheel = new THREE.Object3D();
      hub.add(wheel);
      return wheel;
    });
    const root = new THREE.Object3D();
    root.add(body, ...hubs);
    const parts = new PowerParts({ body, hubs, wheels }, events);
    const powers = new PowerManager(new StatSystem());
    for (const id of ids) {
      const { maxStacks } = defaultPowerRegistry.get(id)!;
      for (let i = 0; i < maxStacks; i++) powers.acquire(id, undefined, 0);
    }
    const physics = new PhysicsWorld();
    const vehicle = new ArcadeVehicle(
      physics,
      new VehicleStats(powers.stats),
      new HeightMap(600, 12, () => 0),
      new THREE.Vector3(0, 1, 0),
      0
    );
    const run = (seconds: number, sense: Partial<PowerSense> = {}) => {
      const state = { powers, sense: { ...IDLE_SENSE, ...sense }, shift: new Shift(), vehicle, stopBearing: 0.4 };
      for (let i = 0; i < Math.round(seconds * 30); i++) parts.update(1 / 30, state, [0.5, 0.5, 0.5, 0.5]);
      root.updateMatrixWorld(true);
    };
    const meshes = () => body.children.filter((o): o is THREE.SkinnedMesh => (o as THREE.SkinnedMesh).isSkinnedMesh);
    return { parts, powers, events, body, run, meshes };
  }

  it('shrinks the entire mounted toy, including hinges, without resizing the thrown box', () => {
    const { parts, powers, run } = build(['doughnut_box']);
    parts.setOwned(powers);
    run(2);
    const foot = parts.find('doughnut_box', 'foot')!;
    const lid = parts.find('doughnut_box', 'lid')!;
    const hinge = getPowerPiece('doughnut_box__lid')!.pivot;
    expect(hinge.z).toBeCloseTo(-0.17);
    const distance = lid.getWorldPosition(new THREE.Vector3()).distanceTo(foot.getWorldPosition(new THREE.Vector3()));
    expect(distance).toBeCloseTo(hinge.length() * 0.5);
    expect(foot.getWorldScale(new THREE.Vector3()).x).toBeCloseTo(0.5);
  });

  it('keeps the fully upgraded spoiler, crown and rotating billboard below 1.85 metres at rest', () => {
    const { parts, powers, run, meshes } = build(['barn_door_spoiler', 'midas_meter', 'roof_billboard']);
    parts.setOwned(powers);
    run(4);
    for (const mesh of meshes()) {
      mesh.computeBoundingBox();
      expect(mesh.boundingBox!.max.y).toBeLessThan(1.85);
    }
    const crown = parts.find('midas_meter', 'crown')!;
    expect(crown.position.y).toBeCloseTo(1.655);
    expect(crown.position.z).toBeCloseTo(0.42);
  });

  it('extends the spoiler struts to clear the rocket without moving their feet', () => {
    const { parts, powers, run } = build(['barn_door_spoiler']);
    parts.setOwned(powers);
    run(2);
    const struts = parts.find('barn_door_spoiler', 'struts')!;
    const foot = struts.position.clone();
    const wing = parts.find('barn_door_spoiler', 'still')!;
    const low = wing.position.y;

    powers.acquire('rocket_booster', undefined, 0);
    parts.setOwned(powers);
    run(2);
    expect(struts.position).toEqual(foot);
    expect(struts.scale.y).toBeGreaterThan(2);
    expect(wing.position.y - low).toBeGreaterThan(0.19);
    expect(wing.position.y).toBeLessThan(1.55);
  });

  it('draws all powers together in four goes at most', () => {
    const { parts, powers, meshes } = build(IDS);
    parts.setOwned(powers);
    expect(meshes().length).toBeGreaterThan(0);
    expect(meshes().length).toBeLessThanOrEqual(4);
    parts.setOwned(new PowerManager(new StatSystem()));
    expect(meshes()).toHaveLength(0);
  });

  it('grows every new part and keeps it on the taxi, whatever happens', () => {
    for (const id of IDS) {
      const { parts, powers, events, run } = build([id]);
      parts.setOwned(powers);
      run(1);
      for (const what of ['vehicle:horn', 'fare:pickup', 'fare:delivered', 'style:nearMiss', 'safety:collision'] as const) {
        events.emit(what, {} as never);
        powers.setCounter(id, powers.getCounter(id) + 1);
        for (const { id: number } of NUMBERS) powers.setCounter(number, powers.getCounter(number) + 1);
        run(0.4, { speedKmh: 120, braking: true, drifting: true, airborne: true, oncoming: true, event: 'rain' });
      }
      powers.tryActivateSlot(0, makeMockCtx());
      run(1, { speedKmh: 40 });
      powers.tick(60, makeMockCtx());
      run(2);
      let shown = 0;
      for (const name of powerPieceNames().filter((n) => readName(n).power === id)) {
        const { copy, part } = readName(name);
        const bone = parts.find(id, copy > 1 ? `${copy}${part && `.${part}`}` : part || 'still');
        if (!bone) continue; // hangs on the wheels
        const p = bone.getWorldPosition(new THREE.Vector3());
        expect(Number.isFinite(p.x + p.y + p.z + bone.scale.x), name).toBe(true);
        if (bone.scale.x > 0.5) {
          shown++;
          expect(Math.hypot(p.x, p.z), name).toBeLessThan(8);
        }
        expect(getPowerPiece(name)).not.toBeNull();
      }
      const onWheels = powerPieceNames().some((n) => readName(n).power === id && !parts.find(id, readName(n).part || 'still'));
      expect(shown > 0 || onWheels, `${id} shows nothing`).toBe(true);
    }
  });

  it('moves only what exists', () => {
    for (const id of Object.keys(MOVES)) expect([...IDS, ...SIGNS]).toContain(id);
  });
});
