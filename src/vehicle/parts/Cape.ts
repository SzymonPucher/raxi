import * as THREE from 'three';
import { Sway } from './Sway';

const ROWS = 10;
const COLUMNS = 9;
const LENGTH = 0.95;
/** Between the two clasps at the back of the roof */
const TOP = { y: 1.425, z: 1.38, halfWidth: 0.5 };
const HEM_HALF_WIDTH = 0.66;
/** The taxi from the roof over the rear window to the boot lid, [z, y] along its middle */
const BODYWORK = [
  [1.3, 1.411],
  [1.48, 1.361],
  [1.75, 1.247],
  [2.02, 1.11],
  [2.36, 1.112],
  [2.45, 0.75],
];

/** How high the cloth has to stay at this place so that it does not sink into the car. */
function bodyworkHeight(x: number, z: number): number {
  const i = BODYWORK.findIndex(([end]) => z < end);
  if (i <= 0) return i === 0 ? BODYWORK[0][1] : 0;
  const [z0, y0] = BODYWORK[i - 1];
  const [z1, y1] = BODYWORK[i];
  const middle = y0 + ((y1 - y0) * (z - z0)) / (z1 - z0);
  // Roof and window fall off towards the sides, the boot is flat
  return middle - (z < 2.02 ? 0.15 * x * x : 0);
}

/** Hero red with a golden hem and a bolt of lightning in a circle. */
function createPattern(): THREE.DataTexture {
  const size = 96;
  const data = new Uint8Array(size * size * 4);
  const bolt = [
    [0.57, 0.27],
    [0.36, 0.53],
    [0.49, 0.53],
    [0.42, 0.75],
    [0.65, 0.46],
    [0.51, 0.46],
  ];
  const inBolt = (u: number, v: number) => {
    let inside = false;
    for (let i = 0, j = bolt.length - 1; i < bolt.length; j = i++) {
      const [ax, ay] = bolt[i];
      const [bx, by] = bolt[j];
      if (ay > v !== by > v && u < ((bx - ax) * (v - ay)) / (by - ay) + ax) inside = !inside;
    }
    return inside;
  };
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = (x + 0.5) / size;
      const v = (y + 0.5) / size;
      const ring = Math.hypot(u - 0.5, v - 0.51);
      let color = [198, 24, 34];
      if (v > 0.93) color = [255, 193, 40];
      else if (inBolt(u, v)) color = [255, 214, 48];
      else if (ring < 0.3) color = [250, 250, 244];
      else if (ring < 0.335) color = [255, 193, 40];
      data.set([...color, 255], (y * size + x) * 4);
    }
  }
  const texture = new THREE.DataTexture(data, size, size);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

/** Rush Hour Hero's cape: lies on the rear window when parked and billows behind the roof at speed. */
export class Cape {
  public readonly mesh: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshPhongMaterial>;
  private readonly material: THREE.MeshPhongMaterial;
  private wind = 0;
  private time = 0;

  constructor() {
    this.material = new THREE.MeshPhongMaterial({
      map: createPattern(),
      side: THREE.DoubleSide,
      specular: 0x442222,
      shininess: 25,
    });
    const geometry = new THREE.PlaneGeometry(1, 1, COLUMNS - 1, ROWS - 1);
    // Row 0 is at the clasps
    const uv = geometry.getAttribute('uv');
    for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i));
    this.mesh = new THREE.Mesh(geometry, this.material);
    this.mesh.castShadow = true;
    this.mesh.frustumCulled = false;
  }

  wear(disguise: THREE.Material | null): void {
    this.mesh.material = (disguise ?? this.material) as THREE.MeshPhongMaterial;
  }

  dispose(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    this.material.map?.dispose();
    this.material.dispose();
  }

  update(dt: number, speedKmh: number, sway: Sway): void {
    const gale = Math.min(1, Math.max(0, speedKmh - 8) / 60);
    this.wind += (gale - this.wind) * (1 - Math.exp(-3.5 * dt));
    this.time += dt * (5 + this.wind * 13);
    const { wind, time } = this;
    const position = this.mesh.geometry.getAttribute('position');
    const step = LENGTH / (ROWS - 1);
    let y = TOP.y;
    let z = TOP.z;
    for (let row = 0; row < ROWS; row++) {
      const t = row / (ROWS - 1);
      const half = TOP.halfWidth + (HEM_HALF_WIDTH - TOP.halfWidth) * t;
      const aside = -sway.whip.z.value * 0.8 * t * t;
      for (let column = 0; column < COLUMNS; column++) {
        const u = (column / (COLUMNS - 1)) * 2 - 1;
        const fold = Math.sin(u * 7 + time * 0.35 + t * 2) * (0.012 + 0.035 * wind) * t;
        const curl = u * u * 0.09 * wind * t;
        const x = u * half + aside;
        const height = Math.max(y + fold - curl, bodyworkHeight(x, z) + 0.02);
        position.setXYZ(row * COLUMNS + column, x, height, z);
      }
      // Down the rear window and onto the boot, or streaming out behind the roof
      const lying = t < 0.75 ? -0.46 : -0.02;
      const flying = 0.22 - t * 0.5;
      const wave = Math.sin(time - row * 0.95) * (0.02 + 0.36 * wind) * Math.min(1, t * 1.6 + 0.12);
      const angle = lying + (flying - lying) * Math.min(1, wind * 1.25) + wave;
      y += Math.sin(angle) * step;
      z += Math.cos(angle) * step;
    }
    position.needsUpdate = true;
    this.mesh.geometry.computeVertexNormals();
  }
}
