import RAPIER from '@dimforge/rapier3d-compat';
import { CG, makeCollisionGroups } from './collisionGroups';
import { BODY_FRICTION, Touch } from './crash';

export type ColliderTag =
  | { kind: 'player' }
  | { kind: 'ground' }
  | { kind: 'building' }
  | { kind: 'traffic'; id: number }
  | { kind: 'prop'; id: number }
  | { kind: 'pedestrian'; id: number }
  | { kind: 'zone'; id: string };

export interface CollisionContactEvent {
  colliderA: number;
  colliderB: number;
  tagA?: ColliderTag;
  tagB?: ColliderTag;
  /** Normal from collider A to B at the strongest contact during the step. */
  direction: RAPIER.Vector;
  totalForceMagnitude: number;
}

interface StreamedCollider {
  collider: RAPIER.Collider;
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
  enabled: boolean;
}

/**
 * Static colliders smaller than this (largest XZ half-extent, metres) are streamed in/out
 * around the player instead of living in the broad phase permanently.
 */
const STREAM_MAX_HALF_EXTENT = 120;
/** Grid cell size used to look up streamed colliders. */
const STREAM_CELL = 64;
/** Two that hit each other in the last step are no further apart than this (m), even if they have bounced off */
const JUST_HIT = 0.6;
/** Corners of a car that are this close (m) to touching belong to the side that does */
const SAME_SIDE = 0.15;
/** What bumps into houses and the ground. */
const SOLID_FOR = CG.PLAYER | CG.TRAFFIC | CG.PROPS_BREAKABLE | CG.PEDESTRIAN;

export class PhysicsWorld {
  public world!: RAPIER.World;
  public eventQueue!: RAPIER.EventQueue;
  private staticBody!: RAPIER.RigidBody;
  private colliderTags = new Map<number, ColliderTag>();
  private static initialized = false;

  /**
   * Static-collider streaming (§perf): Mikołów registers ~8,000 static fence/wall/building
   * colliders, and Rapier pays for every one of them on each step (≈3 ms/step) even though
   * only the handful around the player can ever be touched. Small static colliders are kept
   * in a coarse grid and only those within `streamRadius` of the focus point are enabled.
   * Nothing else in the game queries far-away static geometry (all raycasts originate at the
   * player car / chase camera), so gameplay is unaffected.
   *
   * These colliders have no body. Whenever a collider is switched on or off, Rapier goes through
   * all colliders of its body, and with thousands on one body every recentring took a step eight
   * times as long as usual. The faster the taxi, the more often that happened.
   */
  public streamRadius = 160;
  private streamFocus: (() => { x: number; z: number }) | null = null;
  private readonly streamGrid = new Map<number, StreamedCollider[]>();
  private streamActive: StreamedCollider[] = [];
  private streamCellX = Number.NaN;
  private streamCellZ = Number.NaN;
  private readonly streamRecenter = 16;
  private streamNeedsFullSync = false;

  static async initRapier(): Promise<void> {
    if (PhysicsWorld.initialized) return;
    await RAPIER.init();
    PhysicsWorld.initialized = true;
  }

  constructor() {
    this.world = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
    this.eventQueue = new RAPIER.EventQueue(true);
    this.staticBody = this.world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  }

  registerTag(collider: RAPIER.Collider, tag: ColliderTag): void {
    this.colliderTags.set(collider.handle, tag);
  }

  unregisterTag(collider: RAPIER.Collider): void {
    this.colliderTags.delete(collider.handle);
  }

  getTag(handle: number): ColliderTag | undefined {
    return this.colliderTags.get(handle);
  }

  /**
   * Sets the point static colliders are streamed around (normally the player car). Until a
   * focus is set every static collider stays enabled.
   */
  setStreamingFocus(focus: (() => { x: number; z: number }) | null): void {
    const hadFocus = this.streamFocus !== null;
    this.streamFocus = focus;
    this.streamCellX = Number.NaN;
    this.streamCellZ = Number.NaN;
    if (focus && !hadFocus) this.streamNeedsFullSync = true;
    if (!focus) {
      for (const list of this.streamGrid.values()) {
        for (const s of list) {
          if (!s.enabled) {
            s.enabled = true;
            s.collider.setEnabled(true);
          }
        }
      }
      this.streamActive = [];
    }
  }

