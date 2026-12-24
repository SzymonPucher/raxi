import * as THREE from 'three';
import { CG, makeCollisionGroups } from '../physics/collisionGroups';
import { PhysicsWorld, RAPIER } from '../physics/PhysicsWorld';
import { ROAD_SURFACE_LIFT } from '../vehicle/VehicleModels';

/** A onewheel weighs about 14 kg. */
const MASS = 14;
const GROUPS = makeCollisionGroups(
  CG.PEDESTRIAN,
  CG.GROUND | CG.STATIC_WORLD | CG.PROPS_BREAKABLE | CG.TRAFFIC | CG.PLAYER_SHELL
);

/** A onewheel that has lost its rider: it skids and tumbles until it lies still. */
export class LooseBoard {
  private body: RAPIER.RigidBody | null;
  private readonly from = new THREE.Vector3();
  private readonly fromTurn = new THREE.Quaternion();
  private readonly to = new THREE.Vector3();
  private readonly toTurn = new THREE.Quaternion();
  private still = 0;

  /** Takes over `board` where it is in the world now, moving at `velocity`. */
  constructor(
    private readonly physics: PhysicsWorld,
    readonly board: THREE.Object3D,
    velocity: THREE.Vector3
  ) {
    board.updateWorldMatrix(true, true);
    const box = new THREE.Box3();
    const inside = board.matrixWorld.clone().invert();
    for (const { geometry, matrixWorld } of meshesIn(board)) {
      geometry.computeBoundingBox();
      box.union(geometry.boundingBox!.clone().applyMatrix4(matrixWorld.clone().premultiply(inside)));
    }
    if (box.isEmpty()) box.set(new THREE.Vector3(-0.12, 0, -0.36), new THREE.Vector3(0.12, 0.3, 0.36));
    const middle = box.getCenter(new THREE.Vector3());
    const half = box.getSize(new THREE.Vector3()).multiplyScalar(0.5);
    board.matrixWorld.decompose(this.to, this.toTurn, new THREE.Vector3());
    // Things are drawn a little above where the physics has them
    this.to.y -= ROAD_SURFACE_LIFT;
    this.body = physics.world.createRigidBody(
      RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(this.to.x, this.to.y, this.to.z)
        .setRotation(this.toTurn)
        .setLinvel(velocity.x, velocity.y, velocity.z)
        .setLinearDamping(0.15)
        .setAngularDamping(0.8)
        .setSoftCcdPrediction(0.6)
    );
    const edge = 0.03;
    physics.world.createCollider(
      RAPIER.ColliderDesc.roundCuboid(half.x - edge, half.y - edge, half.z - edge, edge)
        .setTranslation(middle.x, middle.y, middle.z)
        .setMass(MASS)
        .setFriction(0.5)
        .setRestitution(0.2)
        .setCollisionGroups(GROUPS),
      this.body
    );
    this.keep();
  }

  private keep(): void {
    this.from.copy(this.to);
    this.fromTurn.copy(this.toTurn);
  }

  /** Call after every physics step. */
  follow(dt: number): void {
    this.keep();
    if (!this.body) return;
    const p = this.body.translation();
    const r = this.body.rotation();
    const v = this.body.linvel();
    this.to.set(p.x, p.y, p.z);
    this.toTurn.set(r.x, r.y, r.z, r.w);
    this.still = Math.hypot(v.x, v.y, v.z) < 0.15 ? this.still + dt : 0;
    if (this.still > 1 || p.y < -30) this.letGo();
  }

  /** Puts the board `alpha` of the way through the last step. */
  draw(alpha: number): void {
    this.board.position.lerpVectors(this.from, this.to, alpha);
    this.board.position.y += ROAD_SURFACE_LIFT;
    this.board.quaternion.slerpQuaternions(this.fromTurn, this.toTurn, alpha);
  }

  distanceTo(x: number, z: number): number {
    return Math.hypot(this.to.x - x, this.to.z - z);
  }

  private letGo(): void {
    if (this.body) this.physics.world.removeRigidBody(this.body);
    this.body = null;
  }

  dispose(): void {
    this.letGo();
    this.board.removeFromParent();
    for (const { geometry } of meshesIn(this.board)) geometry.dispose();
  }
}

function meshesIn(object: THREE.Object3D): THREE.Mesh[] {
  const meshes: THREE.Mesh[] = [];
  object.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh);
  });
  return meshes;
}
