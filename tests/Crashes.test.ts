import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { CrashTime } from '../src/core/CrashTime';
import { createEmptyInputState } from '../src/input/Actions';
import { CG } from '../src/physics/collisionGroups';
import { CollisionContactEvent, PhysicsWorld } from '../src/physics/PhysicsWorld';
import { StatSystem } from '../src/powers/StatSystem';
import { Collision, Crashes } from '../src/traffic/Crashes';
import { TrafficCar, TrafficVehicleKind } from '../src/traffic/TrafficCar';
import { TrafficLights } from '../src/traffic/TrafficLights';
import { TrafficManager } from '../src/traffic/TrafficManager';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { Dents } from '../src/vehicle/Dents';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';
import { createMapDefinition } from '../src/world/mapData';

const DT = 1 / 60;

/** Right of the taxi and ahead of it in metres, which way it points (0 = the same way) and how fast it drives */
interface Placed {
  kind?: TrafficVehicleKind;
  right?: number;
  ahead: number;
  yaw?: number;
  speed?: number;
}

interface Circumstances {
  wall?: number;
  meshWall?: boolean;
  postX?: number;
  bulldozer?: boolean;
  seconds?: number;
  /** Looks at the cars at the end, while the physics is still there */
  after?: (cars: TrafficCar[]) => void;
}

/** The taxi on an endless flat square, rolling towards some cars, or towards a wall 20 m away turned by `wall`. */
function drive(speed: number, placed: Placed[], options: Circumstances = {}) {
  const { wall, meshWall, postX, bulldozer = false, seconds = 2, after } = options;
  const map = createMapDefinition();
  map.heightMap = new HeightMap(6000, 12, () => 0);
  const physics = new PhysicsWorld();
  const corners = new Float32Array([-300, 0, -300, 300, 0, -300, 300, 0, 300, -300, 0, 300]);
  physics.createStaticTrimesh(corners, new Uint32Array([0, 2, 1, 0, 3, 2]), { kind: 'ground' }, CG.GROUND);
  if (postX !== undefined) physics.createStaticBox(postX, 2, -20, 0.09, 2, 0.09, { kind: 'building' });
  if (wall !== undefined && meshWall) {
    const x = 40 * Math.cos(wall);
    const z = 40 * Math.sin(wall);
    const face = new Float32Array([-x, 0, z - 20, x, 0, -z - 20, x, 4, -z - 20, -x, 4, z - 20]);
    physics.createStaticTrimesh(face, new Uint32Array([0, 1, 2, 0, 2, 3]), { kind: 'building' }, CG.STATIC_WORLD);
  } else if (wall !== undefined) {
    physics.createStaticBox(0, 2, -20, 40, 2, 0.3, { kind: 'building' }, CG.STATIC_WORLD, wall);
  }
  const traffic = new TrafficManager(map, physics, new TrafficLights(map));
  const taxi = new ArcadeVehicle(physics, new VehicleStats(new StatSystem()), map.heightMap, new THREE.Vector3(0, 0.66, 0), 0);
  const crashes = new Crashes(physics, taxi, traffic);
  const cars = placed.map(({ kind = 'sedan', right = 0, ahead, yaw = 0, speed: v = 0 }) => {
    const car = traffic.everyone.find((c) => !c.active && c.spec.kind === kind)!;
    car.spawnOnEdge(map.graph.edges[0], true, 0, 0, right, car.spec.h / 2 + 0.04, -ahead, yaw);
    car.speed = v;
    return car;
  });
  taxi.body.setLinvel({ x: 0, y: 0, z: -speed }, true);
  taxi.syncFromBody();

  const collisions: Collision[] = [];
  const highest = cars.map(() => 0);
  let scrapes = 0;
  let spin = 0;
  let peakHeight = 0;
  for (let i = 0; i < 60 * seconds; i++) {
    for (const car of cars) {
      if (car.knocked) car.updateWreck(DT);
      else car.setKinematicPose(car.x + car.dirX * car.speed * DT, car.y, car.z + car.dirZ * car.speed * DT, car.yaw);
    }
    taxi.step(DT, createEmptyInputState(), { allowControl: true, boost: null });
    crashes.beforeStep(DT);
    const contacts: CollisionContactEvent[] = [];
    physics.step(DT, (contact) => contacts.push(contact));
    taxi.clampPostStepVelocity(contacts);
    taxi.syncFromBody();
    const report = crashes.afterStep(contacts, bulldozer);
    collisions.push(...report.collisions);
    scrapes += report.scrapes.length;
    peakHeight = Math.max(peakHeight, taxi.currPosition.y);
    const turn = taxi.body.angvel().y;
    if (Math.abs(turn) > Math.abs(spin)) spin = turn;
    cars.forEach((car, k) => (highest[k] = Math.max(highest[k], car.y - car.spec.h / 2)));
  }
  const result = { collisions, scrapes, spin, highest, peakHeight, cars, pace: Math.hypot(taxi.velocity.x, taxi.velocity.z), taxi };
  after?.(cars);
  physics.dispose();
  return result;
}