  /** Number of static colliders currently managed by streaming / currently enabled. */
  getStreamingStats(): { streamed: number; enabled: number } {
    let streamed = 0;
    let enabled = 0;
    for (const list of this.streamGrid.values()) {
      streamed += list.length;
      for (const s of list) if (s.enabled) enabled++;
    }
    return { streamed, enabled };
  }

  private registerStreamed(collider: RAPIER.Collider, minX: number, maxX: number, minZ: number, maxZ: number): void {
    if (Math.max(maxX - minX, maxZ - minZ) * 0.5 > STREAM_MAX_HALF_EXTENT) return;
    const cx = Math.floor((minX + maxX) * 0.5 / STREAM_CELL);
    const cz = Math.floor((minZ + maxZ) * 0.5 / STREAM_CELL);
    const key = this.cellKey(cx, cz);
    let list = this.streamGrid.get(key);
    if (!list) {
      list = [];
      this.streamGrid.set(key, list);
    }
    const entry: StreamedCollider = { collider, minX, maxX, minZ, maxZ, enabled: true };
    list.push(entry);
    if (this.streamFocus) {
      // Created after streaming started: let the next update decide.
      this.streamActive.push(entry);
      this.streamCellX = Number.NaN;
    }
  }

  private cellKey(cx: number, cz: number): number {
    return (cx + 32768) * 65536 + (cz + 32768);
  }

  /** Enables static colliders near the focus point and disables far ones. */
  updateStreaming(): void {
    if (!this.streamFocus || this.streamGrid.size === 0) return;
    const f = this.streamFocus();
    const rcx = Math.floor(f.x / this.streamRecenter);
    const rcz = Math.floor(f.z / this.streamRecenter);
    if (rcx === this.streamCellX && rcz === this.streamCellZ) return;
    this.streamCellX = rcx;
    this.streamCellZ = rcz;

    // Evaluate around the centre of the recentre cell; add its half-diagonal to the radius
    // so anything within `streamRadius` of the true focus is always enabled.
    const fx = (rcx + 0.5) * this.streamRecenter;
    const fz = (rcz + 0.5) * this.streamRecenter;
    const r = this.streamRadius + this.streamRecenter * 0.7072;
    const r2 = r * r;
    const reach = r + STREAM_MAX_HALF_EXTENT;
    const minCx = Math.floor((fx - reach) / STREAM_CELL);
    const maxCx = Math.floor((fx + reach) / STREAM_CELL);
    const minCz = Math.floor((fz - reach) / STREAM_CELL);
    const maxCz = Math.floor((fz + reach) / STREAM_CELL);

    const next: StreamedCollider[] = [];
    const want = new Set<StreamedCollider>();
    for (let cx = minCx; cx <= maxCx; cx++) {
      for (let cz = minCz; cz <= maxCz; cz++) {
        const list = this.streamGrid.get(this.cellKey(cx, cz));
        if (!list) continue;
        for (let i = 0; i < list.length; i++) {
          const s = list[i];
          const dx = fx < s.minX ? s.minX - fx : fx > s.maxX ? fx - s.maxX : 0;
          const dz = fz < s.minZ ? s.minZ - fz : fz > s.maxZ ? fz - s.maxZ : 0;
          if (dx * dx + dz * dz <= r2) {
            want.add(s);
            next.push(s);
          }
        }
      }
    }

    if (this.streamNeedsFullSync) {
      // First update after a focus is set: every collider starts enabled.
      this.streamNeedsFullSync = false;
      for (const list of this.streamGrid.values()) {
        for (const s of list) {
          const on = want.has(s);
          if (s.enabled !== on) {
            s.enabled = on;
            s.collider.setEnabled(on);
          }
        }
      }
    } else {
      for (const s of this.streamActive) {
        if (s.enabled && !want.has(s)) {
          s.enabled = false;
          s.collider.setEnabled(false);
        }
      }
      for (const s of next) {
        if (!s.enabled) {
          s.enabled = true;
          s.collider.setEnabled(true);
        }
      }
    }
    this.streamActive = next;
  }

  step(dt: number, onContact?: (ev: CollisionContactEvent) => void): void {
    this.updateStreaming();
    this.world.timestep = dt;
    this.world.step(this.eventQueue);

    if (onContact) {
      this.eventQueue.drainContactForceEvents((ev) => {
        const h1 = ev.collider1();
        const h2 = ev.collider2();
        onContact({
          colliderA: h1,
          colliderB: h2,
          tagA: this.colliderTags.get(h1),
          tagB: this.colliderTags.get(h2),
          direction: ev.maxForceDirection(),
          totalForceMagnitude: ev.totalForceMagnitude(),
        });
      });
    } else {
      this.eventQueue.drainContactForceEvents(() => {});
    }
    this.eventQueue.drainCollisionEvents(() => {});
  }

