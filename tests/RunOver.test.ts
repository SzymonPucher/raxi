import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { BALANCE } from '../src/core/config/balance';
import { Rng } from '../src/core/Rng';
import { BODY_SOUNDS, LOOPS, bodySound, variantsOf } from '../src/audio/bodySounds';
import { Blood } from '../src/fx/Blood';
import { createEmptyInputState } from '../src/input/Actions';
import { Crowd, Person } from '../src/people/Crowd';
import { PERSON_MODEL_NAMES, PersonModelName, registerPeopleModels } from '../src/people/PeopleModels';
import { PARTS, PART_NUMBERS } from '../src/people/Ragdoll';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { StatSystem } from '../src/powers/StatSystem';
import { Blow, Casualties, Casualty } from '../src/traffic/Casualties';
import { PedestriansManager } from '../src/traffic/Pedestrians';
import { PERSON_RADIUS, taxiTouches } from '../src/traffic/taxiFootprint';
import { TrafficLights } from '../src/traffic/TrafficLights';
import { TrafficManager, computeCarLaneOffset } from '../src/traffic/TrafficManager';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';
import { createMapDefinition } from '../src/world/mapData';

const DT = 1 / 60;
const HALF = 300;
/** From the middle of the taxi to its bumper. */
const NOSE = 2.43;

/** A flat road with the taxi at the origin, facing -Z. */
class Road {
  readonly physics = new PhysicsWorld();
  readonly crowd = new Crowd();
  readonly blood = new Blood();
  readonly vehicle: ArcadeVehicle;
  readonly casualties: Casualties;
  readonly blows: Blow[] = [];

  constructor() {
    const corners = [-HALF, 0, -HALF, HALF, 0, -HALF, HALF, 0, HALF, -HALF, 0, HALF];
    this.physics.createStaticTrimesh(new Float32Array(corners), new Uint32Array([0, 2, 1, 0, 3, 2]), {
      kind: 'ground',
    });
    const heightMap = new HeightMap(HALF, 12, () => 0);
    this.blood.moveTo(heightMap);
    this.vehicle = new ArcadeVehicle(
      this.physics,
      new VehicleStats(new StatSystem()),
      heightMap,
      new THREE.Vector3(0, 1, 0),
      0
    );
    this.casualties = new Casualties(this.physics, this.crowd, () => 0);
    this.vehicle.liftAt = (x, z) => this.casualties.liftAt(x, z);
    this.step(48);
  }

  step(count: number, eachStep?: () => void): void {
    for (let i = 0; i < count; i++) {
      this.vehicle.step(DT, createEmptyInputState(), { allowControl: false, boost: null });
      this.casualties.beforeStep(this.vehicle, DT);
      this.physics.step(DT);
      this.vehicle.syncFromBody();
      const blows = this.casualties.afterStep(this.vehicle, DT);
      this.blows.push(...blows);
      for (const blow of blows) this.blood.strike(blow, this.vehicle);
      this.blood.update(DT, this.vehicle, this.casualties.all);
      eachStep?.();
    }
  }

  drive(kmh: number): void {
    this.vehicle.body.setLinvel({ x: 0, y: 0, z: -kmh / 3.6 }, true);
    this.vehicle.syncFromBody();
  }

  /** As hard as the tyres allow, for one step. */
  brake(): void {
    const { x, y, z } = this.vehicle.body.linvel();
    const keep = Math.max(0, 1 - (9 * DT) / Math.max(Math.hypot(x, z), 1e-3));
    this.vehicle.body.setLinvel({ x: x * keep, y, z: z * keep }, true);
  }

  /** Someone who walks across the road loses their footing right in front of the bumper. */
  hit(kmh: number, name: PersonModelName = 'manShirt', side = 0.2): Casualty {
    const person = this.crowd.add(name, 'walk')!;
    person.position.set(this.vehicle.currPosition.x + side, 0, this.vehicle.currPosition.z - NOSE - 0.25);
    person.yaw = Math.PI / 2;
    this.crowd.update(0, 0, 0);
    this.drive(kmh);
    return this.casualties.knockDown(person, new THREE.Vector3(1.2, 0, 0));
  }

