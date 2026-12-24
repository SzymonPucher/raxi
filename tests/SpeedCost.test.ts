import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { GRAPHICS_PRESETS, reachAtSpeed } from '../src/core/config/graphics';
import { YELLOW_CLASSIC_CONFIG } from '../src/core/config/vehicle';
import { createEmptyInputState } from '../src/input/Actions';
import { CG } from '../src/physics/collisionGroups';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { StatSystem } from '../src/powers/StatSystem';
import { ArcadeVehicle, SWEEP_SPEED } from '../src/vehicle/ArcadeVehicle';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';

const DT = 1 / 60;
const WALL = { kind: 'building' } as const;

/** Drives at a house wall without any thickness. Returns how far the taxi gets past it. */
function ram(speed: number, yaw: number, gap: number): number {
  const physics = new PhysicsWorld();
  const taxi = new ArcadeVehicle(physics, new VehicleStats(new StatSystem()), new HeightMap(6000, 12, () => 0), new THREE.Vector3(0, 0.75, 0), yaw);
  physics.createStaticTrimesh(
    new Float32Array([-60, 0, -8 - gap, 60, 0, -8 - gap, 60, 4, -8 - gap, -60, 4, -8 - gap]),
    new Uint32Array([0, 1, 2, 0, 2, 3]),
    WALL,
    CG.STATIC_WORLD
  );
  taxi.body.setLinvel({ x: 0, y: 0, z: -speed }, true);
  let past = -Infinity;
  for (let i = 0; i < 40; i++) {
    taxi.step(DT, createEmptyInputState(), { allowControl: true, boost: null });
    taxi.capturePreStepVelocity();
    physics.step(DT);
    taxi.clampPostStepVelocity();
    taxi.syncFromBody();
    past = Math.max(past, -8 - gap - taxi.currPosition.z);
  }
  physics.dispose();
  return past;
}

describe('What driving fast costs', () => {
  beforeAll(async () => {
    await PhysicsWorld.initRapier();
  });

  it.each([36, 45, SWEEP_SPEED - 0.5, SWEEP_SPEED + 1, 85, 111, 140, YELLOW_CLASSIC_CONFIG.speedLimit])('never drives through a thin wall at %d m/s', (speed) => {
    for (const yaw of [0, 0.4, 0.8, 1.2, Math.PI / 2]) {
      for (const gap of [0, 0.2, 0.4, 0.6, 0.8]) expect(ram(speed, yaw, gap)).toBeLessThan(0);
    }
  });

  it('keeps houses and fences off the bodies, so that switching a few on or off does not touch them all', () => {
    const physics = new PhysicsWorld();
    const box = physics.createStaticBox(0, 1, 0, 1, 1, 1, WALL);
    const mesh = physics.createStaticTrimesh(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]), new Uint32Array([0, 1, 2]), WALL);
    expect(box.parent()).toBeNull();
    expect(mesh.parent()).toBeNull();
    physics.dispose();
  });

  it('shortens the view only at speed, smoothly, and and keeps drawing up to where the fog hides everything', () => {
    expect(reachAtSpeed(0)).toBe(1);
    expect(reachAtSpeed(25)).toBe(1);
    expect(reachAtSpeed(45)).toBeCloseTo(0.78);
    for (let v = 0; v < 60; v++) expect(reachAtSpeed(v) - reachAtSpeed(v + 1)).toBeLessThan(0.03);
    for (const preset of Object.values(GRAPHICS_PRESETS)) expect(preset.drawDistance).toBeGreaterThan(preset.fogFar);
  });
});