  /** Locate the hit after the step, keeping the normal from the instant of impact.
   * By now a bumper can already have slid round the corner onto a different face. */
  touchBetween({ colliderA, colliderB, direction }: CollisionContactEvent): Touch | null {
    const flat = Math.hypot(direction.x, direction.z);
    if (flat < 0.5) return null;
    const nx = direction.x / flat;
    const nz = direction.z / flat;
    const a = this.world.getCollider(colliderA);
    const b = this.world.getCollider(colliderB);
    if (!a || !b) return null;
    const best = { depth: Infinity, x: 0, y: 0, z: 0, nx, nz };
    this.world.contactPair(a, b, (manifold) => {
      const count = manifold.numSolverContacts();
      if (count === 0 || Math.abs(manifold.normal().y) > 0.86) return;
      const at = { x: 0, y: 0, z: 0 };
      let depth = Infinity;
      for (let i = 0; i < count; i++) {
        const p = manifold.solverContactPoint(i);
        at.x += p.x / count;
        at.y += p.y / count;
        at.z += p.z / count;
        depth = Math.min(depth, manifold.solverContactDist(i));
      }
      if (depth < best.depth) Object.assign(best, at, { depth });
    });
    if (best.depth < Infinity) return best;

    // Predictive contacts can stop a car one step before solver points are available.
    const contact = a.contactCollider(b, JUST_HIT);
    if (!contact) return null;
    const { point1: p, point2: q } = contact;
    const at = { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2, z: (p.z + q.z) / 2, nx, nz };
    // That is any one point of the sides that touch: move it to the middle of what they share
    const spans = [this.sideTowards(a, nx, nz, 1), this.sideTowards(b, nx, nz, -1)].filter((s) => s !== null);
    if (spans.length === 0) return at;
    const from = Math.max(...spans.map((s) => s.from));
    const to = Math.min(...spans.map((s) => s.to));
    if (from > to) return at;
    const shift = (from + to) / 2 - (at.z * nx - at.x * nz);
    at.x -= nz * shift;
    at.z += nx * shift;
    // The centre of a tall wall can be many metres above the car.
    const heights = spans.map((s) => s.y).filter((y) => y !== null);
    if (heights.length) at.y = heights.reduce((sum, y) => sum + y, 0) / heights.length;
    return at;
  }

  /**
   * Project the facing edge onto the contact tangent. Include static boxes so a
   * narrow post only dents the part of the bumper that overlaps it.
   */
  private sideTowards(
    collider: RAPIER.Collider,
    nx: number,
    nz: number,
    way: 1 | -1
  ): { from: number; to: number; y: number | null } | null {
    const { shape } = collider;
    const { x, y, z } = collider.translation();
    const r = collider.rotation();
    let points: Float32Array | number[];
    if (shape instanceof RAPIER.ConvexPolyhedron) {
      points = shape.vertices;
    } else if (shape instanceof RAPIER.Cuboid) {
      const { x: w, z: l } = shape.halfExtents;
      points = [-w, 0, -l, w, 0, -l, w, 0, l, -w, 0, l];
    } else return null;
    const side: Array<{ out: number; across: number }> = [];
    for (let i = 0; i < points.length; i += 3) {
      const [px, py, pz] = [points[i], points[i + 1], points[i + 2]];
      // Turned by the quaternion r
      const tx = 2 * (r.y * pz - r.z * py);
      const ty = 2 * (r.z * px - r.x * pz);
      const tz = 2 * (r.x * py - r.y * px);
      const wx = x + px + r.w * tx + r.y * tz - r.z * ty;
      const wz = z + pz + r.w * tz + r.x * ty - r.y * tx;
      side.push({ out: (wx * nx + wz * nz) * way, across: wz * nx - wx * nz });
    }
    const furthest = Math.max(...side.map((p) => p.out));
    const touching = side.filter((p) => p.out > furthest - SAME_SIDE).map((p) => p.across);
    return { from: Math.min(...touching), to: Math.max(...touching), y: shape instanceof RAPIER.Cuboid ? null : y };
  }