  dispose(): void {
    this.crowd.dispose();
    this.physics.dispose();
  }
}

/** How far the parts of a body have come away from what they hang on, at most. */
function widestGap({ limp, torn }: Casualty): number {
  const joint = new THREE.Vector3();
  const place = new THREE.Vector3();
  let gap = 0;
  limp.figure.parts.forEach(({ parent, pivot }, i) => {
    if (parent < 0 || torn.has(i)) return;
    gap = Math.max(gap, limp.toWorld(parent, pivot, joint).distanceTo(limp.placeOf(i, place)));
  });
  return gap;
}

/** How many bodies and pieces of bodies are drawn. */
const drawn = (crowd: Crowd) => (crowd as unknown as { people: Set<Person> }).people.size;
const heights = ({ limp }: Casualty) => PARTS.map((_, i) => limp.now[i * PART_NUMBERS + 1]);

beforeAll(async () => {
  await PhysicsWorld.initRapier();
  // Typed by hand because the project does not depend on @types/node.
  const fs = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
  const file = new URL('../src/assets/models/people.glb', import.meta.url);
  const buffer = new Uint8Array(fs.readFileSync(file)).buffer;
  registerPeopleModels(await new GLTFLoader().parseAsync(buffer, ''));
});

describe('People who are run over', () => {
  it('go limp, are thrown ahead and come to rest on the road in one piece', () => {
    const road = new Road();
    const casualty = road.hit(50);
    const start = casualty.limp.now[2];
    let gap = 0;
    let top = 0;
    road.step(600, () => {
      gap = Math.max(gap, widestGap(casualty));
      top = Math.max(top, ...heights(casualty));
    });

    // A hard blow pulls a joint apart for a moment only
    expect(gap).toBeLessThan(0.25);
    expect(widestGap(casualty)).toBeLessThan(0.02);
    // Over the bonnet or the roof, but not up into the sky
    expect(top).toBeGreaterThan(1.2);
    expect(top).toBeLessThan(4);
    expect(casualty.doll).toBeNull();
    expect(start - casualty.limp.now[2]).toBeGreaterThan(5);
    expect(start - casualty.limp.now[2]).toBeLessThan(40);
    for (const height of heights(casualty)) {
      expect(height).toBeGreaterThan(0);
      expect(height).toBeLessThan(0.6);
    }
    road.dispose();
  });

  it('works for every person in the cast', () => {
    for (const name of PERSON_MODEL_NAMES) {
      const road = new Road();
      const casualty = road.hit(40, name, -0.3);
      road.step(360);
      expect(widestGap(casualty), name).toBeLessThan(0.06);
      for (const height of heights(casualty)) {
        expect(height, name).toBeGreaterThan(-0.05);
        expect(height, name).toBeLessThan(0.8);
      }
      // Without any strength nobody stays on their knees
      expect(casualty.limp.now[1], name).toBeLessThan(0.55);
      road.dispose();
    }
  });

  it('sink to the ground after they hit a wall, with their feet on top of it', () => {
    const feet = [PARTS.indexOf('shinL'), PARTS.indexOf('shinR')];
    // In two groups, because not all of them may lie about at once
    for (const names of [PERSON_MODEL_NAMES.slice(0, 10), PERSON_MODEL_NAMES.slice(10)]) {
      const road = new Road();
      road.physics.createStaticBox(0, 3, 40, 60, 3, 0.5, { kind: 'building' });
      const thrown = names.map((name, i) => {
        const person = road.crowd.add(name, 'walk')!;
        person.position.set((i - 5) * 3, 0, 38);
        road.crowd.update(0, 0, 0);
        return road.casualties.knockDown(person, new THREE.Vector3(0, 1.5, 9));
      });
      road.step(480);
      for (const { person, limp, doll } of thrown) {
        expect(doll, person.name).toBeNull();
        // Without any strength nobody stays on their knees or feet
        expect(limp.now[1], person.name).toBeLessThan(0.55);
        for (const i of feet) {
          const { y } = limp.toWorld(i, limp.figure.parts[i].shapes[1].center, new THREE.Vector3());
          expect(y, person.name).toBeGreaterThan(0);
        }
      }
      road.dispose();
    }
  });

  it('are hit harder and thrown farther by a faster taxi, and bleed more', () => {
    const [slow, fast] = [15, 80].map((kmh) => {
      const road = new Road();
      const casualty = road.hit(kmh);
      const start = casualty.limp.now[2];
      road.step(480, () => road.brake());
      const hardest = Math.max(...road.blows.filter((blow) => blow.by === 'taxi').map((blow) => blow.force));
      road.dispose();
      return { hardest, thrown: start - casualty.limp.now[2], bleeding: casualty.bleeding };
    });
    expect(fast.hardest).toBeGreaterThan(slow.hardest * 2);
    expect(fast.thrown).toBeGreaterThan(slow.thrown * 2);
    expect(fast.bleeding).toBeGreaterThan(slow.bleeding);
  });

  it('do not push the taxi around: all it loses is the momentum that throws them', () => {
    const alone = new Road();
    alone.drive(60);
    alone.step(120);
    const road = new Road();
    road.hit(60, 'manShirt', 0.7);
    road.step(120);
    for (const axis of ['x', 'y', 'z'] as const) {
      expect(road.vehicle.currPosition[axis]).toBeCloseTo(alone.vehicle.currPosition[axis], 3);
    }

    const before = road.vehicle.velocity.length();
    road.vehicle.loseMomentumTo(BALANCE.pedestrianMass);
    road.vehicle.syncFromBody();
    const lost = 1 - road.vehicle.velocity.length() / before;
    expect(lost).toBeGreaterThan(0.03);
    expect(lost).toBeLessThan(0.1);
    alone.dispose();
    road.dispose();
  });

  it('lift the wheels that roll over them, and are hit again', () => {
    const road = new Road();
    const casualty = road.hit(30);
    road.step(480);
    expect(casualty.doll).toBeNull();
    const [x, , z] = casualty.limp.now;
    expect(road.casualties.liftAt(x, z)).toBeGreaterThan(0.05);
    expect(road.casualties.liftAt(x, z)).toBeLessThan(0.3);
    expect(road.casualties.liftAt(x + 3, z)).toBe(0);

    // Once more, with the left wheels on them
    road.vehicle.setPositionAndYaw(x + 0.78, 0.66, z + 8, 0);
    road.drive(30);
    road.blows.length = 0;
    let highest = 0;
    road.step(120, () => {
      highest = Math.max(highest, road.vehicle.currPosition.y);
    });
    expect(road.blows.some((blow) => blow.by === 'wheel')).toBe(true);
    expect(highest).toBeGreaterThan(0.68);
    expect(highest).toBeLessThan(1);
    // Still on its wheels and on its way
    expect(road.vehicle.forwardDir.z).toBeLessThan(-0.99);
    road.dispose();
  });

  it('are left alone by the ghost cab', () => {
    const road = new Road();
    const casualty = road.hit(30);
    road.step(480);
    const [x, , z] = casualty.limp.now;
    const lying = [...casualty.limp.now];
    road.vehicle.isGhost = true;
    road.vehicle.setPositionAndYaw(x + 0.78, 0.66, z + 8, 0);
    road.drive(50);
    road.blows.length = 0;
    road.step(120);
    expect(road.blows).toHaveLength(0);
    expect([...casualty.limp.now]).toEqual(lying);
    road.dispose();
  });

  it('can lose a lower leg or arm in a very fast hit only', () => {
    const count = (kmh: number) => {
      let torn = 0;
      for (const side of [-0.6, -0.3, 0, 0.3, 0.6]) {
        const road = new Road();
        const casualty = road.hit(kmh, 'womanDress', side);
        road.step(240);
        torn += casualty.torn.size;
        expect(widestGap(casualty)).toBeLessThan(0.15);
        // What came off is drawn by itself, and goes with the rest
        expect(drawn(road.crowd)).toBe(1 + casualty.torn.size);
        road.casualties.clear();
        expect(drawn(road.crowd)).toBe(0);
        road.dispose();
      }
      return torn;
    };
    expect(count(50)).toBe(0);
    expect(count(140)).toBeGreaterThan(0);
  });

  it('do not pile up without end', () => {
    const road = new Road();
    for (let i = 0; i < 24; i++) {
      road.hit(30, PERSON_MODEL_NAMES[i % PERSON_MODEL_NAMES.length]);
      road.step(20);
    }
    expect(road.casualties.all.length).toBeLessThanOrEqual(18);
    expect(drawn(road.crowd)).toBe(road.casualties.all.length);
    road.casualties.clear();
    expect(road.casualties.all).toHaveLength(0);
    expect(road.casualties.lying).toHaveLength(0);
    road.dispose();
  });
});