describe('Crashes', () => {
  beforeAll(() => PhysicsWorld.initRapier());

  it('leave cars alone that the taxi only passes closely', () => {
    const { collisions, cars, pace } = drive(28, [{ right: 2.3, ahead: 15, speed: 10 }], { seconds: 1.2 });
    expect(collisions).toEqual([]);
    expect(cars[0].knocked).toBe(false);
    expect(cars[0].struck).toBe(false);
    expect(pace).toBeCloseTo(drive(28, [], { seconds: 1.2 }).pace, 1);
  });

  it('do not happen behind a car that is just as fast', () => {
    const { collisions, cars } = drive(12, [{ ahead: 5.2, speed: 12 }], { seconds: 0.3 });
    expect(collisions).toEqual([]);
    expect(cars[0].struck).toBe(false);
  });

  it('count once, however long the two touch', () => {
    const { collisions } = drive(25, [{ ahead: 12 }]);
    expect(collisions.filter((hit) => !hit.by)).toHaveLength(1);
  });

  it('transfer momentum to a parked sedan without launching it or adding a second shove', () => {
    const hard = drive(30, [{ ahead: 14 }], { seconds: 0.5 });
    const hit = hard.collisions[0];
    expect(hit.show).toBeGreaterThan(0.5);
    expect(hard.highest[0]).toBeLessThan(0.2);
    expect(hard.cars[0].z).toBeLessThan(-15);
    // Similar masses leave the impact travelling at roughly half the incoming speed.
    expect(hard.pace).toBeGreaterThan(11);
    expect(hard.pace).toBeLessThan(16);
    expect(hit.joltA / hit.joltB).toBeCloseTo(1150 / 1200, 2);

    const gentle = drive(8, [{ ahead: 8 }]);
    expect(gentle.collisions[0].show).toBe(0);
    expect(gentle.highest[0]).toBeLessThan(0.3);
  });

  it('bring two similarly heavy cars to a near stop in an equal-speed head-on crash', () => {
    const { pace, highest, collisions } = drive(22, [{ ahead: 17, yaw: Math.PI, speed: 22 }], { seconds: 0.8 });
    expect(collisions[0].closing).toBeGreaterThan(40);
    expect(pace).toBeLessThan(3);
    expect(highest[0]).toBeLessThan(0.3);
  });

  it('spin the struck car in opposite directions when its front and rear quarters are hit', () => {
    const turn = (right: number) => {
      const { cars } = drive(30, [{ right, ahead: 14, yaw: Math.PI / 2 }], { seconds: 0.65 });
      return cars[0].dirZ;
    };
    expect(turn(1.9)).toBeLessThan(-0.5);
    expect(turn(-1.9)).toBeGreaterThan(0.5);
  });

  it('scrub off sideways slip and spin while the wheels keep rolling forward', () => {
    drive(0, [{ ahead: 12 }], {
      seconds: 0.1,
      after: ([car]) => {
        car.knock(3, -10);
        car.body.setAngvel({ x: 0, y: 1, z: 0 }, true);
        for (let i = 0; i < 90; i++) car.rollOnRoad(DT);
        expect(Math.abs(car.motion.vx)).toBeLessThan(0.1);
        expect(Math.abs(car.motion.spin)).toBeLessThan(0.1);
        expect(car.motion.vz).toBeCloseTo(-10, 2);
      },
    });
  });

  it('remember the impact direction when a fast bumper has already slid past a corner', () => {
    const { collisions, pace } = drive(55, [{ ahead: 14, right: 1.75 }], { seconds: 0.5 });
    expect(collisions).toHaveLength(1);
    expect(collisions[0].nx).toBeGreaterThan(0.6);
    expect(collisions[0].nz).toBeLessThan(-0.4);
    expect(pace).toBeGreaterThan(35);
  });

  it('hurt more with a bus than with a parked car', () => {
    const car = drive(25, [{ ahead: 14 }]).collisions[0];
    const bus = drive(25, [{ kind: 'bus', ahead: 18 }]).collisions[0];
    expect(bus.joltA).toBeGreaterThan(car.joltA * 1.2);
    expect(bus.joltB).toBeLessThan(car.joltB * 0.5);
  });

  it('with a corner turn the taxi, the same to both sides', () => {
    const left = drive(30, [{ right: -1.4, ahead: 14 }]);
    const right = drive(30, [{ right: 1.4, ahead: 14 }]);
    expect(Math.abs(left.spin)).toBeGreaterThan(0.5);
    expect(Math.sign(left.spin)).toBe(-Math.sign(right.spin));
    expect(left.spin + right.spin).toBeCloseTo(0, 0);
    // It is not possible to drive through the corner of a car
    for (const { collisions } of [left, right]) expect(collisions[0].joltA).toBeGreaterThan(2);
  });

  it('take place where the two touch', () => {
    const { collisions } = drive(20, [{ right: 1.2, ahead: 14 }]);
    const { x, z, nz } = collisions[0];
    expect(x).toBeGreaterThan(0.1);
    expect(x).toBeLessThan(1.1);
    expect(z).toBeLessThan(-9);
    expect(z).toBeGreaterThan(-13);
    expect(nz).toBeLessThan(-0.5);
  });

  it('pass on to the next cars, of which the taxi gets paid for a few', () => {
    const { collisions, cars } = drive(38, [{ ahead: 14 }, { ahead: 19.5 }, { ahead: 25 }, { ahead: 30.5 }]);
    const passedOn = collisions.filter((hit) => hit.by && hit.car);
    expect(passedOn.length).toBeGreaterThan(0);
    expect(cars[1].struck).toBe(true);
    const paid = passedOn.filter((hit) => hit.pileUp > 0);
    expect(paid.map((hit) => hit.pileUp)).toEqual(paid.map((_, i) => i + 2));
    expect(new Set(paid.map((hit) => hit.car)).size).toBe(paid.length);
    expect(paid.length).toBeLessThanOrEqual(3);
  });

  it('with a wall are only a scratch at a flat angle, and stop the taxi head-on', () => {
    const along = drive(25, [], { wall: Math.PI / 2 - 0.1 });
    expect(along.scrapes).toBeGreaterThan(0);
    expect(along.collisions).toEqual([]);
    expect(along.pace).toBeGreaterThan(drive(25, []).pace * 0.8);

    const headOn = drive(25, [], { wall: 0 });
    expect(headOn.collisions[0].car).toBeNull();
    expect(headOn.collisions[0].joltA).toBeGreaterThan(20);
    expect(headOn.taxi.currPosition.z).toBeGreaterThan(-20);
  });

  it.each([false, true])('slide along a diagonal wall in a single impact (mesh wall %s)', (meshWall) => {
    const { collisions, scrapes, taxi } = drive(55, [], { wall: Math.PI / 4, meshWall, seconds: 1.35 });
    expect(collisions).toHaveLength(1);
    expect(scrapes).toBeGreaterThan(0);
    expect(taxi.velocity.x).toBeGreaterThan(14);
    expect(Math.abs(taxi.velocity.x + taxi.velocity.z)).toBeLessThan(1);
  });

  it('stop at a wall at highway speed without bouncing up or backwards', () => {
    const { peakHeight, pace, taxi } = drive(55, [], { wall: 0, seconds: 1 });
    expect(peakHeight).toBeLessThan(0.9);
    expect(pace).toBeLessThan(2);
    expect(taxi.currPosition.z).toBeGreaterThan(-18);
  });

  it('dent the bumper at the post and turn around the contact point', () => {
    const { collisions, spin } = drive(30, [], { postX: 0.5 });
    expect(collisions[0].x).toBeCloseTo(0.5, 1);
    expect(collisions[0].y).toBeLessThan(1.5);
    expect(spin).toBeLessThan(-1);
  });

  it('with a cyclist always count', () => {
    const { collisions } = drive(12, [{ kind: 'cyclist', ahead: 8 }]);
    expect(collisions.some((hit) => hit.car?.isCyclist)).toBe(true);
    expect(collisions[0].joltA).toBeLessThan(2);
  });

  it('push harder with a Bulldozer Bumper', () => {
    const moved = (bulldozer: boolean) => -drive(18, [{ ahead: 10 }], { bulldozer }).cars[0].z;
    expect(moved(true)).toBeGreaterThan(moved(false) + 3);
  });

  it('leave nothing behind on a car that comes back as another one', () => {
    let dented = false;
    drive(30, [{ ahead: 14 }], {
      after: ([car]) => {
        const { dents } = car as unknown as { dents: Dents };
        car.dent(car.x, car.y, car.z, 0, -1, 1);
        dented = dents.any;
        car.smokeFor = 5;
        car.despawn();
        expect([car.struck, car.generation, car.pileUp, car.smokeFor, dents.any]).toEqual([false, 0, null, 0, false]);
      },
    });
    expect(dented).toBe(true);
  });
});

