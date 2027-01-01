import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { Mock, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { BALANCE } from '../src/core/config/balance';
import { Rng } from '../src/core/Rng';
import { PowerFx } from '../src/fx/PowerFx';
import { StyleTracker } from '../src/gameplay/StyleTracker';
import { Wallet } from '../src/gameplay/Wallet';
import { createEmptyInputState } from '../src/input/Actions';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { WORLD_WHEEL_RAY_FILTER } from '../src/physics/collisionGroups';
import { Police } from '../src/police/Police';
import { PowerManager } from '../src/powers/PowerManager';
import { StatSystem } from '../src/powers/StatSystem';
import { PowerWorld } from '../src/powers/world/PowerWorld';
import { RouteLine, laneOffset, lineToStop } from '../src/powers/world/RouteLine';
import { TrafficCar } from '../src/traffic/TrafficCar';
import { TrafficLights } from '../src/traffic/TrafficLights';
import { TrafficManager, computeCarLaneOffset } from '../src/traffic/TrafficManager';
import { ArcadeVehicle, BARREL_ROLL_TIME } from '../src/vehicle/ArcadeVehicle';
import { registerPowerModels } from '../src/vehicle/PowerModels';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';
import { MapDefinition, createMapDefinition } from '../src/world/mapData';
import { RoadEdge } from '../src/world/RoadGraph';
import { makeMockCtx } from './helpers/powerCtx';

const STEP = 1 / 60;
const calls = (fn: unknown) => (fn as Mock).mock.calls;
const total = (fn: unknown): number => calls(fn).reduce((sum, [n]) => sum + n, 0);

/** Effects are only to look at: every call to them is answered with nothing. */
const noEffects = new Proxy(
  {},
  { get: (_, name) => (name === 'glow' || name === 'lightning' ? noEffects : () => undefined) }
) as PowerFx;

let map: MapDefinition;

beforeAll(async () => {
  await PhysicsWorld.initRapier();
  // Typed by hand because the project does not depend on @types/node.
  const fs = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
  const file = fs.readFileSync(new URL('../src/assets/models/powers.glb', import.meta.url));
  registerPowerModels(await new GLTFLoader().parseAsync(new Uint8Array(file).buffer, ''));
  map = createMapDefinition();
});

describe('What powers do to the town', () => {
  let physics: PhysicsWorld;
  let traffic: TrafficManager;
  let vehicle: ArcadeVehicle;
  let powers: PowerManager;
  let world: PowerWorld;
  let ctx: ReturnType<typeof makeMockCtx>;
  /** How far down the street the passenger gets off, or null with nobody on board */
  let stopAt: number | null;
  let wrecked: number[];
  let steering: number;
  let police: Police;

  // The longest straight street, with the taxi in the right-hand lane at its beginning
  const street = () => {
    const edge = map.graph.edges
      .filter((e) => !e.isShortcut && !e.isOneWay && e.roadType !== 'highway')
      .reduce((a, b) => (b.length > a.length ? b : a));
    const a = map.graph.getNode(edge.from)!;
    const b = map.graph.getNode(edge.to)!;
    const length = Math.hypot(b.x - a.x, b.z - a.z);
    const dirX = (b.x - a.x) / length;
    const dirZ = (b.z - a.z) / length;
    const lane = edge.width * 0.25;
    const at = (metres: number, side = lane) => ({ x: a.x + dirX * metres - dirZ * side, z: a.z + dirZ * metres + dirX * side });
    return { edge, dirX, dirZ, lane, length, at };
  };

  const drive = (metres: number, side?: number, speed = 20) => {
    const s = street();
    const { x, z } = s.at(metres, side);
    vehicle.setPositionAndYaw(x, map.heightMap.sample(x, z) + 0.66, z, Math.atan2(-s.dirX, -s.dirZ));
    vehicle.body.setLinvel({ x: s.dirX * speed, y: 0, z: s.dirZ * speed }, true);
    vehicle.syncFromBody();
    vehicle.speed = speed;
  };

  const parkCar = (metres: number, kind = 'sedan', side?: number): TrafficCar => {
    const s = street();
    const { x, z } = s.at(metres, side);
    const car = traffic.cars.find((c) => !c.active && c.spec.kind === kind)!;
    const y = map.heightMap.sample(x, z) + car.spec.h * 0.5 + 0.04;
    car.spawnOnEdge(s.edge, true, metres, side ?? s.lane, x, y, z, Math.atan2(-s.dirX, -s.dirZ));
    car.speed = 0;
    return car;
  };

  /** Drives down the street metre by metre. */
  const driveFromTo = (from: number, to: number) => {
    for (let m = from; m <= to; m++) {
      drive(m);
      world.update(STEP, ctx);
    }
  };

  /** Lets the taxi drive on by itself, with everything in the order in which the game does it. */
  const rollOn = (seconds: number, throttle = 0) => {
    const input = { ...createEmptyInputState(), throttle };
    for (let i = 0; i < Math.round(seconds / STEP); i++) {
      vehicle.step(STEP, input, { allowControl: true, boost: null });
      for (const car of traffic.cars) if (car.active && car.knocked) car.updateWreck(STEP);
      world.update(STEP, ctx);
      traffic.preparePlayerCollisions(vehicle);
      physics.step(STEP);
      vehicle.syncFromBody();
    }
  };

  beforeEach(() => {
    physics = new PhysicsWorld();
    traffic = new TrafficManager(map, physics, new TrafficLights(map));
    powers = new PowerManager(new StatSystem());
    vehicle = new ArcadeVehicle(physics, new VehicleStats(powers.stats), map.heightMap, new THREE.Vector3(), 0);
    ctx = makeMockCtx();
    ctx.counter = (key) => powers.getCounter(key);
    ctx.setCounter = (key, value) => powers.setCounter(key, value);
    stopAt = null;
    steering = 0;
    wrecked = [];
    police = new Police(map, physics, traffic, vehicle, new Rng(1));
    world = new PowerWorld({
      map,
      physics,
      vehicle,
      traffic,
      police,
      powers,
      fx: noEffects,
      nextStop: () => (stopAt === null ? null : street().at(stopAt, 0)),
      steering: () => steering,
      locatePart: () => false,
      shake: () => {},
      snapCamera: () => {},
      onWreck: (car) => wrecked.push(car.id),
    });
    drive(10);
  });

  it('Coin Trail lays coins in the taxi’s own lane and rewards those who take them all', () => {
    stopAt = 180;
    world.layCoins(12);
    expect(world.coins.left).toBe(12);
    driveFromTo(10, 180);
    expect(total(ctx.addCash)).toBe(12);
    expect(ctx.addTime).toHaveBeenCalledWith(3, 'Coin Trail');
    expect(powers.getCounter('coin_trail')).toBe(0);
  });

  it('takes the coins and gates away when the ride is over', () => {
    stopAt = 180;
    world.layCoins(12);
    world.layGates(2);
    stopAt = null;
    world.update(STEP, ctx);
    expect(world.coins.left + world.gates.left).toBe(0);
    expect(ctx.addTime).not.toHaveBeenCalled();
  });

  it('Time Gates give seconds once each, and none for jumping past them', () => {
    stopAt = 180;
    world.layGates(2);
    driveFromTo(10, 175);
    expect(calls(ctx.addTime)).toEqual([[2, 'Time Gate'], [2, 'Time Gate']]);
    expect(ctx.surge).toHaveBeenCalledTimes(2);

    world.layGates(0);
    drive(10);
    world.layGates(2);
    world.update(STEP, ctx);
    drive(170);
    world.update(STEP, ctx);
    expect(ctx.addTime).toHaveBeenCalledTimes(2);
  });

  it('Bowling Ball throws every car in the lane aside, and four make a strike', () => {
    const cars = [25, 40, 55, 70].map((m) => parkCar(m));
    world.bowl();
    for (let i = 0; i < 6 / STEP; i++) world.update(STEP, ctx);
    expect(cars.every((c) => c.knocked)).toBe(true);
    expect(total(ctx.addCash)).toBe(4 * 3 + 25);
    expect(world.ball.rolling).toBe(false);
  });

  it('Bowling Ball counts a car that another one has bumped, but every car only once', () => {
    parkCar(25).knock(0, 0);
    parkCar(40);
    world.bowl();
    const hit = new Set<TrafficCar>();
    for (let i = 0; i < 6 / STEP; i++) {
      world.update(STEP, ctx);
      // Each car it hits is put down in front of it again
      for (const car of traffic.cars) {
        if (!car.flying || hit.has(car)) continue;
        hit.add(car);
        car.knockedTimer = 10;
        car.x = world.ball.x + street().dirX * 8;
        car.z = world.ball.z + street().dirZ * 8;
      }
    }
    expect(world.ball.pins).toBe(2);
  });

  it('Deep Freeze stops traffic, and the taxi smashes the ice', () => {
    const near = parkCar(17);
    const far = parkCar(150);
    expect(world.freezeTraffic(90, 5)).toBe(1);
    expect(near.frozenFor).toBe(5);
    expect(far.frozenFor).toBe(0);
    driveFromTo(10, 16);
    expect(near.active).toBe(false);
    expect(total(ctx.addCash)).toBe(3);
  });

  it('frozen cars thaw and drive on', () => {
    const car = parkCar(40);
    car.freeze(1);
    const rng = new Rng(5);
    const x = car.x;
    for (let i = 0; i < 50; i++) traffic.update(STEP, vehicle, 0, rng, false);
    expect(car.x).toBe(x);
    for (let i = 0; i < 90; i++) traffic.update(STEP, vehicle, 0, rng, false);
    expect(car.frozenFor).toBe(0);
    expect(car.speed).toBeGreaterThan(1);
  });

  it('draws cars between two physics steps, but not on their way to a new street', () => {
    const car = parkCar(40);
    car.speed = 10;
    traffic.renderFrame(0);
    expect(car.mesh.position.x).toBeCloseTo(car.x, 5);
    const from = { x: car.x, z: car.z };
    traffic.rememberPoses();
    traffic.update(STEP, vehicle, 0, new Rng(5), false);
    const moved = Math.hypot(car.x - from.x, car.z - from.z);
    expect(moved).toBeGreaterThan(0.1);
    for (const alpha of [0, 0.25, 1]) {
      traffic.renderFrame(alpha);
      const { x, z } = car.mesh.position;
      expect(Math.hypot(x - from.x, z - from.z)).toBeCloseTo(moved * alpha, 4);
    }
    car.despawn();
    const next = parkCar(200, car.spec.kind);
    traffic.renderFrame(0);
    expect(next.mesh.position.x).toBeCloseTo(next.x, 5);
  });

  it('Monster Raxi flattens cars and drives over them unharmed', () => {
    const car = parkCar(16);
    world.setMonster(true);
    expect(vehicle.isAboveTraffic).toBe(true);
    driveFromTo(10, 16);
    expect(car.crushed).toBe(true);
    expect(total(ctx.addCash)).toBe(3);
    for (let i = 0; i < 0.5 / STEP; i++) car.updateWreck(STEP);
    expect(car.mesh.scale.y).toBeLessThan(0.3);
    let steps = 0;
    while (car.updateWreck(STEP) && steps < 600) steps++;
    expect(steps).toBeLessThan(600);
    // The next car from the same slot is whole again
    car.despawn();
    expect(parkCar(60, car.spec.kind).mesh.scale.y).toBe(1);
  });

  it('Rocket Booster blows cars out of the way instead of crashing into them', () => {
    const car = parkCar(18);
    world.setRocket(true);
    driveFromTo(10, 14);
    expect(car.knocked).toBe(true);
    expect(car.body.linvel().y).toBeGreaterThan(3);
    // It cannot come down on the taxi while it flies
    expect(car.body.collider(0).collisionGroups() & 0xffff & 1).toBe(0);
  });

  it.each([45, 111, 140])('Rocket Booster races through a queue at %d m/s as fast as down an empty street', (speed) => {
    const race = () => {
      drive(10, undefined, speed);
      rollOn(72 / speed);
      return vehicle.velocity.length();
    };
    world.setRocket(true);
    const emptyStreet = race();
    const queue = [40, 51, 62, 73].map((m) => parkCar(m));
    expect(race()).toBeCloseTo(emptyStreet, 0);
    expect(calls(ctx.addStyle).map(([, reason]) => reason)).toEqual(Array(4).fill('BLAST OFF'));
    expect(queue.every((car) => car.knocked)).toBe(true);
  });

  it('Monster Raxi also flattens wrecks, and kicks away what lies on its side', () => {
    const standing = parkCar(16);
    const lying = parkCar(30);
    physics.step(STEP);
    for (const car of [standing, lying]) car.knock(0, 0);
    lying.body.setRotation({ x: 0, y: 0, z: Math.SQRT1_2, w: Math.SQRT1_2 }, true);
    for (const car of [standing, lying]) car.updateWreck(STEP);
    world.setMonster(true);
    driveFromTo(10, 28);
    expect(standing.crushed).toBe(true);
    expect(lying.crushed).toBe(false);
    expect(lying.flying).toBe(true);
    expect(total(ctx.addCash)).toBe(3);
  });

  it('Yoink Magnet needs a car ahead and throws it over the roof', () => {
    expect(world.yoinkCarAhead()).toBe(false);
    const car = parkCar(35);
    expect(world.yoinkCarAhead()).toBe(true);
    const s = street();
    const v = car.body.linvel();
    expect(v.y).toBeGreaterThan(8);
    expect((v.x - vehicle.velocity.x) * s.dirX + (v.z - vehicle.velocity.z) * s.dirZ).toBeLessThan(-10);
  });

  it('Spring Fist waits until a crash is near', () => {
    const car = parkCar(35);
    expect(world.punchCarAhead()).toBe(false);
    drive(28);
    expect(world.punchCarAhead()).toBe(true);
    expect(car.flying).toBe(true);
    drive(10, undefined, 2);
    parkCar(16);
    expect(world.punchCarAhead(), 'at walking pace').toBe(false);
  });

  it('Spring Fist also clears away a car that was hit before', () => {
    const wreck = parkCar(17);
    wreck.knock(0, 0);
    expect(world.punchCarAhead()).toBe(true);
    expect(wreck.flying).toBe(true);
    expect(world.punchCarAhead(), 'while it is still in the air').toBe(false);
  });

  it('Bison Horns toss the rammed car, and the taxi drives on', () => {
    const rammed = parkCar(20);
    const next = parkCar(40);
    drive(20 - (rammed.spec.l + 4.87) * 0.5, undefined, 30);
    vehicle.capturePreStepVelocity();
    // The crash itself has stopped the taxi
    vehicle.body.setLinvel({ x: 0, y: 0, z: 0 }, true);
    vehicle.syncFromBody();
    world.ramThrough();
    expect(rammed.flying).toBe(true);
    expect(next.knocked).toBe(false);
    expect(vehicle.velocity.length()).toBeCloseTo(21, 0);
    rollOn(0.4);
    expect(vehicle.velocity.length()).toBeGreaterThan(17);
  });

  it('Borrowed Siren makes cars pull over and stop', () => {
    const car = parkCar(50);
    world.setSiren(true);
    const rng = new Rng(5);
    car.speed = 10;
    for (let i = 0; i < 90; i++) traffic.update(STEP, vehicle, 0, rng, false);
    expect(car.speed).toBeLessThan(1);
    expect(car.swerveOffset).toBeGreaterThan(0.4);
    world.setSiren(false);
    for (let i = 0; i < 180; i++) traffic.update(STEP, vehicle, 0, rng, false);
    expect(car.speed).toBeGreaterThan(3);
    expect(car.swerveOffset).toBe(0);
  });

  it('Borrowed Siren clears one-way streets too, where cars drive in the middle', () => {
    const s = street();
    const oneWay = (metres: number, kind: string) => {
      const car = parkCar(metres, kind, 0);
      car.edge = { ...s.edge, isOneWay: true };
      car.speed = 8;
      return car;
    };
    const clearOfTheTaxi = (car: TrafficCar) => {
      const right = (car.z - vehicle.currPosition.z) * s.dirX - (car.x - vehicle.currPosition.x) * s.dirZ;
      return Math.abs(right) - car.spec.w * 0.5 - 0.95;
    };
    const ahead = oneWay(70, 'sedan');
    const beside = oneWay(20, 'hatchback');
    drive(10, 2.6);
    const cleared = clearOfTheTaxi(beside);
    world.setSiren(true);
    const wait = (steps: number) => {
      for (let i = 0; i < steps; i++) traffic.update(STEP, vehicle, 0, new Rng(5), false);
    };
    wait(90);
    expect(ahead.speed + beside.speed).toBe(0);
    expect(clearOfTheTaxi(ahead)).toBeGreaterThan(0.4);
    expect(clearOfTheTaxi(beside), 'it must not cut across').toBeCloseTo(cleared, 1);
    drive(45, 2.6);
    wait(60);
    expect(beside.swerveOffset, 'after the taxi has passed').toBeGreaterThan(3);
  });

  it('Wormhole jumps along the street without losing speed, but never past the stop', () => {
    const s = street();
    stopAt = 50;
    expect(world.wormhole(150)).toBe(false);
    stopAt = null;
    const from = vehicle.currPosition.clone();
    const speed = vehicle.velocity.length();
    expect(world.wormhole(100)).toBe(true);
    const p = vehicle.currPosition;
    expect((p.x - from.x) * s.dirX + (p.z - from.z) * s.dirZ).toBeCloseTo(100, -1);
    expect(vehicle.velocity.length()).toBeCloseTo(speed, 0);
  });

  it('Pocket Ramp stands on the road for the wheels alone, then folds up', () => {
    world.dropRamp();
    physics.step(STEP);
    expect(world.ramp.standing).toBe(true);
    const { position } = world.ramp.group;
    const s = street();
    const top = { x: position.x + s.dirX * 6, y: position.y + 10, z: position.z + s.dirZ * 6 };
    const hit = physics.castRay(top, { x: 0, y: -1, z: 0 }, 20, WORLD_WHEEL_RAY_FILTER);
    expect(hit).not.toBeNull();
    for (let i = 0; i < 9 / STEP; i++) world.ramp.update(STEP, vehicle);
    physics.step(STEP);
    expect(world.ramp.standing).toBe(false);
    expect(physics.castRay(top, { x: 0, y: -1, z: 0 }, 20, WORLD_WHEEL_RAY_FILTER)).toBeNull();
  });

  it.each([5, 25, 60])('Pocket Ramp throws the taxi into the air at %i m/s, and it lands on its wheels', (speed) => {
    drive(10, undefined, speed);
    world.dropRamp();
    let highest = 0;
    let flight = 0;
    for (let i = 0; i < 6 / STEP; i++) {
      rollOn(STEP, 0.5);
      const p = vehicle.currPosition;
      highest = Math.max(highest, p.y - map.heightMap.sample(p.x, p.z));
      if (vehicle.wheels.every((wheel) => !wheel.grounded)) flight += STEP;
      else if (flight > 0.3) break;
    }
    expect(highest).toBeGreaterThan(2);
    expect(highest).toBeLessThan(7);
    expect(flight).toBeGreaterThan(0.5);
    expect(flight).toBeLessThan(2);
    expect(vehicle.upDir.y).toBeGreaterThan(0.95);
  });

  it('the convoy follows in line, and ducks that are lost fly off', () => {
    world.convoy.setSize(3, true, vehicle);
    for (let m = 10; m < 60; m += 0.3) {
      drive(m);
      world.convoy.update(STEP, vehicle);
    }
    const places = world.convoy.places;
    expect(places).toHaveLength(4);
    const s = street();
    const behind = places.map((f) => (vehicle.currPosition.x - f.x) * s.dirX + (vehicle.currPosition.z - f.z) * s.dirZ);
    expect(behind[0]).toBeGreaterThan(3);
    for (let i = 1; i < behind.length; i++) expect(behind[i] - behind[i - 1]).toBeGreaterThan(0.8);
    world.convoy.setSize(1, true, vehicle);
    expect(world.convoy.places).toHaveLength(2);
    expect(world.convoy.group.children).toHaveLength(4);
    for (let i = 0; i < 3 / STEP; i++) world.convoy.draw(STEP, 1, 10);
    expect(world.convoy.group.children).toHaveLength(2);
  });

  it('Smoke Screen leaves clouds behind the taxi, which clear some seconds later', () => {
    const { dirX, dirZ } = street();
    world.setSmoke(true);
    driveFromTo(10, 40);
    const poured = police.eyes.clouds.length;
    expect(poured).toBeGreaterThan(8);
    for (const { x, z } of police.eyes.clouds) {
      const ahead = (x - vehicle.currPosition.x) * dirX + (z - vehicle.currPosition.z) * dirZ;
      expect(ahead).toBeLessThan(-2);
    }
    world.setSmoke(false);
    driveFromTo(41, 60);
    expect(police.eyes.clouds).toHaveLength(poured);
    for (let i = 0; i < 7 / STEP; i++) world.update(STEP, ctx);
    expect(police.eyes.clouds).toHaveLength(0);
  });

  it('Oil Slick wrecks those who drive into it once each, but nobody who creeps or comes too late', () => {
    drive(40);
    world.spillOil();
    const fast = parkCar(35);
    const slow = parkCar(36, 'hatchback');
    fast.speed = 12;
    slow.speed = 1;
    for (let i = 0; i < 10; i++) world.update(STEP, ctx);
    expect(wrecked).toEqual([fast.id]);
    expect(fast.knocked).toBe(true);
    for (let i = 0; i < 15 / STEP; i++) world.update(STEP, ctx);
    slow.speed = 12;
    world.update(STEP, ctx);
    expect(wrecked).toEqual([fast.id]);
  });

  it('Box of Doughnuts: one box for every police car that is hungry, and none without a chase', () => {
    parkCar(24, 'police');
    drive(40);
    expect(world.throwDoughnuts()).toBe(false);
    police.call();
    const options = { pace: 1, disguised: false, traits: { fine: 1, patience: 1, notice: 1 } };
    for (let i = 0; i < 4; i++) police.update(STEP, options);
    const [first] = police.cars;
    expect(world.throwDoughnuts()).toBe(true);
    expect(first.peckish).toBe(true);
    expect(world.throwDoughnuts(), 'nobody else is hungry').toBe(false);

    // Another one joins them, and the first box is still there for the first one
    parkCar(18, 'police');
    for (let i = 0; i < 13 / STEP && police.cars.length < 2; i++) police.update(STEP, options);
    expect(police.cars).toHaveLength(2);
    if (!first.peckish) first.tempt({ x: first.car.x, z: first.car.z, seconds: 5 });
    expect(world.throwDoughnuts()).toBe(true);
    expect(police.cars.every(({ peckish }) => peckish)).toBe(true);
    expect(world.doughnuts.filter(({ place }) => place).length).toBe(2);
    world.reset();
    expect(world.doughnuts.some(({ place }) => place)).toBe(false);
  });

  it('leaves nothing behind when a new shift starts', () => {
    stopAt = 180;
    world.setSmoke(true);
    driveFromTo(5, 10);
    world.layCoins(12);
    world.layGates(2);
    world.bowl();
    world.dropRamp();
    world.setSiren(true);
    world.setRocket(true);
    world.convoy.setSize(4, true, vehicle);
    world.reset();
    expect(world.coins.left + world.gates.left + world.convoy.places.length).toBe(0);
    expect(world.ball.rolling || world.ramp.standing || world.sirenOn || world.rocketOn).toBe(false);
    expect(traffic.sirenRadius).toBe(0);
    expect(police.eyes.clouds).toHaveLength(0);
    world.update(STEP, ctx);
    expect(police.eyes.clouds, 'the tap is shut as well').toHaveLength(0);
  });
});

describe('RouteLine', () => {
  const line = new RouteLine([{ x: 0, z: 0 }, { x: 0, z: 0.1 }, { x: 30, z: 0 }, { x: 30, z: 40 }]);

  it('finds the place and the direction at any distance', () => {
    expect(line.length).toBeCloseTo(70);
    expect(line.at(10)).toMatchObject({ x: 10, z: 0, dirX: 1, dirZ: 0 });
    expect(line.at(50)).toMatchObject({ x: 30, z: 20, dirX: 0, dirZ: 1 });
    expect(line.at(500)).toMatchObject({ x: 30, z: 40 });
  });

  it('keeps to the lane of the other cars, also on main roads with two lanes one way', () => {
    const offsetOn = (edge: Partial<RoadEdge>) => {
      const road = { edge: { lanesPerDir: 1, roadType: 'street', ...edge }, halfWidth: edge.width! / 2 };
      return laneOffset({ graph: { projectPoint: () => road } } as unknown as MapDefinition, { x: 0, z: 0, dirX: 0, dirZ: -1 });
    };
    expect(offsetOn({ width: 8 })).toBe(2);
    expect(offsetOn({ width: 6, isOneWay: true })).toBe(0);
    const mainRoad = { width: 10, lanesPerDir: 1, isOneWay: true, roadType: 'avenue' as const };
    expect(offsetOn(mainRoad)).toBeCloseTo(computeCarLaneOffset(mainRoad, 0));
    expect(offsetOn(mainRoad)).toBeGreaterThan(1.5);
    expect(offsetOn({ width: 6, isShortcut: true })).toBe(0);
  });

  it('leaves a one-way street at its far end, even if the crossing behind the taxi is closer', () => {
    const city = createMapDefinition();
    const street = city.graph.edges.find((e) => !e.isShortcut && !e.isRoundabout && e.length > 80)!;
    const a = city.graph.getNode(street.from)!;
    const b = city.graph.getNode(street.to)!;
    const taxi = { x: a.x + (b.x - a.x) * 0.2, z: a.z + (b.z - a.z) * 0.2 };
    const behind = city.graph.getNode(city.graph.adjacency.get(a.id)!.find(({ to }) => to !== b.id)!.to)!;
    const ahead = () => {
      const { dirX, dirZ } = lineToStop(city, taxi, behind, false).at(5);
      return dirX * (b.x - a.x) + dirZ * (b.z - a.z);
    };
    expect(ahead()).toBeLessThan(0);
    street.isOneWay = true;
    expect(ahead()).toBeGreaterThan(0);
  });

  it('knows how far along a point beside it is', () => {
    expect(line.nearest(12, 3)).toMatchObject({ at: 12, off: 3 });
  });
});

describe('Stunts', () => {
  it('a barrel roll goes sideways over the traffic and ends on the wheels', () => {
    const physics = new PhysicsWorld();
    const vehicle = new ArcadeVehicle(
      physics,
      new VehicleStats(new StatSystem()),
      new HeightMap(600, 12, () => 0),
      new THREE.Vector3(0, 1, 0),
      0
    );
    const input = createEmptyInputState();
    const step = (seconds: number) => {
      for (let i = 0; i < Math.round(seconds / STEP); i++) {
        vehicle.step(STEP, input, { allowControl: false, boost: null });
        physics.step(STEP);
        vehicle.syncFromBody();
      }
    };
    step(1);
    vehicle.barrelRoll(1);
    step(BARREL_ROLL_TIME / 2);
    expect(vehicle.isAboveTraffic).toBe(true);
    expect(vehicle.rollProgress).toBeGreaterThan(0.4);
    step(2);
    expect(vehicle.isAboveTraffic).toBe(false);
    expect(vehicle.currPosition.x).toBeGreaterThan(2);
    expect(vehicle.upDir.y).toBeGreaterThan(0.99);
  });
});

describe('Money and combos', () => {
  it('borrowed cash can be spent but is not earned', () => {
    const wallet = new Wallet();
    const earned = wallet.totalEarned;
    expect(wallet.lend(250)).toBe(250);
    expect(wallet.balance).toBe(250);
    expect(wallet.totalEarned).toBe(earned);
  });

  it('a Disco Ball keeps style combos alive for longer and lets them climb higher', () => {
    const style = new StyleTracker();
    style.comboWindow = BALANCE.styleComboWindow * 3;
    style.comboMax = 5;
    for (let i = 0; i < 60; i++) style.addEvent('TEST', 10, 1, 'TEST');
    expect(style.comboMult).toBe(5);
    style.tick(BALANCE.styleComboWindow * 2);
    expect(style.comboMult).toBe(5);
    style.tick(BALANCE.styleComboWindow * 2);
    expect(style.comboMult).toBe(1);
  });
});
