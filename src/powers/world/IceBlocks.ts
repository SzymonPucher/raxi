import * as THREE from 'three';
import { TrafficManager } from '../../traffic/TrafficManager';
import { mergedPowerGeometry } from '../../vehicle/PowerModels';

const CAPACITY = 48;

/** Clear ice around everything that Deep Freeze has stopped. */
export class IceBlocks {
  public readonly mesh: THREE.InstancedMesh;
  private readonly dummy = new THREE.Object3D();
  private readonly grown = new Map<number, number>();

  constructor() {
    const material = new THREE.MeshPhongMaterial({
      color: 0xa6e4ff,
      emissive: 0x1d5a78,
      specular: 0xffffff,
      shininess: 150,
      transparent: true,
      opacity: 0.6,
      flatShading: true,
      depthWrite: false,
    });
    const geometry = mergedPowerGeometry('road_ice_block') ?? new THREE.BoxGeometry(1, 1, 1);
    this.mesh = new THREE.InstancedMesh(geometry, material, CAPACITY);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    this.mesh.renderOrder = 2;
  }

  clear(): void {
    this.grown.clear();
    this.mesh.count = 0;
  }

  draw(dt: number, traffic: TrafficManager): void {
    let n = 0;
    for (const car of traffic.everyone) {
      if (!car.active || car.frozenFor <= 0) {
        this.grown.delete(car.id);
        continue;
      }
      if (n >= CAPACITY) break;
      const age = (this.grown.get(car.id) ?? 0) + dt;
      this.grown.set(car.id, age);
      // Snaps up around the car, and trembles just before it thaws
      const t = Math.min(1, age / 0.28);
      const size = 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2;
      const tremble = car.frozenFor < 0.8 ? Math.sin(car.frozenFor * 70) * 0.02 : 0;
      this.dummy.position.copy(car.mesh.position);
      this.dummy.position.y += 0.06;
      this.dummy.quaternion.copy(car.mesh.quaternion);
      this.dummy.scale.set(
        (car.spec.w + 0.5) * size * (1 + tremble),
        (car.spec.h + 0.4) * size,
        (car.spec.l + 0.55) * size * (1 - tremble)
      );
      this.dummy.updateMatrix();
      this.mesh.setMatrixAt(n++, this.dummy.matrix);
    }
    this.mesh.count = n;
    if (n > 0) this.mesh.instanceMatrix.needsUpdate = true;
  }
}
