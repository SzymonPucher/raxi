import * as THREE from 'three';

export interface DebrisOptions {
  color: number;
  /** Metres across */
  size: number;
  life: number;
  /** Flutters down like paper instead of falling like a stone */
  flutters?: boolean;
}

interface Piece {
  alive: boolean;
  age: number;
  life: number;
  size: number;
  flutters: boolean;
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  spin: THREE.Vector3;
  rotation: THREE.Euler;
}

const CAPACITY = 150;

/** A flat, jagged splinter about one metre across. */
function createSplinter(): THREE.BufferGeometry {
  const geometry = new THREE.IcosahedronGeometry(0.55, 0);
  const position = geometry.getAttribute('position');
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i);
    const y = position.getY(i);
    const z = position.getZ(i);
    const jag = 0.8 + 0.4 * Math.abs(Math.sin(x * 17.3 + y * 9.1 + z * 23.7));
    position.setXYZ(i, x * jag, y * 0.55 * jag, z * jag * 0.8);
  }
  geometry.computeVertexNormals();
  return geometry;
}

/** Ice, paper, feathers and splinters that fly about, bounce on the road and vanish. */
export class Debris {
  public readonly mesh: THREE.InstancedMesh;
  private readonly pool: Piece[];
  private next = 0;
  private readonly dummy = new THREE.Object3D();
  private readonly color = new THREE.Color();
  /** Height of the ground, set together with the town */
  public groundAt: (x: number, z: number) => number = () => 0;

  constructor() {
    this.pool = Array.from({ length: CAPACITY }, () => ({
      alive: false,
      age: 0,
      life: 1,
      size: 1,
      flutters: false,
      position: new THREE.Vector3(),
      velocity: new THREE.Vector3(),
      spin: new THREE.Vector3(),
      rotation: new THREE.Euler(),
    }));
    this.mesh = new THREE.InstancedMesh(createSplinter(), new THREE.MeshLambertMaterial(), CAPACITY);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    const white = new THREE.Color(0xffffff);
    for (let i = 0; i < CAPACITY; i++) this.mesh.setColorAt(i, white);
  }

  spawn(x: number, y: number, z: number, vx: number, vy: number, vz: number, options: DebrisOptions): void {
    const index = this.next;
    this.next = (this.next + 1) % CAPACITY;
    const p = this.pool[index];
    p.alive = true;
    p.age = 0;
    p.life = options.life * (0.8 + Math.random() * 0.4);
    p.size = options.size * (0.7 + Math.random() * 0.6);
    p.flutters = options.flutters ?? false;
    p.position.set(x, y, z);
    p.velocity.set(vx, vy, vz);
    p.spin.set((Math.random() - 0.5) * 16, (Math.random() - 0.5) * 16, (Math.random() - 0.5) * 16);
    p.rotation.set(Math.random() * 6, Math.random() * 6, 0);
    this.mesh.setColorAt(index, this.color.setHex(options.color));
    this.mesh.instanceColor!.needsUpdate = true;
  }

  /** Throws pieces out in all directions around a point. */
  burst(x: number, y: number, z: number, count: number, speed: number, up: number, options: DebrisOptions): void {
    for (let i = 0; i < count; i++) {
      const angle = Math.random() * Math.PI * 2;
      const v = speed * (0.3 + Math.random() * 0.9);
      this.spawn(
        x + Math.cos(angle) * 0.4,
        y,
        z + Math.sin(angle) * 0.4,
        Math.cos(angle) * v,
        up * (0.4 + Math.random() * 0.8),
        Math.sin(angle) * v,
        options
      );
    }
  }

  clear(): void {
    for (const p of this.pool) p.alive = false;
    this.mesh.count = 0;
  }

  update(dt: number): void {
    let used = 0;
    for (let i = 0; i < CAPACITY; i++) {
      const p = this.pool[i];
      if (p.alive) {
        p.age += dt;
        if (p.age >= p.life) p.alive = false;
      }
      if (!p.alive) {
        this.dummy.scale.setScalar(0);
        this.dummy.updateMatrix();
        this.mesh.setMatrixAt(i, this.dummy.matrix);
        continue;
      }
      used = i + 1;
      const air = p.flutters ? 1.9 : 0.25;
      p.velocity.y -= (p.flutters ? 5 : 17) * dt;
      p.velocity.multiplyScalar(Math.max(0, 1 - air * dt));
      p.position.addScaledVector(p.velocity, dt);
      const floor = this.groundAt(p.position.x, p.position.z) + 0.1;
      if (p.position.y < floor) {
        p.position.y = floor;
        p.velocity.set(p.velocity.x * 0.6, Math.abs(p.velocity.y) * 0.35, p.velocity.z * 0.6);
        p.spin.multiplyScalar(0.6);
      }
      p.rotation.x += p.spin.x * dt;
      p.rotation.y += p.spin.y * dt;
      p.rotation.z += p.spin.z * dt;
      const fade = Math.min(1, (p.life - p.age) * 4);
      this.dummy.position.copy(p.position);
      this.dummy.rotation.copy(p.rotation);
      this.dummy.scale.set(p.size * fade, p.size * fade * (p.flutters ? 0.12 : 1), p.size * fade);
      this.dummy.updateMatrix();
      this.mesh.setMatrixAt(i, this.dummy.matrix);
    }
    if (used > 0 || this.mesh.count > 0) this.mesh.instanceMatrix.needsUpdate = true;
    this.mesh.count = used;
  }
}
