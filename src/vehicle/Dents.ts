import * as THREE from 'three';

const _at = new THREE.Vector3();
const _home = new THREE.Vector3();
const _normal = new THREE.Vector3();
const _in = new THREE.Vector3();
/** Of a dent: 1 = as high as it is wide, less = higher */
const FLATNESS = 0.55;

/** Shuffled numbers from -1 to 1, seven for every fold: looked up, as working them out takes too long in a crash */
const FOLDS = 1024;
const CREASES = Float32Array.from({ length: FOLDS * 7 }, (_, i) => {
  const s = Math.sin(i * 12.9898 + 4.1) * 43758.5453;
  return (s - Math.floor(s)) * 2 - 1;
});

/** Where its creases begin: the same for every vertex in the same place, or the sheet metal would tear open. */
function foldAt(x: number, y: number, z: number): number {
  const place = Math.imul(Math.round(x * 50), 73856093) ^ Math.imul(Math.round(y * 50), 19349663) ^ Math.imul(Math.round(z * 50), 83492791);
  return ((place ^ (place >>> 13)) & (FOLDS - 1)) * 7;
}

/**
 * The bodywork of one car, which crumples where it is hit. Cars of a kind share their geometry, so a car gets one of
 * its own with the first dent and gives it back once it is mended.
 */
export class Dents {
  private readonly smooth: THREE.BufferGeometry[];

  /** @param deepest metres by which no part of it is ever pushed in any further */
  constructor(
    private readonly meshes: readonly THREE.Mesh[],
    private readonly deepest: number
  ) {
    this.smooth = meshes.map((mesh) => mesh.geometry);
  }

  get any(): boolean {
    return this.meshes.some((mesh, i) => mesh.geometry !== this.smooth[i]);
  }

  /**
   * Pushes the metal in, in the space of the meshes.
   * @param push which way, one metre long
   * @param depth metres in the middle of the dent
   * @param radius how far around it reaches
   */
  add(at: THREE.Vector3, push: THREE.Vector3, depth: number, radius: number): void {
    const reach = 1 / (radius * radius);
    const worn = Math.min(0.5, depth * 2.2);
    this.meshes.forEach((mesh, i) => {
      const smooth = this.smooth[i];
      if (!smooth.attributes.position) return;
      const home = smooth.attributes.position;
      for (let v = 0; v < home.count; v++) {
        const x = home.getX(v);
        const y = home.getY(v);
        const z = home.getZ(v);
        // Bumper and bonnet give way together: a dent is higher than it is wide
        const sx = x - at.x;
        const sy = (y - at.y) * FLATNESS;
        const sz = z - at.z;
        const near = 1 - (sx * sx + sy * sy + sz * sz) * reach;
        if (near <= 0) continue;
        if (mesh.geometry === smooth) mesh.geometry = smooth.clone();
        const { position, normal, color } = mesh.geometry.attributes;
        const share = near * near;
        const fold = foldAt(x, y, z);
        const d = depth * share;
        const inwards = d * (1 + 0.24 * CREASES[fold]);
        const aside = d * 0.08;
        _in.set(
          position.getX(v) + push.x * inwards + CREASES[fold + 1] * aside - x,
          position.getY(v) + push.y * inwards + CREASES[fold + 2] * aside - y,
          position.getZ(v) + push.z * inwards + CREASES[fold + 3] * aside - z
        ).clampLength(0, this.deepest);
        position.setXYZ(v, x + _in.x, y + _in.y, z + _in.z);

        // The surface turns with the metal: this is the slope of the dent
        _normal.fromBufferAttribute(normal, v);
        const steep = 4 * near * depth * push.dot(_normal) * reach;
        const bent = share * 0.35;
        _normal.x += sx * steep + CREASES[fold + 4] * bent;
        _normal.y += sy * steep + CREASES[fold + 5] * bent;
        _normal.z += sz * steep + CREASES[fold + 6] * bent;
        _normal.normalize();
        normal.setXYZ(v, _normal.x, _normal.y, _normal.z);

        if (color) {
          const left = 1 - worn * share * (0.75 + 0.25 * CREASES[fold]);
          color.setXYZ(v, color.getX(v) * left, color.getY(v) * left, color.getZ(v) * left);
        }
      }
      if (mesh.geometry === smooth) return;
      for (const name of ['position', 'normal', 'color']) {
        const changed = mesh.geometry.attributes[name];
        if (changed) changed.needsUpdate = true;
      }
    });
  }

  /** Beats the dents out until only this share of their depth is left. */
  mend(left: number): void {
    this.meshes.forEach((mesh, i) => {
      const smooth = this.smooth[i];
      if (mesh.geometry === smooth) return;
      if (left <= 0.01) {
        mesh.geometry.dispose();
        mesh.geometry = smooth;
        return;
      }
      for (const name of ['position', 'normal', 'color']) {
        const now = mesh.geometry.attributes[name];
        const home = smooth.attributes[name];
        if (!now) continue;
        for (let v = 0; v < now.count; v++) {
          _home.fromBufferAttribute(home, v);
          _at.fromBufferAttribute(now, v).lerp(_home, 1 - left);
          now.setXYZ(v, _at.x, _at.y, _at.z);
        }
        now.needsUpdate = true;
      }
    });
  }
}
