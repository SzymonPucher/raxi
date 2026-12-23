import * as THREE from 'three';
import { effectMaterial } from '../../fx/effectMaterial';
import { buildPowerModel } from '../../vehicle/PowerModels';

const CHUTE_OPENS = 0.85;

/** Ejector Seat: out through the roof, then down to the stop on a parachute. */
export class Ejection {
  public readonly group = new THREE.Group();
  private readonly seat = buildPowerModel('road_ejected_passenger');
  private readonly chute = buildPowerModel('road_parachute');
  private readonly velocity = new THREE.Vector3();
  private readonly target = new THREE.Vector3();
  private age = -1;

  constructor(private readonly groundAt: (x: number, z: number) => number) {
    this.group.add(this.seat, this.chute);
    this.group.visible = false;
  }

  launch(from: THREE.Vector3, carVelocity: THREE.Vector3, stopX: number, stopZ: number): void {
    this.group.position.copy(from);
    // Rises above the taxi at the same pace, so that the driver can watch it go
    this.velocity.copy(carVelocity).setY(11.5);
    this.target.set(stopX, this.groundAt(stopX, stopZ), stopZ);
    this.age = 0;
    this.group.visible = true;
  }

  clear(): void {
    this.age = -1;
    this.group.visible = false;
  }

  /** True while the rocket under the seat still burns. */
  get thrusting(): boolean {
    return this.age >= 0 && this.age < 0.45;
  }

  draw(dt: number): void {
    if (this.age < 0) return;
    this.age += dt;
    const p = this.group.position;
    const open = Math.max(0, Math.min(1, (this.age - CHUTE_OPENS) / 0.35));
    if (open <= 0) {
      this.velocity.y -= 15 * dt;
      this.seat.rotation.x += dt * 5;
    } else {
      // Glides towards the stop and sinks gently
      const steer = Math.min(1, dt * 2.2);
      const reach = Math.max(0.6, (p.y - this.target.y) / 5);
      this.velocity.x += ((this.target.x - p.x) / reach - this.velocity.x) * steer;
      this.velocity.z += ((this.target.z - p.z) / reach - this.velocity.z) * steer;
      this.velocity.y += (-5 - this.velocity.y) * Math.min(1, dt * 5);
      this.seat.rotation.x *= Math.max(0, 1 - dt * 6);
      this.group.rotation.z = Math.sin(this.age * 2.4) * 0.16;
    }
    p.addScaledVector(this.velocity, dt);
    this.chute.visible = open > 0;
    this.chute.scale.set(open, Math.min(1, open * 1.6), open);
    if (p.y > this.groundAt(p.x, p.z) + 0.3 && this.age < 9) return;
    this.clear();
  }
}

/** Tractor Beam: the passenger floats up a cone of light and into the saucer on the roof. */
export class TractorBeam {
  public readonly group = new THREE.Group();
  private readonly figure = buildPowerModel('road_beamed_passenger', false);
  private readonly cone: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly from = new THREE.Vector3();
  private readonly up = new THREE.Vector3(0, 1, 0);
  private readonly axis = new THREE.Vector3();
  private age = -1;

  constructor(private readonly seconds = 0.8) {
    // Tip at the saucer (y = 0), one metre wide a metre further down
    const geometry = new THREE.CylinderGeometry(0.16, 1, 1, 20, 1, true);
    geometry.translate(0, -0.5, 0);
    this.cone = new THREE.Mesh(
      geometry,
      effectMaterial({
        fragment: /* glsl */ `
          uniform float time;
          uniform float power;
          varying vec2 vUv;
          vec4 shade() {
            float rings = 0.55 + 0.45 * sin(vUv.y * 40.0 - time * 26.0);
            return vec4(mix(vec3(0.25, 1.0, 0.45), vec3(0.9, 1.0, 0.8), rings * 0.5), (0.22 + 0.3 * rings) * power);
          }`,
        glow: 0.6,
        side: THREE.DoubleSide,
        uniforms: { time: { value: 0 }, power: { value: 0 } },
      })
    );
    this.cone.renderOrder = 5;
    this.group.add(this.cone, this.figure);
    this.group.visible = false;
  }

  lift(x: number, y: number, z: number): void {
    this.from.set(x, y, z);
    this.age = 0;
    this.group.visible = true;
  }

  clear(): void {
    this.age = -1;
    this.group.visible = false;
  }

  /** `saucer` is where the passenger has to go. */
  draw(dt: number, saucer: THREE.Vector3): void {
    if (this.age < 0) return;
    this.age += dt;
    const t = this.age / this.seconds;
    if (t >= 1) {
      this.clear();
      return;
    }
    const ease = t * t * (3 - 2 * t);
    this.figure.position.lerpVectors(this.from, saucer, ease);
    this.figure.position.y += Math.sin(ease * Math.PI) * 2.2;
    this.figure.rotation.y = this.age * 9;
    this.figure.scale.setScalar(1 - ease * 0.85);
    this.cone.position.copy(saucer);
    this.axis.subVectors(saucer, this.figure.position);
    const length = this.axis.length();
    this.cone.quaternion.setFromUnitVectors(this.up, this.axis.normalize());
    this.cone.scale.set(1.15 * (1 - ease * 0.6), Math.max(0.1, length), 1.15 * (1 - ease * 0.6));
    const { uniforms } = this.cone.material;
    uniforms.time.value = this.age;
    uniforms.power.value = Math.min(1, Math.min(t, 1 - t) * 7);
  }
}
