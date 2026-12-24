import * as THREE from 'three';
import { WorldView } from '../CityBuilder';

/** What is worth drawing is looked up again after the camera moved or turned by this much. */
export const MOVE_STEP = 5;
const TURN_STEP = Math.cos(THREE.MathUtils.degToRad(3));
/** The view is widened by this much, so that nothing is missing until then. */
const VIEW_MARGIN = 1.14;

/**
 * What the camera sees and which area the sun's shadow map covers. Both are asked for how far outside a
 * point lies, in metres and negative for inside, so a ball touches them if that is less than its radius.
 */
export class Sight {
  public readonly eye = new THREE.Vector3(Infinity, 0, 0);
  /** Whether the sun casts shadows at all. */
  public shadows = false;
  /** How far the tip of a shadow falls from the foot of a thing, for every metre of its height. */
  public shadowLength = 0;
  private readonly heading = new THREE.Vector3();
  private zoom = 0;
  private shadowRange = 0;
  private readonly focus = new THREE.Vector3();
  private readonly frustum = new THREE.Frustum();
  private readonly widened = new THREE.Matrix4();
  private readonly now = { eye: new THREE.Vector3(), heading: new THREE.Vector3() };
  private readonly towardsSun = new THREE.Vector3();
  /** The right and upper side of the shadow map, as directions in the world. */
  private readonly across = new THREE.Vector3();
  private readonly along = new THREE.Vector3();

  /** Takes over the view. Returns false while it has hardly changed since the last time. */
  follow({ camera, sun }: WorldView): boolean {
    camera.updateMatrixWorld();
    const { eye, heading } = this.now;
    eye.setFromMatrixPosition(camera.matrixWorld);
    camera.getWorldDirection(heading);
    const zoom = camera.projectionMatrix.elements[0];
    const shadowRange = sun.castShadow ? sun.shadow.camera.right : 0;
    if (
      eye.distanceTo(this.eye) < MOVE_STEP &&
      heading.dot(this.heading) > TURN_STEP &&
      Math.abs(zoom / this.zoom - 1) < 0.03 &&
      shadowRange === this.shadowRange
    ) {
      return false;
    }
    this.eye.copy(eye);
    this.heading.copy(heading);
    this.zoom = zoom;

    this.widened.copy(camera.projectionMatrix);
    this.widened.elements[0] /= VIEW_MARGIN;
    this.widened.elements[5] /= VIEW_MARGIN;
    this.frustum.setFromProjectionMatrix(this.widened.multiply(camera.matrixWorldInverse));

    this.shadows = sun.castShadow;
    this.shadowRange = shadowRange;
    this.focus.copy(sun.target.position);
    const towardsSun = this.towardsSun.subVectors(sun.position, sun.target.position).normalize();
    this.shadowLength = Math.hypot(towardsSun.x, towardsSun.z) / towardsSun.y;
    this.across.set(towardsSun.z, 0, -towardsSun.x).normalize();
    this.along.crossVectors(towardsSun, this.across);
    return true;
  }

  /** Looks at the sides of the view and at what lies behind the camera, not at how high or far away something is. */
  outsideView(x: number, y: number, z: number): number {
    const [right, left, , , , near] = this.frustum.planes;
    const a = right.normal.x * x + right.normal.y * y + right.normal.z * z + right.constant;
    const b = left.normal.x * x + left.normal.y * y + left.normal.z * z + left.constant;
    const c = near.normal.x * x + near.normal.y * y + near.normal.z * z + near.constant;
    return -Math.min(a, b, c) - MOVE_STEP;
  }

  /** A thing and its shadow lie on the same spot of the shadow map, so this holds for both. */
  outsideShadows(x: number, y: number, z: number): number {
    const { focus, across, along } = this;
    const dx = x - focus.x;
    const dy = y - focus.y;
    const dz = z - focus.z;
    const a = Math.abs(across.x * dx + across.z * dz);
    const b = Math.abs(along.x * dx + along.y * dy + along.z * dz);
    return Math.max(a, b) - this.shadowRange - MOVE_STEP;
  }

  /** Whether a shadow that a ball casts can be seen. What lies in the ball may be lower than the ball itself. */
  castsIntoView(x: number, y: number, z: number, radius: number, height = 2 * radius): boolean {
    return (
      this.shadows &&
      this.outsideShadows(x, y, z) < radius &&
      this.outsideView(x, y, z) < radius + height * this.shadowLength
    );
  }
}
