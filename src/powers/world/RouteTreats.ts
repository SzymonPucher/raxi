import * as THREE from 'three';
import { buildPowerModel, mergedPowerGeometry } from '../../vehicle/PowerModels';
import { MapDefinition } from '../../world/mapData';
import { RouteLine, laneOffset } from './RouteLine';

const MAX_COINS = 24;
const COIN_REACH = 2.9;
const COIN_HEIGHT = 1.05;
const COIN_SIZE = 1.35;
const VISIBLE_DISTANCE = 190;

interface Coin {
  x: number;
  y: number;
  z: number;
  /** Seconds since it was picked up, or -1 while it is still there */
  taken: number;
  /** Seconds since a magnet got hold of it, or -1 */
  pulled: number;
}

/** Seconds a coin takes to fly to the magnet */
const PULL_SECONDS = 0.35;

/** Coin Trail: gold coins along the taxi's own lane on the way to the stop. */
export class CoinTrail {
  public readonly group = new THREE.Group();
  private coins: Coin[] = [];
  private readonly mesh: THREE.InstancedMesh | null;
  private readonly dummy = new THREE.Object3D();
  private time = 0;

  constructor(private readonly map: MapDefinition) {
    const geometry = mergedPowerGeometry('road_coin');
    // Shines by itself: a mirror would only show the grey road
    const gold = new THREE.MeshPhongMaterial({ vertexColors: true, emissive: 0x8a5a00, specular: 0xffe9a0, shininess: 60 });
    this.mesh = geometry && new THREE.InstancedMesh(geometry, gold, MAX_COINS);
    if (!this.mesh) return;
    this.mesh.count = 0;
    this.mesh.frustumCulled = false;
    this.group.add(this.mesh);
  }

  lay(line: RouteLine, count: number): void {
    this.coins = [];
    const first = Math.min(40, line.length * 0.25);
    const last = line.length - 14;
    const n = Math.min(MAX_COINS, count, Math.floor((last - first) / 9) + 1);
    for (let i = 0; i < n; i++) {
      const p = line.at(first + ((last - first) * i) / Math.max(1, n - 1));
      const side = laneOffset(this.map, p);
      const x = p.x - p.dirZ * side;
      const z = p.z + p.dirX * side;
      this.coins.push({ x, y: this.map.heightMap.sample(x, z) + COIN_HEIGHT, z, taken: -1, pulled: -1 });
    }
  }

  clear(): void {
    this.coins = [];
  }

  get left(): number {
    return this.coins.reduce((n, c) => n + (c.taken < 0 ? 1 : 0), 0);
  }

  /** Returns how many coins the taxi picked up in this step. */
  collect(x: number, y: number, z: number, reach = COIN_REACH): number {
    let found = 0;
    for (const c of this.coins) {
      if (c.taken >= 0 || Math.abs(c.y - y) > 4.5) continue;
      if ((c.x - x) ** 2 + (c.z - z) ** 2 > reach * reach) continue;
      c.taken = 0;
      if (reach > COIN_REACH) c.pulled = 0;
      found++;
    }
    return found;
  }

  draw(dt: number, x: number, y: number, z: number): void {
    if (!this.mesh) return;
    this.time += dt;
    let shown = 0;
    for (let i = 0; i < this.coins.length; i++) {
      const c = this.coins[i];
      if (c.taken >= 0) c.taken += dt;
      if (c.taken > 0.35 || (c.x - x) ** 2 + (c.z - z) ** 2 > VISIBLE_DISTANCE * VISIBLE_DISTANCE) continue;
      if (c.pulled >= 0) {
        // Flies after the taxi, faster and faster
        c.pulled += dt;
        const pull = Math.min(1, (c.pulled / PULL_SECONDS) ** 2);
        c.x += (x - c.x) * pull;
        c.y += (y + 0.8 - c.y) * pull;
        c.z += (z - c.z) * pull;
      }
      const gone = Math.max(0, c.taken) / 0.35;
      this.dummy.position.set(c.x, c.y + Math.sin(this.time * 3 + i * 0.7) * 0.1 + (c.pulled < 0 ? gone * 2.4 : 0), c.z);
      this.dummy.rotation.set(0, this.time * (gone > 0 ? 16 : 3.2) + i * 0.45, 0);
      this.dummy.scale.setScalar(COIN_SIZE * (1 - gone * 0.75));
      this.dummy.updateMatrix();
      this.mesh.setMatrixAt(shown++, this.dummy.matrix);
    }
    this.mesh.count = shown;
    if (shown > 0) this.mesh.instanceMatrix.needsUpdate = true;
  }
}