  castRay(
    origin: { x: number; y: number; z: number },
    dir: { x: number; y: number; z: number },
    maxToi: number,
    filterGroups: number,
    excludeBody?: RAPIER.RigidBody
  ): { toi: number; normal: { x: number; y: number; z: number }; collider: RAPIER.Collider } | null {
    // Keep streaming current even before the first step after a teleport (Rapier's query
    // pipeline picks newly enabled colliders up on the next step; static geometry within the
    // stream radius is enabled long before the car can reach it during normal driving).
    this.updateStreaming();
    const ray = new RAPIER.Ray(origin, dir);
    const groups = makeCollisionGroups(0xffff, filterGroups);
    const hit = this.world.castRayAndGetNormal(
      ray,
      maxToi,
      true,
      undefined,
      groups,
      undefined,
      excludeBody
    );
    if (!hit) return null;
    return {
      toi: hit.timeOfImpact,
      normal: { x: hit.normal.x, y: hit.normal.y, z: hit.normal.z },
      collider: hit.collider,
    };
  }

  createStaticBox(
    x: number,
    y: number,
    z: number,
    hx: number,
    hy: number,
    hz: number,
    tag: ColliderTag,
    group: number = CG.STATIC_WORLD,
    rotY = 0
  ): RAPIER.Collider {
    const colDesc = RAPIER.ColliderDesc.cuboid(hx, hy, hz)
      .setTranslation(x, y, z)
      .setCollisionGroups(makeCollisionGroups(group, SOLID_FOR))
      .setFriction(tag.kind === 'building' ? BODY_FRICTION : 0.5)
      .setRestitution(0.0);
    if (rotY !== 0) {
      colDesc.setRotation({ x: 0, y: Math.sin(rotY * 0.5), z: 0, w: Math.cos(rotY * 0.5) });
    }
    const col = this.world.createCollider(colDesc);
    this.registerTag(col, tag);
    const c = Math.abs(Math.cos(rotY));
    const sn = Math.abs(Math.sin(rotY));
    const ex = c * hx + sn * hz;
    const ez = sn * hx + c * hz;
    this.registerStreamed(col, x - ex, x + ex, z - ez, z + ez);
    return col;
  }

  createStaticTrimesh(
    vertices: Float32Array,
    indices: Uint32Array,
    tag: ColliderTag,
    group: number = CG.GROUND
  ): RAPIER.Collider {
    // Ignore internal triangle seams on roads and along flat building facades.
    const smooth = group === CG.GROUND || tag.kind === 'building' ? RAPIER.TriMeshFlags.FIX_INTERNAL_EDGES : undefined;
    const colDesc = RAPIER.ColliderDesc.trimesh(vertices, indices, smooth)
      .setCollisionGroups(makeCollisionGroups(group, SOLID_FOR))
      .setFriction(tag.kind === 'building' ? BODY_FRICTION : 0.75)
      .setRestitution(0.0);
    const col = this.world.createCollider(colDesc);
    this.registerTag(col, tag);
    let minX = Infinity;
    let maxX = -Infinity;
    let minZ = Infinity;
    let maxZ = -Infinity;
    for (let i = 0; i < vertices.length; i += 3) {
      const vx = vertices[i];
      const vz = vertices[i + 2];
      if (vx < minX) minX = vx;
      if (vx > maxX) maxX = vx;
      if (vz < minZ) minZ = vz;
      if (vz > maxZ) maxZ = vz;
    }
    if (vertices.length > 0) this.registerStreamed(col, minX, maxX, minZ, maxZ);
    return col;
  }

  /** A slope that stands on the road for a few seconds; take it away with `removeCollider`. */
  createRamp(
    centre: { x: number; y: number; z: number },
    rotation: { x: number; y: number; z: number; w: number },
    half: { x: number; y: number; z: number },
    group: number
  ): RAPIER.Collider {
    const colDesc = RAPIER.ColliderDesc.cuboid(half.x, half.y, half.z)
      .setTranslation(centre.x, centre.y, centre.z)
      .setRotation(rotation)
      // Answers only to rays (which belong to every group), never to a car's body
      .setCollisionGroups(makeCollisionGroups(group, group));
    const col = this.world.createCollider(colDesc, this.staticBody);
    this.registerTag(col, { kind: 'ground' });
    return col;
  }

  removeCollider(collider: RAPIER.Collider): void {
    this.unregisterTag(collider);
    this.world.removeCollider(collider, false);
  }

  dispose(): void {
    this.streamFocus = null;
    this.streamGrid.clear();
    this.streamActive = [];
    this.eventQueue.free();
    this.world.free();
    this.colliderTags.clear();
  }
}

export { RAPIER };