describe('People and a taxi with powers', () => {
  it('goes over them on monster wheels, which are wide', () => {
    for (const side of [0.2, 1.2]) {
      const road = new Road();
      road.vehicle.setMonster(true);
      const casualty = road.hit(50, 'manShirt', side);
      const start = casualty.limp.now[2];
      let top = 0;
      road.step(240, () => {
        top = Math.max(top, ...heights(casualty));
      });
      // Nobody ends up on the bonnet, which is out of reach
      expect(top, `${side}`).toBeLessThan(2.1);
      expect(road.vehicle.currPosition.z, `${side}`).toBeLessThan(casualty.limp.now[2] - 10);
      expect(Math.abs(start - casualty.limp.now[2]), `${side}`).toBeLessThan(12);
      if (side > 1) expect(road.blows.some((blow) => blow.by === 'wheel')).toBe(true);
      road.dispose();
    }
  });

  it('is longer with a plough or a pad on its nose, and wider on monster wheels', () => {
    const taxi = {
      currPosition: new THREE.Vector3(),
      forwardDir: new THREE.Vector3(0, 0, -1),
      velocity: new THREE.Vector3(),
    };
    const reach = (x: number, z: number, powers: Partial<ArcadeVehicle>) => {
      let metres = 0;
      while (taxiTouches({ ...taxi, ...powers }, x * metres, z * metres, PERSON_RADIUS, 0)) metres += 0.01;
      return metres - PERSON_RADIUS;
    };
    const ahead = (powers: Partial<ArcadeVehicle>) => reach(0, -1, powers);
    expect(ahead({})).toBeCloseTo(2.43, 1);
    expect(ahead({ hasPaddedBumper: true })).toBeCloseTo(2.73, 1);
    expect(ahead({ hasBulldozer: true })).toBeCloseTo(2.98, 1);
    expect(reach(0, 1, { hasBulldozer: true })).toBeCloseTo(2.43, 1);
    expect(reach(1, 0, {})).toBeCloseTo(0.93, 1);
    expect(reach(1, 0, { isMonster: true })).toBeCloseTo(1.37, 1);
  });

  it('hits them with the plough before its bumper gets there', () => {
    const firstBlow = (powers: Partial<ArcadeVehicle>) => {
      const road = new Road();
      Object.assign(road.vehicle, powers);
      const person = road.crowd.add('manShirt', 'walk')!;
      person.position.set(0.2, 0, -4.5);
      road.crowd.update(0, 0, 0);
      road.drive(40);
      road.casualties.knockDown(person, new THREE.Vector3());
      let ahead = 0;
      road.step(60, () => {
        const blow = road.blows.find(({ by }) => by === 'taxi');
        if (blow && !ahead) ahead = road.vehicle.currPosition.z - blow.at.z;
      });
      road.dispose();
      return ahead;
    };
    const bare = firstBlow({});
    expect(bare).toBeGreaterThan(1.8);
    expect(firstBlow({ hasBulldozer: true })).toBeGreaterThan(bare + 0.3);
    expect(firstBlow({ hasPaddedBumper: true })).toBeGreaterThan(bare + 0.1);
  });
});

