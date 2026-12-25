import * as THREE from 'three';
import { TrafficCar } from '../../traffic/TrafficCar';
import { TrafficManager } from '../../traffic/TrafficManager';
import { buildPowerModel, mergedPowerGeometry, powerMaterials } from '../../vehicle/PowerModels';

/** Metres that count as a hit; the ball itself is smaller, so that it does not block the view of the road */
const RADIUS = 0.75;
const BALL = 0.52;
/** Size of the model in Blender */
const MODELLED = 0.75;
const CHAIN = 3.9;
const LINKS = 7;
/** Seconds the chain takes to run out and to come back in */
const REEL_OUT = 0.35;
const REEL_IN = 0.5;
/** How hard the ball swings from side to side, m/s² */
const SWING = 46;

/** A ball on a chain behind the taxi. It only comes out while the taxi drifts. */
export class WreckingBall {
  public readonly group = new THREE.Group();
  /** 0 = in its box on the taxi, 1 = the whole chain is out */
  public out = 0;
  public readonly at = new THREE.Vector3();
  private readonly velocity = new THREE.Vector3();
  private readonly hitch = new THREE.Vector3();
  private readonly along = new THREE.Vector3();
  private readonly ball = new THREE.Group();
  private readonly chain: THREE.InstancedMesh | null;
  private readonly link = new THREE.Object3D();
  private time = 0;

  constructor(
    private readonly groundAt: (x: number, z: number) => number,
    private readonly traffic: TrafficManager
  ) {
    this.ball.add(buildPowerModel('road_wrecking_ball'));
    const geometry = mergedPowerGeometry('road_chain_link');
    this.chain = geometry && new THREE.InstancedMesh(geometry, powerMaterials().Metal, LINKS);
    this.group.add(this.ball);
    if (this.chain) {
      this.chain.frustumCulled = false;
      this.group.add(this.chain);
    }
    this.group.visible = false;
  }

  clear(): void {
    this.out = 0;
    this.group.visible = false;
  }

  /** One step. Returns the cars it met. */
  update(dt: number, drifting: boolean, hitch: THREE.Vector3, right: THREE.Vector3, taxi: THREE.Vector3): TrafficCar[] {
    if (!drifting && this.out === 0) return [];
    if (this.out === 0) {
      this.at.copy(hitch);
      this.velocity.copy(taxi);
      this.time = 0;
    }
    this.time += dt;
    this.hitch.copy(hitch);
    this.out = Math.max(0, Math.min(1, this.out + (drifting ? dt / REEL_OUT : -dt / REEL_IN)));
    this.velocity.addScaledVector(right, Math.cos(this.time * 5.5) * SWING * dt);
    this.at.addScaledVector(this.velocity, dt);
    this.at.y = this.groundAt(this.at.x, this.at.z) + BALL + 0.1;

    // The chain pulls it along as soon as it is tight
    const length = Math.max(0.5, CHAIN * this.out);
    this.along.subVectors(this.at, hitch).setY(0);
    const distance = this.along.length();
    if (distance > length) {
      this.along.multiplyScalar(1 / distance);
      this.at.x = hitch.x + this.along.x * length;
      this.at.z = hitch.z + this.along.z * length;
      const away = (this.velocity.x - taxi.x) * this.along.x + (this.velocity.z - taxi.z) * this.along.z;
      if (away > 0) this.velocity.addScaledVector(this.along, -away);
    }
    this.velocity.y = 0;
    this.velocity.multiplyScalar(Math.exp(-0.6 * dt));
    if (this.out < 0.3) return [];
    const area = { x: this.at.x, z: this.at.z, dirX: 0, dirZ: 1, halfWidth: RADIUS, halfLength: RADIUS };
    return this.traffic.touching(area, 0.35).filter((car) => !car.isCyclist);
  }

  draw(): void {
    this.group.visible = this.out > 0.02;
    if (!this.group.visible) return;
    this.ball.position.copy(this.at);
    this.ball.rotation.y = this.time * 2;
    this.ball.scale.setScalar((BALL / MODELLED) * Math.min(1, 0.4 + this.out));
    if (!this.chain) return;
    for (let i = 0; i < LINKS; i++) {
      const t = (i + 0.5) / LINKS;
      this.link.position.lerpVectors(this.hitch, this.at, t);
      this.link.position.y -= Math.sin(Math.PI * t) * 0.12;
      this.link.lookAt(this.at);
      this.link.rotateZ(i % 2 ? Math.PI / 2 : 0);
      this.link.updateMatrix();
      this.chain.setMatrixAt(i, this.link.matrix);
    }
    this.chain.instanceMatrix.needsUpdate = true;
  }
}
