import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { YELLOW_CLASSIC_CONFIG } from '../src/core/config/vehicle';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import { TrafficCar, TrafficMotorVehicleKind, VEHICLE_SPECS } from '../src/traffic/TrafficCar';
import { VEHICLE_MODEL_NAMES, getVehicleModel, registerVehicleModels } from '../src/vehicle/VehicleModels';

const TRAFFIC_MODELS = VEHICLE_MODEL_NAMES.filter((n) => n !== 'taxi') as Array<TrafficMotorVehicleKind | 'bus_czernica'>;

function bodyBounds(name: (typeof VEHICLE_MODEL_NAMES)[number]): THREE.Box3 {
  const box = new THREE.Box3();
  for (const geo of getVehicleModel(name)!.parts.values()) {
    geo.computeBoundingBox();
    box.union(geo.boundingBox!);
  }
  return box;
}

describe('Blender vehicle models', () => {
  beforeAll(async () => {
    await PhysicsWorld.initRapier();
    // Typed by hand because the project does not depend on @types/node.
    const fs = await vi.importActual<{ readFileSync(path: URL): Uint8Array }>('node:fs');
    const buffer = new Uint8Array(fs.readFileSync(new URL('../src/assets/models/vehicles.glb', import.meta.url))).buffer;
    registerVehicleModels(await new GLTFLoader().parseAsync(buffer, ''));
  });

  it('contains every vehicle with baked vertex colours and four wheels standing on the road', () => {
    for (const name of VEHICLE_MODEL_NAMES) {
      const model = getVehicleModel(name)!;
      for (const part of ['Paint', 'Details']) {
        expect(model.parts.get(part)?.attributes.color, `${name} ${part}`).toBeDefined();
      }
      expect(model.wheelCenters.length, name).toBe(4);
      for (const c of model.wheelCenters) expect(c.y, name).toBeCloseTo(model.wheelRadius, 2);
      expect(bodyBounds(name).min.y, name).toBeGreaterThan(0.05);
    }
  });

  it('keeps traffic models the size of their collision boxes, facing -Z', () => {
    for (const name of TRAFFIC_MODELS) {
      const spec = VEHICLE_SPECS[name === 'bus_czernica' ? 'bus' : name];
      const model = getVehicleModel(name)!;
      const paint = model.parts.get('Paint')!;
      paint.computeBoundingBox();
      const size = bodyBounds(name).getSize(new THREE.Vector3());
      expect(Math.abs(size.z - spec.l), `${name} length`).toBeLessThan(0.4);
      expect(Math.abs(paint.boundingBox!.max.x * 2 - spec.w), `${name} width`).toBeLessThan(0.4);
      expect(Math.abs(bodyBounds(name).max.y - spec.h), `${name} height`).toBeLessThan(0.35);
    }
  });

  it('fits the taxi to its wheels and collision box and exposes the parts the game drives', () => {
    const model = getVehicleModel('taxi')!;
    const cfg = YELLOW_CLASSIC_CONFIG;
    expect(model.wheelRadius).toBeCloseTo(cfg.wheelRadius, 2);
    for (const c of model.wheelCenters) {
      expect(Math.abs(c.z)).toBeCloseTo(cfg.wheelBaseHalfZ, 2);
      expect(Math.abs(c.x)).toBeLessThanOrEqual(cfg.trackHalfX);
    }
    // The collision box ends where the bumpers do
    const body = bodyBounds('taxi');
    expect(Math.abs(body.max.z - cfg.chassisLength / 2)).toBeLessThan(0.08);
    expect(Math.abs(body.min.z + cfg.chassisLength / 2)).toBeLessThan(0.08);
    const driven = ['Glass', 'Roof', 'BrakeLight', 'BlinkerLeft', 'BlinkerRight', 'Headlight', 'Reverse', 'Checker', 'Sign', 'Plate'];
    for (const part of driven) expect(model.parts.has(part), part).toBe(true);

    const centreX = (part: string) => {
      const geo = model.parts.get(part)!;
      geo.computeBoundingBox();
      return geo.boundingBox!.getCenter(new THREE.Vector3()).x;
    };
    expect(centreX('BlinkerLeft')).toBeLessThan(-0.5);
    expect(centreX('BlinkerRight')).toBeGreaterThan(0.5);
  });

  it('draws a traffic car in three calls and rolls its wheels forwards with road speed', () => {
    const physics = new PhysicsWorld();
    const car = new TrafficCar(1, 'sedan', physics);
    const wheels = car.mesh.children.find((c) => (c as THREE.InstancedMesh).isInstancedMesh) as THREE.InstancedMesh;
    expect(car.mesh.children.length).toBe(3);
    expect(wheels.count).toBe(4);

    const before = new THREE.Matrix4();
    const after = new THREE.Matrix4();
    const radius = getVehicleModel('sedan')!.wheelRadius;
    for (let i = 0; i < 4; i++) {
      car.speed = 0;
      car.updateAnimation(1 / 60);
      wheels.getMatrixAt(i, before);
      const centre = new THREE.Vector3().setFromMatrixPosition(before);
      const top = new THREE.Vector3(0, radius, 0).add(centre);
      const local = top.clone().applyMatrix4(before.clone().invert());
      car.speed = 6;
      car.updateAnimation(1 / 60);
      wheels.getMatrixAt(i, after);
      // The top of a rolling wheel moves towards the front of the car (-Z) by about speed * dt.
      const moved = local.applyMatrix4(after).z - top.z;
      expect(moved).toBeLessThan(-0.09);
      expect(moved).toBeGreaterThan(-0.11);
    }
    physics.dispose();
  });
});
