import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Boost, YELLOW_CLASSIC_CONFIG } from '../src/core/config/vehicle';
import { createEmptyInputState, InputState } from '../src/input/Actions';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { STAT_POWERS } from '../src/powers/powers/stats';
import { StatSystem } from '../src/powers/StatSystem';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';

const DT = 1 / 60;
const TURBO = STAT_POWERS.find((p) => p.id === 'turbocharger')!;

interface Drive {
  /** km/h at the start */
  from?: number;
  turbo?: number;
  boost?: Boost;
  steer?: number;
  handbrake?: boolean;
}

interface Moment {
  t: number;
  kmh: number;
  y: number;
  lean: number;
  wheels: number;
}

function stats(turbo = 0): VehicleStats {
  const system = new StatSystem();
  system.setSource('turbo', TURBO.statMods!, turbo);
  return new VehicleStats(system);
}

/** Drives at full throttle on a flat plain and returns every step. */
function drive(seconds: number, { from = 0, turbo = 0, boost, steer = 0, handbrake = false }: Drive = {}): Moment[] {
  const physics = new PhysicsWorld();
  const taxi = new ArcadeVehicle(physics, stats(turbo), new HeightMap(16000, 12, () => 0), new THREE.Vector3(0, 0.6, 0));
  taxi.body.setLinvel({ x: 0, y: 0, z: -from / 3.6 }, true);
  const input: InputState = { ...createEmptyInputState(), throttle: 1, steer, handbrake };
  const moments: Moment[] = [];
  for (let t = DT; t <= seconds + 1e-6; t += DT) {
    taxi.step(DT, input, { allowControl: true, boost: boost ?? null });
    taxi.capturePreStepVelocity();
    physics.step(DT);
    taxi.clampPostStepVelocity();
    taxi.syncFromBody();
    moments.push({
      t,
      kmh: taxi.velocity.dot(taxi.forwardDir) * 3.6,
      y: taxi.currPosition.y,
      lean: Math.abs(THREE.MathUtils.radToDeg(Math.asin(taxi.rightDir.y))),
      wheels: taxi.wheels.filter((w) => w.grounded).length,
    });
  }
  physics.dispose();
  return moments;
}

const secondsTo = (kmh: number, how: Drive = {}) => drive(25, how).find((m) => m.kmh >= kmh)?.t ?? Infinity;
const speedAfter = (seconds: number, how: Drive) => drive(seconds, how).at(-1)!.kmh;

describe('How fast the taxi is', () => {
  beforeAll(async () => {
    await PhysicsWorld.initRapier();
  });

  it('takes 1.5 s to 50 km/h, 4 s to 100 km/h, 14 s to 200 km/h, and gets to 210 km/h', () => {
    expect(Math.abs(secondsTo(50) - 1.5)).toBeLessThan(0.1);
    expect(Math.abs(secondsTo(100) - 4.2)).toBeLessThan(0.3);
    expect(Math.abs(secondsTo(200) - 14.3)).toBeLessThan(0.6);
    const top = speedAfter(40, {});
    expect(top).toBeGreaterThan(207);
    expect(top).toBeLessThan(213);
  });

  it('pulls the harder the slower it is', () => {
    const marks = [0, 10, 20, 30, 40, 50].map((kmh) => (kmh ? secondsTo(kmh) : 0));
    const steps = marks.slice(1).map((t, i) => t - marks[i]);
    for (let i = 1; i < steps.length; i++) expect(steps[i]).toBeGreaterThan(steps[i - 1] - DT);
    expect(steps.at(-1)!).toBeGreaterThan(steps[0] * 1.4);
  });

  it('gains about 30 km/h and a lot of acceleration with every Turbocharger', () => {
    const tops = [0, 1, 2, 3].map((turbo) => speedAfter(30, { turbo }));
    const sprints = [0, 1, 2, 3].map((turbo) => secondsTo(100, { turbo }));
    for (let i = 1; i < 4; i++) {
      expect(Math.abs(tops[i] - tops[i - 1] - 30)).toBeLessThan(4);
      expect(sprints[i]).toBeLessThan(sprints[i - 1] * 0.8);
    }
  });

  it('gets 30% more top speed from Nitro and about 400 km/h from the Rocket', () => {
    expect(Math.abs(speedAfter(8, { boost: 'nitro' }) - 273)).toBeLessThan(5);
    expect(Math.abs(speedAfter(2.5, { boost: 'rocket', from: 210 }) - 400)).toBeLessThan(10);
  });

  it('adds the same speed and force with a boost, whatever else the taxi has', () => {
    for (const [boost, kmh, force] of [['surge', 31.5, 0.4], ['nitro', 63, 2], ['rocket', 190, 4]] as const) {
      for (const turbo of [0, 3]) {
        const [plain, boosted] = [stats(turbo).getEffective(null), stats(turbo).getEffective(boost)];
        expect((boosted.topSpeed - plain.topSpeed) * 3.6).toBeCloseTo(kmh);
        expect((boosted.engineForce - plain.engineForce) / YELLOW_CLASSIC_CONFIG.engineForce).toBeCloseTo(force);
      }
    }
  });

  it.each([0, 1, 3])('is faster after a Rocket than after a longer Nitro, with %d Turbochargers', (turbo) => {
    for (const from of [0, 100, 200]) {
      const rocket = speedAfter(2.5, { turbo, from, boost: 'rocket' });
      expect(rocket).toBeGreaterThan(speedAfter(3, { turbo, from, boost: 'nitro' }) * 1.15);
    }
  });

  it('never has a top speed above the limit', () => {
    const wild = new StatSystem();
    wild.setSource('everything', [{ stat: 'car.topSpeed', mul: 3 }]);
    expect(new VehicleStats(wild).getEffective('rocket').topSpeed).toBe(YELLOW_CLASSIC_CONFIG.speedLimit);
  });

  it.each([210, 273, 400, 600])('stays on its wheels and off its belly at %d km/h, whatever the steering does', (from) => {
    for (const how of [{}, { steer: 1 }, { steer: 0.4 }, { steer: 1, handbrake: true }]) {
      for (const m of drive(2, { from, boost: 'rocket', turbo: 3, ...how })) {
        expect(m.wheels).toBe(4);
        expect(m.lean).toBeLessThan(8);
        expect(m.y).toBeGreaterThan(0.45);
      }
    }
  });
});