describe('Dents', () => {
  const at = new THREE.Vector3(0, 0, 1);
  const push = new THREE.Vector3(0, 0, -1);
  const box = () => new THREE.Mesh(new THREE.BoxGeometry(2, 1, 2, 12, 6, 12));
  const front = (mesh: THREE.Mesh) => {
    const home = box().geometry.attributes.position;
    for (let i = 0; i < home.count; i++) {
      if (Math.hypot(home.getX(i), home.getY(i), home.getZ(i) - 1) < 0.01) return mesh.geometry.attributes.position.getZ(i);
    }
    return NaN;
  };

  it('push the metal in where it is hit, and leave the other cars of that kind alone', () => {
    const mesh = box();
    const { geometry } = mesh;
    new Dents([mesh], 0.5).add(at, push, 0.3, 1);
    expect(front(mesh)).toBeLessThan(0.9);
    expect(mesh.geometry).not.toBe(geometry);
    expect(front(new THREE.Mesh(geometry))).toBe(1);
  });

  it('never get deeper than they may', () => {
    const mesh = box();
    const dents = new Dents([mesh], 0.5);
    for (let i = 0; i < 20; i++) dents.add(at, push, 0.3, 1);
    expect(front(mesh)).toBeGreaterThanOrEqual(0.499);
  });

  it('go out bit by bit, and in the end the car is as good as new', () => {
    const mesh = box();
    const { geometry } = mesh;
    const dents = new Dents([mesh], 0.5);
    dents.add(at, push, 0.3, 1);
    const deep = 1 - front(mesh);
    dents.mend(0.5);
    expect(1 - front(mesh)).toBeCloseTo(deep / 2, 4);
    dents.mend(0);
    expect(mesh.geometry).toBe(geometry);
    expect(dents.any).toBe(false);
  });
});

describe('The moment of a hard crash', () => {
  it('lasts less than half a second and does not come back at once', () => {
    const time = new CrashTime();
    expect(time.update(DT)).toBe(1);
    time.hold();
    expect(time.update(DT)).toBeLessThan(0.5);
    for (let t = 0; t < 0.4; t += DT) time.update(DT);
    expect(time.update(DT)).toBe(1);
    time.hold();
    expect(time.update(DT)).toBe(1);
    for (let t = 0; t < 6; t += DT) time.update(DT);
    time.hold();
    expect(time.update(DT)).toBeLessThan(0.5);
  });
});
