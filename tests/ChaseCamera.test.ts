import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ChaseCamera } from '../src/camera/ChaseCamera';
import { createEmptyInputState } from '../src/input/Actions';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { StatSystem } from '../src/powers/StatSystem';
import { ArcadeVehicle } from '../src/vehicle/ArcadeVehicle';
import { VehicleStats } from '../src/vehicle/VehicleStats';
import { HeightMap } from '../src/world/HeightMap';

const STEP = 1 / 60;

/**
 * Drives flat out in a straight line, drawing frames of the given lengths (ms) on top of the
 * 60 Hz physics exactly as Loop does. Returns how far ahead of the camera the taxi is drawn
 * in every frame once it is at top speed.
 */
function carDistances(frameMs: number[]): number[] {
  const physics = new PhysicsWorld();
  const vehicle = new ArcadeVehicle(
    physics,
    new VehicleStats(new StatSystem()),
    new HeightMap(4000, 12, () => 0),
    new THREE.Vector3(0, 1, 0),
    0
  );
  const chase = new ChaseCamera(new THREE.PerspectiveCamera(), physics);
  chase.snapToVehicle(vehicle);
  const input = createEmptyInputState();
  input.throttle = 1;

  const pos = new THREE.Vector3();
  const quat = new THREE.Quaternion();
  const out: number[] = [];
  let accumulator = 0;
  let time = 0;
  for (let f = 0; time < 24; f++) {
    const dt = frameMs[f % frameMs.length] / 1000;
    time += dt;
    accumulator += dt;
    while (accumulator >= STEP) {
      vehicle.step(STEP, input, { allowControl: true, boostActive: false });
      physics.step(STEP);
      vehicle.syncFromBody();
      accumulator -= STEP;
    }
    const alpha = accumulator / STEP;
    chase.update(vehicle, alpha, dt, false);
    vehicle.getInterpolatedTransform(alpha, pos, quat);
    if (time > 20) out.push(pos.sub(chase.camera.position).length());
  }
  expect(vehicle.speed).toBeGreaterThan(40);
  physics.dispose();
  return out;
}

const spread = (d: number[]) => Math.max(...d) - Math.min(...d);

describe('Chase camera at top speed', () => {
  beforeAll(() => PhysicsWorld.initRapier());

  it.each([
    ['steady 60 Hz', [1000 / 60]],
    ['steady 144 Hz', [1000 / 144]],
    ['60 Hz with a dropped frame every so often', [16.67, 16.67, 16.67, 16.67, 33.33]],
    ['uneven frames', [8, 25, 14, 19, 11, 30, 16]],
  ])('keeps the taxi at a constant distance: %s', (_name, frames) => {
    const d = carDistances(frames);
    expect(spread(d)).toBeLessThan(0.01);
  });
});