describe('Blood', () => {
  /** How many stains lie on the ground. */
  const stains = (blood: Blood) => {
    const mesh = blood.group.getObjectByName('Blood') as THREE.InstancedMesh;
    const { array } = mesh.instanceMatrix;
    let count = 0;
    for (let i = 0; i < mesh.count; i++) if (array[i * 16 + 15] !== 0) count++;
    return count;
  };
  /** The part of the stains that is sent to the graphics card with the next picture. */
  const sent = (blood: Blood) => {
    const { instanceMatrix } = blood.group.getObjectByName('Blood') as THREE.InstancedMesh;
    const covered = new Set<number>();
    for (const { start, count } of instanceMatrix.updateRanges) {
      for (let i = start; i < start + count; i += 16) covered.add(i / 16);
    }
    return covered.size;
  };
  const marks = (blood: Blood) =>
    (blood.stains as unknown as { heights: Uint8Array }).heights.reduce((sum, height) => sum + Number(height > 127), 0);

  it('is on the road and on the taxi after a hit, and gone after a wash or in a new shift', () => {
    const road = new Road();
    expect(stains(road.blood)).toBe(0);
    road.hit(60);
    road.step(400);
    expect(stains(road.blood)).toBeGreaterThan(8);
    expect(marks(road.blood)).toBeGreaterThan(50);
    // Not a single picture was drawn meanwhile, and still no stain is forgotten
    expect(sent(road.blood)).toBeGreaterThanOrEqual(stains(road.blood));

    const lying = stains(road.blood);
    road.blood.stains.wash();
    expect(marks(road.blood)).toBe(0);
    expect(stains(road.blood)).toBe(lying);
    road.blood.clear();
    expect(stains(road.blood)).toBe(0);
    road.dispose();
  });

  it('is not drawn by a gentle push', () => {
    const road = new Road();
    const casualty = road.hit(6);
    road.step(300, () => road.brake());
    expect(casualty.wounds).toHaveLength(0);
    expect(stains(road.blood)).toBe(0);
    expect(marks(road.blood)).toBe(0);
    road.dispose();
  });
});

