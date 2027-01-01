import * as THREE from 'three';
import { RIDE_CLEARANCE, VEHICLE_SPECS } from '../traffic/TrafficCar';
import type { TrafficCar } from '../traffic/TrafficCar';
import { ROAD_SURFACE_LIFT } from '../vehicle/VehicleModels';
import { effectMaterial } from './effectMaterial';

const BLUE = 0x1247ff;
const RED = 0xff1a1a;
/** Lights of the police car in vehicles.glb: metres to the right, above the road and to the back, metres across, colour */
const LAMPS = [
  { x: 0.3, y: 1.55, z: 0.2, size: 1.5, color: BLUE },
  { x: 0.55, y: 1.55, z: 0.2, size: 1.7, color: BLUE },
  { x: -0.33, y: 1.55, z: 0.2, size: 1.2, color: RED },
  { x: -0.53, y: 1.55, z: 0.2, size: 1.7, color: BLUE },
  { x: 0.33, y: 0.66, z: -2.3, size: 0.9, color: BLUE },
  { x: -0.33, y: 0.66, z: -2.3, size: 0.9, color: BLUE },
] as const;
/** Where the road is, seen from the middle of the car */
const ROAD = ROAD_SURFACE_LIFT - (VEHICLE_SPECS.police.h * 0.5 + RIDE_CLEARANCE);
/** More cars than that are never after the taxi */
const MOST_CARS = 16;
/** Seconds in which both sides have had their turn */
const PERIOD = 0.72;
/** Metres that the light reaches over the road */
const REACH = 8.5;

/** Two quick flashes at the beginning of the cycle, or `from` that point of it. */
const flash = (cycle: number, from: number): number => {
  const t = (cycle - from + 1) % 1;
  return t < 0.14 || (t > 0.2 && t < 0.34) ? 1 : 0;
};

/** The road is a big part of the picture: on that the light comes and goes softly. */
const sweep = (cycle: number, from: number): number => Math.max(0, Math.sin(((cycle - from + 1) % 1) * 2 * Math.PI)) ** 0.7;

/** The blue lights on police cars, and what they throw on the road around them. Two draw calls for all of them. */
export class Beacons {
  public readonly group = new THREE.Group();
  private readonly lights: THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly road: THREE.InstancedMesh<THREE.PlaneGeometry, THREE.ShaderMaterial>;
  private readonly position = this.attribute(MOST_CARS * LAMPS.length, 3);
  private readonly tint = this.attribute(MOST_CARS * LAMPS.length, 3);
  private readonly size = this.attribute(MOST_CARS * LAMPS.length, 1);
  /** How bright it is to the left and to the right of each car */
  private readonly sides = new THREE.InstancedBufferAttribute(new Float32Array(MOST_CARS * 2), 2);
  private readonly colors = LAMPS.map(({ color }) => new THREE.Color(color));
  private readonly place = new THREE.Vector3();
  private readonly matrix = new THREE.Matrix4();
  private time = 0;

