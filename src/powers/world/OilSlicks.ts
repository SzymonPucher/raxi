import * as THREE from 'three';
import { effectMaterial } from '../../fx/effectMaterial';
import type { TrafficCar } from '../../traffic/TrafficCar';

/** Metres from the middle of a puddle to its edge */
export const OIL_RADIUS = 3.4;
const LIFE = 14;
const SQUARES = 8;
/** An echo and a spare charge can follow right behind */
const MOST = 3;
/** Whoever creeps across it stays in control, in m/s */
const TOO_SLOW = 3;

interface Puddle {
  mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  uniforms: { age: THREE.IUniform<number>; seed: THREE.IUniform<number> };
  x: number;
  z: number;
  /** Those it has already caught */
  caught: Set<TrafficCar>;
}

/** Puddles of oil on the road, each of which sends every car into a spin once. */
export class OilSlicks {
  public readonly group = new THREE.Group();
  private readonly puddles: Puddle[];
  private next = 0;

  constructor(private readonly groundAt: (x: number, z: number) => number) {
    this.puddles = Array.from({ length: MOST }, () => this.createPuddle());
    this.group.add(...this.puddles.map(({ mesh }) => mesh));
  }

  private createPuddle(): Puddle {
    const geometry = new THREE.PlaneGeometry(1, 1, SQUARES, SQUARES);
    const uniforms = { age: { value: LIFE }, seed: { value: 0 } };
    const material = effectMaterial({
      vertex: /* glsl */ `
        varying vec2 vUv;
        varying vec3 vEye;
        void main() {
          vUv = uv;
          vEye = cameraPosition - position;
          gl_Position = projectionMatrix * nearer(viewMatrix * vec4(position, 1.0), 0.5);
        }`,
      fragment: /* glsl */ `
        uniform float age;
        uniform float seed;
        varying vec2 vUv;
        varying vec3 vEye;
        vec4 shade() {
          vec2 p = vUv * 2.0 - 1.0;
          float spread = 1.0 - pow(1.0 - min(1.0, age / 0.45), 3.0);
          float r = length(p) / max(0.05, spread);
          vec2 way = normalize(p + 1e-4);
          // Runs out into fingers
          float edge = 0.7 + 0.24 * noise(way * 2.3 + seed * 31.0) + 0.06 * noise(way * 7.0 + seed * 13.0);
          float inside = smoothstep(edge, edge - 0.05, r);
          float film = fbm(p * 2.2 + seed * 17.0);
          vec3 rainbow = 0.5 + 0.5 * cos(6.28318 * (film * 2.4 + r * 0.8 + vec3(0.0, 0.33, 0.67)));
          float flat_ = 1.0 - normalize(vEye).y;
          // Black, with a thin film of colours and a little of the sky where one looks along it
          vec3 color = vec3(0.003, 0.003, 0.005);
          color += rainbow * 0.05 * smoothstep(0.48, 0.66, film);
          color += vec3(0.07, 0.10, 0.14) * flat_ * flat_ * smoothstep(0.35, 0.7, noise(p * 3.1 + seed * 9.0));
          float gone = smoothstep(0.0, 1.5, ${LIFE.toFixed(1)} - age);
          return vec4(color, inside * 0.94 * gone);
        }`,
      uniforms,
      glow: 0,
    });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.visible = false;
    mesh.renderOrder = 1;
    return { mesh, uniforms, x: 0, z: 0, caught: new Set() };
  }

  spill(x: number, z: number): void {
    const puddle = this.puddles[this.next];
    this.next = (this.next + 1) % MOST;
    Object.assign(puddle, { x, z });
    puddle.caught.clear();
    puddle.uniforms.age.value = 0;
    puddle.uniforms.seed.value = Math.random();
    const position = puddle.mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
    const turn = Math.random() * Math.PI;
    for (let i = 0; i < position.count; i++) {
      const u = ((i % (SQUARES + 1)) / SQUARES) * 2 - 1;
      const v = (Math.floor(i / (SQUARES + 1)) / SQUARES) * 2 - 1;
      const px = x + (u * Math.cos(turn) + v * Math.sin(turn)) * OIL_RADIUS;
      const pz = z + (v * Math.cos(turn) - u * Math.sin(turn)) * OIL_RADIUS;
      position.setXYZ(i, px, this.groundAt(px, pz) + 0.05, pz);
    }
    position.needsUpdate = true;
    puddle.mesh.visible = true;
  }

  clear(): void {
    for (const { mesh, uniforms, caught } of this.puddles) {
      uniforms.age.value = LIFE;
      caught.clear();
      mesh.visible = false;
    }
  }

  /** Returns the cars that have just driven into one. */
  update(dt: number, cars: readonly TrafficCar[]): TrafficCar[] {
    const slipping: TrafficCar[] = [];
    for (const { mesh, uniforms, x, z, caught } of this.puddles) {
      if (!mesh.visible) continue;
      uniforms.age.value += dt;
      if (uniforms.age.value >= LIFE) {
        mesh.visible = false;
        continue;
      }
      for (const car of cars) {
        if (!car.active || car.crushed || car.flying || car.frozenFor > 0 || caught.has(car)) continue;
        const reach = OIL_RADIUS * 0.8 + car.spec.w * 0.5;
        if ((car.x - x) ** 2 + (car.z - z) ** 2 > reach * reach || Math.abs(car.speed) < TOO_SLOW) continue;
        caught.add(car);
        slipping.push(car);
      }
    }
    return slipping;
  }
}