describe('Bystanders and traffic', () => {
  const map = createMapDefinition();
  /** A taxi that only pretends to drive, towards +Z. */
  const taxi = (x: number, z: number, speed: number) =>
    ({
      currPosition: new THREE.Vector3(x, map.heightMap.sample(x, z), z),
      forwardDir: new THREE.Vector3(0, 0, 1),
      velocity: new THREE.Vector3(0, 0, speed),
      speed,
      isGhost: false,
    }) as unknown as ArcadeVehicle;

  it('stare or hurry away when someone is run over next to them', () => {
    const physics = new PhysicsWorld();
    const peds = new PedestriansManager(map, physics);
    const rng = new Rng(12345);
    for (let i = 0; i < 40; i++) peds.update(0.1, taxi(12, 50, 0), [], [], rng, i * 0.1, false);
    const everyone = peds.getActivePedestrians();
    const near = (p: { x: number; z: number }, q: { x: number; z: number }, range: number) =>
      Math.hypot(p.x - q.x, p.z - q.z) < range;
    const busiest = everyone
      .map((victim) => ({ victim, others: everyone.filter((p) => p !== victim && near(p, victim, 20)) }))
      .sort((a, b) => b.others.length - a.others.length)[0];
    expect(busiest.others.length).toBeGreaterThan(0);

    const { victim, others } = busiest;
    const hits = peds.update(DT, taxi(victim.x, victim.z, 12), [], [], rng, 5, false).hits;
    expect(hits.length).toBeGreaterThan(0);
    expect(peds.casualties!.all).toHaveLength(hits.length);
    for (let i = 0; i < 90; i++) peds.update(DT, taxi(victim.x + 60, victim.z, 0), [], [], rng, 5 + i * DT, false);

    const now = peds.getActivePedestrians();
    for (const { id } of others) {
      const p = now.find((q) => q.id === id);
      if (!p) continue;
      const pace = Math.hypot(p.vx, p.vz);
      const away = (p.x - victim.x) * p.vx + (p.z - victim.z) * p.vz;
      expect(pace < 0.05 || away > 0, `${id} walks on as if nothing had happened`).toBe(true);
    }
    physics.dispose();
  });

  it('sees a onewheel rider and their board part ways', () => {
    const physics = new PhysicsWorld();
    const peds = new PedestriansManager(map, physics);
    const rng = new Rng(4242);
    peds.update(BALANCE.oneWheelSpawnIntervalSec, taxi(0, 0, 14), [], [], rng, 180, true);
    const [rider] = peds.getActiveOneWheelRiders();
    const { hits } = peds.update(DT, taxi(rider.x, rider.z, 14), [], [], rng, 180, true);
    expect(hits.some((hit) => hit.oneWheelVariant === rider.variant)).toBe(true);
    expect(peds.getActiveOneWheelRiders()).toHaveLength(0);
    expect(peds.casualties!.all).toHaveLength(1);
    const { boards } = peds as unknown as { boards: unknown[] };
    expect(boards).toHaveLength(1);
    peds.reset();
    expect(peds.casualties!.all).toHaveLength(0);
    expect(boards).toHaveLength(0);
    physics.dispose();
  });

  it('drives round someone who lies on the road, and goes on', () => {
    const { graph, heightMap } = map;
    const edge = graph.edges.find((e) => !e.isShortcut && e.roadType === 'street' && e.length >= 90)!;
    const from = graph.getNode(edge.from)!;
    const to = graph.getNode(edge.to)!;
    const length = Math.hypot(to.x - from.x, to.z - from.z);
    const dirX = (to.x - from.x) / length;
    const dirZ = (to.z - from.z) / length;
    const lane = computeCarLaneOffset(edge, 0);
    const at = (along: number, right: number) => ({
      x: from.x + dirX * along - dirZ * right,
      z: from.z + dirZ * along + dirX * right,
    });

    for (const beside of [-0.6, 0, 0.6]) {
      const physics = new PhysicsWorld();
      const traffic = new TrafficManager(map, physics, new TrafficLights(map));
      const car = traffic.cars[0];
      const start = at(18, lane);
      const y = heightMap.sample(start.x, start.z) + car.spec.h * 0.5 + 0.04;
      car.spawnOnEdge(edge, true, 18, lane, start.x, y, start.z, Math.atan2(-dirX, -dirZ));
      const person = at(50, lane + beside);
      traffic.peopleLying = [person];
      const far = at(length / 2, 120);
      const player = taxi(far.x, far.z, 0);

      let gap = Infinity;
      let passed = false;
      for (let i = 0; i < 20 * 60 && !passed; i++) {
        traffic.update(DT, player, 0, new Rng(i), false);
        const along = (person.x - car.x) * dirX + (person.z - car.z) * dirZ;
        const right = (person.z - car.z) * dirX - (person.x - car.x) * dirZ;
        if (Math.abs(along) < car.spec.l / 2) gap = Math.min(gap, Math.abs(right) - car.spec.w / 2);
        passed = along < -8;
      }
      expect(passed, `${beside}: still behind them`).toBe(true);
      expect(gap, `${beside}: too close`).toBeGreaterThan(0.6);
      physics.dispose();
    }
  });

  it('minds the person on the road more than the horn, but pulls over for a siren', () => {
    const { graph, heightMap } = map;
    const edge = graph.edges.find((e) => !e.isShortcut && !e.isOneWay && e.roadType === 'street' && e.length >= 90)!;
    const from = graph.getNode(edge.from)!;
    const to = graph.getNode(edge.to)!;
    const length = Math.hypot(to.x - from.x, to.z - from.z);
    const dirX = (to.x - from.x) / length;
    const dirZ = (to.z - from.z) / length;
    const lane = computeCarLaneOffset(edge, 0);
    const at = (along: number, right: number) => ({
      x: from.x + dirX * along - dirZ * right,
      z: from.z + dirZ * along + dirX * right,
    });
    const physics = new PhysicsWorld();
    const traffic = new TrafficManager(map, physics, new TrafficLights(map));
    const car = traffic.cars[0];
    const start = at(18, lane);
    const y = heightMap.sample(start.x, start.z) + car.spec.h * 0.5 + 0.04;
    car.spawnOnEdge(edge, true, 18, lane, start.x, y, start.z, Math.atan2(-dirX, -dirZ));
    // On the right of the lane, so that the car goes round them on the left
    const person = at(50, lane + 0.6);
    traffic.peopleLying = [person];
    const far = at(length / 2, 60);
    const player = taxi(far.x, far.z, 0);
    const drive = (seconds: number, eachStep?: () => void) => {
      for (let i = 0; i < seconds * 60; i++) {
        traffic.update(DT, player, 0, new Rng(i), false);
        eachStep?.();
      }
    };
    for (let i = 0; i < 600 && car.swerveOffset > -0.3; i++) drive(DT);
    expect(car.swerveOffset).toBeLessThan(-0.25);

    // Right behind it, the horn would send it to the right, into the person
    const behind = at((car.x - from.x) * dirX + (car.z - from.z) * dirZ - 10, lane);
    traffic.reactToHorn(behind.x, behind.z, dirX, dirZ, true);
    drive(0.5);
    expect(car.swerveOffset).toBeLessThan(-0.25);

    traffic.sirenRadius = 90;
    drive(2);
    expect(car.speed).toBe(0);
    const stoppedAt = { x: car.x, z: car.z };
    drive(1);
    expect(Math.hypot(car.x - stoppedAt.x, car.z - stoppedAt.z)).toBeLessThan(0.05);

    traffic.sirenRadius = 0;
    let gap = Infinity;
    drive(16, () => {
      const along = (person.x - car.x) * dirX + (person.z - car.z) * dirZ;
      const right = (person.z - car.z) * dirX - (person.x - car.x) * dirZ;
      if (car.active && Math.abs(along) < car.spec.l / 2) gap = Math.min(gap, Math.abs(right) - car.spec.w / 2);
    });
    expect(gap, 'never got past them').toBeLessThan(Infinity);
    expect(gap, 'too close').toBeGreaterThan(0.6);
    physics.dispose();
  });
});

describe('Sounds of bodies', () => {
  it('are the same every time, never too loud, and end in silence', () => {
    for (const kind of BODY_SOUNDS) {
      for (let i = 0; i < variantsOf(kind); i++) {
        const wave = bodySound(kind, i);
        const loudest = wave.reduce((most, value) => Math.max(most, Math.abs(value)), 0);
        expect(loudest, `${kind} ${i}`).toBeGreaterThan(0.3);
        expect(loudest, `${kind} ${i}`).toBeLessThanOrEqual(1);
        expect([...bodySound(kind, i).slice(0, 500)]).toEqual([...wave.slice(0, 500)]);
        // A loop goes round and round, everything else fades out
        if (!LOOPS.includes(kind)) expect(Math.abs(wave[wave.length - 1]), `${kind} ${i}`).toBeLessThan(0.02);
      }
    }
  });
});