  constructor() {
    const geometry = new THREE.BufferGeometry()
      .setAttribute('position', this.position)
      .setAttribute('tint', this.tint)
      .setAttribute('size', this.size);
    geometry.setDrawRange(0, 0);
    const uniforms = { halfHeight: { value: 400 } };
    this.lights = new THREE.Points(
      geometry,
      effectMaterial({
        vertex: /* glsl */ `
          attribute vec3 tint;
          attribute float size;
          uniform float halfHeight;
          varying vec4 vTint;
          void main() {
            vec4 eye = viewMatrix * vec4(position, 1.0);
            vTint = vec4(tint, smoothstep(0.8, 4.0, -eye.z));
            // In front of the glass it comes out of, and even far away never smaller than a few pixels
            gl_Position = projectionMatrix * nearer(eye, 0.7);
            gl_PointSize = max(8.0, size * projectionMatrix[1][1] * halfHeight / max(0.1, -eye.z));
          }`,
        fragment: /* glsl */ `
          varying vec4 vTint;
          vec4 shade() {
            vec2 p = gl_PointCoord * 2.0 - 1.0;
            float halo = max(0.0, 1.0 - length(p));
            float streak = exp(-abs(p.y) * 16.0) * max(0.0, 1.0 - abs(p.x));
            float light = halo * halo * halo * 1.5 + streak * streak * 0.8;
            return vec4(mix(vTint.rgb, vec3(1.0), smoothstep(0.75, 1.5, light) * 0.9), vTint.a * min(1.0, light * 1.25));
          }`,
        glow: 0.35,
        uniforms,
      })
    );
    const buffer = new THREE.Vector2();
    this.lights.onBeforeRender = (renderer) => {
      uniforms.halfHeight.value = renderer.getDrawingBufferSize(buffer).y * 0.5;
    };
    this.lights.renderOrder = 6;

    this.sides.setUsage(THREE.DynamicDrawUsage);
    const square = new THREE.PlaneGeometry(2 * REACH, 2 * REACH).rotateX(-Math.PI / 2);
    square.setAttribute('sides', this.sides);
    this.road = new THREE.InstancedMesh(
      square,
      effectMaterial({
        vertex: /* glsl */ `
          attribute vec2 sides;
          varying vec2 vAt;
          varying vec2 vSides;
          void main() {
            vAt = position.xz;
            vSides = sides;
            gl_Position = projectionMatrix * nearer(viewMatrix * instanceMatrix * vec4(position, 1.0), 0.6);
          }`,
        fragment: /* glsl */ `
          varying vec2 vAt;
          varying vec2 vSides;
          vec4 shade() {
            float reach = length(vAt);
            float aside = vAt.x / max(0.5, reach);
            float light = vSides.x * (0.3 + 0.7 * max(0.0, -aside)) + vSides.y * (0.3 + 0.7 * max(0.0, aside));
            light *= smoothstep(${REACH.toFixed(1)}, 1.5, reach);
            return vec4(0.06, 0.25, 1.0, light * 0.62);
          }`,
        glow: 0.6,
        uniforms: {},
      }),
      MOST_CARS
    );
    this.road.count = 0;
    this.road.renderOrder = 1;
    for (const object of [this.lights, this.road]) object.frustumCulled = false;
    this.group.add(this.lights, this.road);
  }

  private attribute(count: number, size: number): THREE.BufferAttribute {
    return new THREE.BufferAttribute(new Float32Array(count * size), size).setUsage(THREE.DynamicDrawUsage);
  }

  /** @param cars those that have their lights on, already where they are drawn in this frame */
  update(dt: number, cars: readonly TrafficCar[]): void {
    this.time += dt;
    let n = 0;
    let shown = 0;
    for (const car of cars) {
      if (shown === MOST_CARS) break;
      const { mesh } = car;
      // Not all of them in step
      const cycle = (this.time / PERIOD + car.id * 0.37) % 1;
      LAMPS.forEach(({ x, y, z, size }, i) => {
        // The grille answers the roof
        const turn = x > 0 === z > 0 ? 0 : 0.5;
        if (flash(cycle, turn) === 0) return;
        this.place.set(x, y + ROAD, z).applyQuaternion(mesh.quaternion).add(mesh.position);
        this.position.setXYZ(n, this.place.x, this.place.y, this.place.z);
        this.tint.setXYZ(n, this.colors[i].r, this.colors[i].g, this.colors[i].b);
        this.size.setX(n, size);
        n++;
      });
      this.place.set(0, ROAD + 0.06, 0).applyQuaternion(mesh.quaternion).add(mesh.position);
      this.matrix.makeRotationFromQuaternion(mesh.quaternion).setPosition(this.place);
      this.road.setMatrixAt(shown, this.matrix);
      // Nothing is left on the road of a car in the air, or on its side
      const near = car.upright ? 1 : 0;
      this.sides.setXY(shown, sweep(cycle, 0.5) * near, sweep(cycle, 0) * near);
      shown++;
    }
    this.lights.geometry.setDrawRange(0, n);
    this.road.count = shown;
    if (shown === 0) return;
    for (const a of [this.position, this.tint, this.size, this.sides, this.road.instanceMatrix]) a.needsUpdate = true;
  }
}