interface Gate {
  x: number;
  z: number;
  dirX: number;
  dirZ: number;
  halfWidth: number;
  /** Which side of it the taxi was on in the last step: below 0 = still ahead */
  side: number;
  /** Seconds since the taxi drove through, or -1 */
  passed: number;
  root: THREE.Group;
  clock: THREE.Object3D;
  curtain: THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial>;
}

/** The light between the posts: stripes that run upwards, brighter at the edges. */
export function createCurtainMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
    uniforms: { time: { value: 0 }, burst: { value: 0 } },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: `
      uniform float time;
      uniform float burst;
      varying vec2 vUv;
      void main() {
        float edge = pow(abs(vUv.x * 2.0 - 1.0), 3.0);
        float stripe = smoothstep(0.35, 0.65, fract(vUv.y * 3.0 - time * 0.9 + abs(vUv.x - 0.5) * 1.6));
        float fade = 1.0 - vUv.y * 0.55;
        float light = (0.10 + 0.16 * stripe + 0.55 * edge) * fade * (1.0 - burst) + burst * (1.0 - burst) * 1.5;
        gl_FragColor = vec4(mix(vec3(0.15, 0.85, 1.0), vec3(0.45, 1.0, 0.6), burst) * light, 1.0);
        #include <colorspace_fragment>
      }`,
  });
}

/** Time Gates: arches across the street that hand out seconds. */
export class TimeGates {
  public readonly group = new THREE.Group();
  private gates: Gate[] = [];
  private time = 0;

  constructor(private readonly map: MapDefinition) {}

  lay(line: RouteLine, count: number): void {
    this.clear();
    // Too short a hop has no room for them
    if (line.length < 120) return;
    for (let i = 0; i < count; i++) {
      const p = line.at(line.length * ((i + 1) / (count + 1)) + 10);
      const road = this.map.graph.projectPoint(p.x, p.z, p.dirX, p.dirZ, 12);
      const halfWidth = Math.max(3.2, Math.min(8, (road?.halfWidth ?? 4) + 0.6));
      const root = new THREE.Group();
      for (const side of [-1, 1]) {
        const post = buildPowerModel('road_gate_post');
        post.position.x = side * halfWidth;
        root.add(post);
      }
      const banner = buildPowerModel('road_gate_banner');
      banner.scale.x = halfWidth;
      const clock = buildPowerModel('road_gate_clock');
      const curtain = new THREE.Mesh(new THREE.PlaneGeometry(halfWidth * 2, 4.3), createCurtainMaterial());
      curtain.position.y = 2.15;
      root.add(banner, clock, curtain);
      root.position.set(p.x, this.map.heightMap.sample(p.x, p.z), p.z);
      root.rotation.y = Math.atan2(-p.dirX, -p.dirZ);
      this.group.add(root);
      this.gates.push({ ...p, halfWidth, side: Number.NaN, passed: -1, root, clock, curtain });
    }
  }

  clear(): void {
    for (const g of this.gates) this.remove(g);
    this.gates = [];
  }

  private remove(g: Gate): void {
    this.group.remove(g.root);
    g.curtain.geometry.dispose();
    g.curtain.material.dispose();
  }

  get left(): number {
    return this.gates.reduce((n, g) => n + (g.passed < 0 ? 1 : 0), 0);
  }

  /** Returns how many gates the taxi drove through in this step. */
  pass(x: number, z: number): number {
    let count = 0;
    for (const g of this.gates) {
      if (g.passed >= 0) continue;
      const dx = x - g.x;
      const dz = z - g.z;
      const side = dx * g.dirX + dz * g.dirZ;
      const across = Math.abs(dz * g.dirX - dx * g.dirZ);
      // A jump of many metres is a wormhole, not a drive through the gate
      const crossed = side * g.side <= 0 && Math.abs(side - g.side) < 6;
      g.side = side;
      if (!crossed || across > g.halfWidth + 0.6) continue;
      g.passed = 0;
      count++;
    }
    return count;
  }

  draw(dt: number): void {
    this.time += dt;
    for (let i = this.gates.length - 1; i >= 0; i--) {
      const g = this.gates[i];
      const { uniforms } = g.curtain.material;
      uniforms.time.value = this.time;
      g.clock.rotation.y = Math.sin(this.time * 1.8) * 0.5;
      if (g.passed < 0) continue;
      g.passed += dt;
      uniforms.burst.value = Math.min(1, g.passed / 0.5);
      // Folds up into the air once it has been used
      const t = Math.max(0, g.passed - 0.25) / 0.55;
      g.root.scale.set(1, Math.max(0.01, 1 - t * t), 1);
      if (t < 1) continue;
      this.remove(g);
      this.gates.splice(i, 1);
    }
  }
}
