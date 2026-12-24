import * as THREE from 'three';
import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { Crowd, GROUND_LIFT, Person } from '../people/Crowd';
import { buildBoard } from '../people/PeopleModels';
import { RIDER_LOOKS } from '../people/cast';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { MapDefinition, SidewalkSpot } from '../world/mapData';
import { RoadEdge } from '../world/RoadGraph';
import { taxiTouches } from './taxiFootprint';

export type OneWheelVariant = 'fatMan' | 'pregnantWoman' | 'skinnyMan';

export interface OneWheelRiderSnapshot {
  id: number;
  variant: OneWheelVariant;
  x: number;
  y: number;
  z: number;
  vx: number;
  vz: number;
  speed: number;
  age: number;
}

export interface OneWheelHitEvent {
  x: number;
  y: number;
  z: number;
  bonusTimeSeconds: number;
  oneWheelVariant: OneWheelVariant;
}

export interface OneWheelRiderVisual {
  root: THREE.Group;
  boardTilt: THREE.Group;
  wheel: THREE.Group;
  markerArrow: THREE.Group;
  markerRing: THREE.Group;
}

interface OneWheelRiderEntity {
  id: number;
  variant: OneWheelVariant;
  x: number;
  y: number;
  z: number;
  dirX: number;
  dirZ: number;
  speed: number;
  age: number;
  phase: number;
  edgeId: string | null;
  fromNodeId: string | null;
  toNodeId: string | null;
  edgeProgress: number;
  edgeLength: number;
  lateralOffset: number;
  /** Which way the board points; follows the direction of the road smoothly. */
  heading: number;
  turnRate: number;
  visual: OneWheelRiderVisual;
  person: Person | null;
}

const WHEEL_RADIUS = 0.16;
/** Riders swing round corners instead of turning on the spot: radians per second. */
const TURN_SPEED = 2.6;
/** Gliding across to the next pavement, on top of the riding speed. */
const GLIDE_SPEED = 3;
/** Lean into a bend: radians of tilt per radian per second. */
const LEAN = 0.11;
/** Room taken up by a rider with the arms spread. */
const RIDER_RADIUS = 0.42;
const HIT_MAX_DY = 2.4;
const SPAWN_DIST_MIN = 35;
const SPAWN_DIST_MAX = 85;
const MAX_ACTIVE_RIDERS = 2;

export const ONEWHEEL_MAN_TIME_BONUS = 5;

/**
 * Returns the bonus seconds awarded when hitting a OneWheel rider:
 * pregnant woman gives 10s (`BALANCE.oneWheelTimeBonus`), men give 5s.
 */
export function getOneWheelTimeBonus(variant: OneWheelVariant): number {
  return variant === 'pregnantWoman' ? BALANCE.oneWheelTimeBonus : ONEWHEEL_MAN_TIME_BONUS;
}

/**
 * Equal deterministic selection across the three OneWheel bonus rider variants.
 */
export function pickOneWheelVariant(rng: Rng): OneWheelVariant {
  return rng.pick(['fatMan', 'pregnantWoman', 'skinnyMan'] as const);
}

const boardMaterial = new THREE.MeshLambertMaterial({ vertexColors: true });

/**
 * Builds the Blender onewheel in the rider's colour, plus a golden/cyan floating arrow and ground
 * ring marker so players spot the bonus target. The rider is drawn by the Crowd. Without the models
 * (headless tests) only the markers are there.
 */
export function buildOneWheelRiderMesh(variant: OneWheelVariant): OneWheelRiderVisual {
  const root = new THREE.Group();
  root.name = `onewheel_${variant}`;

  const boardTilt = new THREE.Group();
  root.add(boardTilt);
  const wheel = new THREE.Group();
  boardTilt.add(wheel);
  const model = buildBoard(RIDER_LOOKS[variant].accent);
  if (model) {
    const board = new THREE.Mesh(model.board, boardMaterial);
    const tyre = new THREE.Mesh(model.wheel, boardMaterial);
    for (const mesh of [board, tyre]) mesh.castShadow = mesh.receiveShadow = true;
    wheel.position.y = model.wheelRadius;
    wheel.add(tyre);
    boardTilt.add(board);
  }

  // --- Subtle golden/cyan bonus target marker (ground ring + floating downward arrow) ---
  const markerRing = new THREE.Group();
  const outerRing = new THREE.Mesh(
    new THREE.RingGeometry(1.12, 1.46, 24),
    new THREE.MeshBasicMaterial({
      color: 0xffd54f,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.78,
      depthWrite: false,
    })
  );
  outerRing.rotation.x = -Math.PI * 0.5;
  outerRing.position.y = 0.12;

  const innerRing = new THREE.Mesh(
    new THREE.RingGeometry(0.84, 1.0, 24),
    new THREE.MeshBasicMaterial({
      color: 0x00e5ff,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.7,
      depthWrite: false,
    })
  );
  innerRing.rotation.x = -Math.PI * 0.5;
  innerRing.position.y = 0.13;
  markerRing.add(outerRing, innerRing);
  root.add(markerRing);

  const markerArrow = new THREE.Group();
  markerArrow.position.set(0, 2.75, 0);
  const arrowGoldMat = new THREE.MeshBasicMaterial({ color: 0xffd54f });
  const arrowCyanMat = new THREE.MeshBasicMaterial({
    color: 0x00e5ff,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.8,
  });
  const arrowShaft = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.38, 8), arrowGoldMat);
  arrowShaft.position.y = 0.22;
  const arrowHead = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.36, 8), arrowGoldMat);
  arrowHead.rotation.x = Math.PI; // point downward toward rider
  arrowHead.position.y = -0.1;
  const arrowHalo = new THREE.Mesh(new THREE.RingGeometry(0.28, 0.38, 18), arrowCyanMat);
  arrowHalo.rotation.x = -Math.PI * 0.5;
  arrowHalo.position.y = 0.1;
  markerArrow.add(arrowShaft, arrowHead, arrowHalo);
  root.add(markerArrow);

  return { root, boardTilt, wheel, markerArrow, markerRing };
}

/**
 * Manages periodic special OneWheel bonus riders (+10s time bonus on collision).
 * Spawns one rider every `BALANCE.oneWheelSpawnIntervalSec` (180s) of active driving.
 */
export class OneWheelManager {
  public readonly group = new THREE.Group();
  private readonly riders: OneWheelRiderEntity[] = [];
  private elapsedSec = 0;
  private nextSpawnSec = BALANCE.oneWheelSpawnIntervalSec;
  private nextId = 1;

  constructor(
    private readonly map: MapDefinition,
    private readonly crowd: Crowd,
    /** Takes over a rider who was hit, and the board that shoots away from under them. */
    private readonly throwOff?: (rider: Person, board: THREE.Object3D, velocity: THREE.Vector3) => void
  ) {}

  reset(): void {
    this.elapsedSec = 0;
    this.nextSpawnSec = BALANCE.oneWheelSpawnIntervalSec;
    for (const r of this.riders) this.leave(r);
    this.riders.length = 0;
  }

  private leave(r: OneWheelRiderEntity): void {
    this.group.remove(r.visual.root);
    r.visual.root.traverse((o) => (o as THREE.Mesh).geometry?.dispose());
    this.crowd.remove(r.person);
  }

  getElapsedSec(): number {
    return this.elapsedSec;
  }

  getActiveRiders(): OneWheelRiderSnapshot[] {
    return this.riders.map((r) => ({
      id: r.id,
      variant: r.variant,
      x: r.x,
      y: r.y,
      z: r.z,
      vx: r.dirX * r.speed,
      vz: r.dirZ * r.speed,
      speed: r.speed,
      age: r.age,
    }));
  }

  update(
    dt: number,
    player: ArcadeVehicle,
    rng: Rng,
    timeSec: number,
    allowSpecialSpawn = true
  ): OneWheelHitEvent[] {
    const hits: OneWheelHitEvent[] = [];
    const px = player.currPosition.x;
    const py = player.currPosition.y;
    const pz = player.currPosition.z;
    const fwdX = player.forwardDir.x;
    const fwdZ = player.forwardDir.z;

    // 1. Update existing riders & check player collision / despawn
    for (let i = this.riders.length - 1; i >= 0; i--) {
      const r = this.riders[i];
      r.age += dt;

      this.advanceRider(r, dt, rng);
      r.y = this.map.heightMap.sample(r.x, r.z);

      const dist = Math.hypot(r.x - px, r.z - pz);

      if (
        !player.isGhost &&
        Math.abs(py - r.y) < HIT_MAX_DY &&
        taxiTouches(player, r.x, r.z, RIDER_RADIUS, dt)
      ) {
        hits.push({
          x: r.x,
          y: r.y,
          z: r.z,
          bonusTimeSeconds: getOneWheelTimeBonus(r.variant),
          oneWheelVariant: r.variant,
        });
        if (r.person && this.throwOff) {
          this.throwOff(r.person, r.visual.boardTilt, new THREE.Vector3(r.dirX * r.speed, 0, r.dirZ * r.speed));
          r.person = null;
        }
        this.leave(r);
        this.riders.splice(i, 1);
        continue;
      }

      if (dist > BALANCE.oneWheelDespawnRadius || r.age >= BALANCE.oneWheelLifetimeSec) {
        this.leave(r);
        this.riders.splice(i, 1);
        continue;
      }

      this.syncRiderVisual(r, dt, timeSec);
    }

    // 2. Advance active gameplay timer and spawn every 180s (3 minutes)
    if (allowSpecialSpawn && dt > 0) {
      this.elapsedSec += dt;
      while (this.elapsedSec >= this.nextSpawnSec) {
        this.nextSpawnSec += BALANCE.oneWheelSpawnIntervalSec;
        this.spawnNearPlayer(px, pz, fwdX, fwdZ, rng, timeSec);
      }
    }

    return hits;
  }

  private advanceRider(r: OneWheelRiderEntity, dt: number, rng: Rng): void {
    const step = r.speed * dt;

    if (r.edgeId && r.fromNodeId && r.toNodeId) {
      r.edgeProgress += step;

      if (r.edgeProgress >= r.edgeLength) {
        const overflow = r.edgeProgress - r.edgeLength;
        const arrivedNodeId = r.toNodeId;
        const prevNodeId = r.fromNodeId;
        const nextChoice = this.pickNextEdge(arrivedNodeId, prevNodeId, rng);

        if (nextChoice) {
          r.edgeId = nextChoice.edge.id;
          r.fromNodeId = arrivedNodeId;
          r.toNodeId = nextChoice.to;
          const a = this.map.graph.getNode(arrivedNodeId)!;
          const b = this.map.graph.getNode(nextChoice.to)!;
          r.edgeLength = Math.max(1, Math.hypot(b.x - a.x, b.z - a.z));
          r.edgeProgress = Math.min(r.edgeLength * 0.5, overflow);
          r.dirX = (b.x - a.x) / r.edgeLength;
          r.dirZ = (b.z - a.z) / r.edgeLength;
          r.lateralOffset = nextChoice.edge.width * 0.5 + 0.6;
        } else {
          // Reverse along same edge, keeping the same sidewalk side
          r.fromNodeId = arrivedNodeId;
          r.toNodeId = prevNodeId;
          r.edgeProgress = Math.min(r.edgeLength * 0.5, overflow);
          r.dirX = -r.dirX;
          r.dirZ = -r.dirZ;
          r.lateralOffset = -r.lateralOffset;
        }
      }

      const a = this.map.graph.getNode(r.fromNodeId);
      const b = this.map.graph.getNode(r.toNodeId);
      if (a && b) {
        const t = Math.max(0, Math.min(1, r.edgeProgress / Math.max(1, r.edgeLength)));
        const rightX = -r.dirZ;
        const rightZ = r.dirX;
        const gx = a.x + (b.x - a.x) * t + rightX * r.lateralOffset - r.x;
        const gz = a.z + (b.z - a.z) * t + rightZ * r.lateralOffset - r.z;
        // At a corner the line jumps to another pavement: glide over to it
        const gap = Math.hypot(gx, gz);
        const k = gap > 0 ? Math.min(1, (step + GLIDE_SPEED * dt) / gap) : 0;
        r.x += gx * k;
        r.z += gz * k;
        return;
      }
    }

    // Fallback free-cruise along direction
    r.x += r.dirX * step;
    r.z += r.dirZ * step;
  }

  private pickNextEdge(
    nodeId: string,
    prevNodeId: string,
    rng: Rng
  ): { to: string; edge: RoadEdge } | null {
    const adj = this.map.graph.adjacency.get(nodeId);
    if (!adj || adj.length === 0) return null;

    const forwardNonHighway = adj.filter(
      (c) => c.to !== prevNodeId && c.edge.roadType !== 'highway' && !c.edge.blocked
    );
    if (forwardNonHighway.length > 0) {
      return rng.pick(forwardNonHighway);
    }

    const forwardAny = adj.filter((c) => c.to !== prevNodeId && !c.edge.blocked);
    if (forwardAny.length > 0) {
      return rng.pick(forwardAny);
    }

    return null;
  }

  private spawnNearPlayer(
    px: number,
    pz: number,
    fwdX: number,
    fwdZ: number,
    rng: Rng,
    timeSec: number
  ): void {
    // Keep active pool bounded
    while (this.riders.length >= MAX_ACTIVE_RIDERS) {
      const oldest = this.riders.shift()!;
      this.leave(oldest);
    }

    const variant = pickOneWheelVariant(rng);
    const speed = rng.range(4.5, 5.5);

    const fwdLen = Math.hypot(fwdX, fwdZ);
    const nfX = fwdLen > 0.001 ? fwdX / fwdLen : 0;
    const nfZ = fwdLen > 0.001 ? fwdZ / fwdLen : 1;

    const placement = this.pickSpawnPlacement(px, pz, nfX, nfZ, rng);
    const y = this.map.heightMap.sample(placement.x, placement.z);

    const visual = buildOneWheelRiderMesh(variant);
    const { ride, scale, colors } = RIDER_LOOKS[variant];
    const person = this.crowd.add(variant, ride, colors);
    if (person) {
      person.mount = visual.boardTilt;
      person.scale = scale;
    }
    const entity: OneWheelRiderEntity = {
      id: this.nextId++,
      variant,
      x: placement.x,
      y,
      z: placement.z,
      dirX: placement.dirX,
      dirZ: placement.dirZ,
      speed,
      age: 0,
      phase: rng.range(0, Math.PI * 2),
      edgeId: placement.edgeId,
      fromNodeId: placement.fromNodeId,
      toNodeId: placement.toNodeId,
      edgeProgress: placement.edgeProgress,
      edgeLength: placement.edgeLength,
      lateralOffset: placement.lateralOffset,
      heading: Math.atan2(placement.dirX, placement.dirZ),
      turnRate: 0,
      visual,
      person,
    };

    this.syncRiderVisual(entity, 0, timeSec);
    this.group.add(visual.root);
    this.riders.push(entity);
  }

  private pickSpawnPlacement(
    px: number,
    pz: number,
    fwdX: number,
    fwdZ: number,
    rng: Rng
  ): {
    x: number;
    z: number;
    dirX: number;
    dirZ: number;
    edgeId: string | null;
    fromNodeId: string | null;
    toNodeId: string | null;
    edgeProgress: number;
    edgeLength: number;
    lateralOffset: number;
  } {
    const aheadSpots: SidewalkSpot[] = [];
    const nearbySpots: SidewalkSpot[] = [];

    for (let i = 0; i < this.map.sidewalkSpots.length; i++) {
      const s = this.map.sidewalkSpots[i];
      const dx = s.x - px;
      const dz = s.z - pz;
      const dist = Math.hypot(dx, dz);
      if (dist < SPAWN_DIST_MIN || dist > SPAWN_DIST_MAX) continue;
      nearbySpots.push(s);
      const dot = (dx * fwdX + dz * fwdZ) / Math.max(0.1, dist);
      if (dot > 0.15) {
        aheadSpots.push(s);
      }
    }

    const chosenSpot =
      aheadSpots.length > 0
        ? rng.pick(aheadSpots)
        : nearbySpots.length > 0
          ? rng.pick(nearbySpots)
          : null;

    if (chosenSpot) {
      const edge = this.map.graph.edgeMap.get(chosenSpot.edgeId);
      if (edge) {
        const placement = this.placementOnEdge(edge, chosenSpot.x, chosenSpot.z, rng);
        if (placement) {
          const d = Math.hypot(placement.x - px, placement.z - pz);
          if (d >= SPAWN_DIST_MIN - 2 && d <= SPAWN_DIST_MAX + 2) {
            return placement;
          }
        }
      }
    }

    // Secondary attempt: project ahead of player onto nearest road edge
    const probeDist = rng.range(45, 70);
    const probeX = px + fwdX * probeDist;
    const probeZ = pz + fwdZ * probeDist;
    const proj = this.map.graph.projectPoint(probeX, probeZ, fwdX, fwdZ, 80);
    if (proj) {
      const placement = this.placementOnEdge(proj.edge, proj.closestX, proj.closestZ, rng);
      if (placement) {
        const d = Math.hypot(placement.x - px, placement.z - pz);
        if (d >= SPAWN_DIST_MIN && d <= SPAWN_DIST_MAX) {
          return placement;
        }
      }
    }

    // Final fallback: cruise directly ahead-right of player
    const rightX = -fwdZ;
    const rightZ = fwdX;
    const dist = rng.range(42, 72);
    const side = rng.chance(0.5) ? 1 : -1;
    const lat = rng.range(3.5, 6.5) * side;
    return {
      x: px + fwdX * dist + rightX * lat,
      z: pz + fwdZ * dist + rightZ * lat,
      dirX: fwdX,
      dirZ: fwdZ,
      edgeId: null,
      fromNodeId: null,
      toNodeId: null,
      edgeProgress: 0,
      edgeLength: 0,
      lateralOffset: 0,
    };
  }

  private placementOnEdge(
    edge: RoadEdge,
    refX: number,
    refZ: number,
    rng: Rng
  ): {
    x: number;
    z: number;
    dirX: number;
    dirZ: number;
    edgeId: string;
    fromNodeId: string;
    toNodeId: string;
    edgeProgress: number;
    edgeLength: number;
    lateralOffset: number;
  } | null {
    const nA = this.map.graph.getNode(edge.from);
    const nB = this.map.graph.getNode(edge.to);
    if (!nA || !nB) return null;

    const forward = edge.isOneWay ? true : rng.chance(0.5);
    const fromNode = forward ? nA : nB;
    const toNode = forward ? nB : nA;

    const ex = toNode.x - fromNode.x;
    const ez = toNode.z - fromNode.z;
    const edgeLength = Math.max(1, Math.hypot(ex, ez));
    const dirX = ex / edgeLength;
    const dirZ = ez / edgeLength;

    const rawProgress = (refX - fromNode.x) * dirX + (refZ - fromNode.z) * dirZ;
    const edgeProgress = Math.max(0, Math.min(edgeLength, rawProgress));
    const rightX = -dirZ;
    const rightZ = dirX;
    const refLat = (refX - fromNode.x) * rightX + (refZ - fromNode.z) * rightZ;
    const sideSign = refLat < 0 ? -1 : 1;
    const lateralOffset = (edge.width * 0.5 + 0.6) * sideSign;

    return {
      x: fromNode.x + dirX * edgeProgress + rightX * lateralOffset,
      z: fromNode.z + dirZ * edgeProgress + rightZ * lateralOffset,
      dirX,
      dirZ,
      edgeId: edge.id,
      fromNodeId: fromNode.id,
      toNodeId: toNode.id,
      edgeProgress,
      edgeLength,
      lateralOffset,
    };
  }

  private syncRiderVisual(r: OneWheelRiderEntity, dt: number, timeSec: number): void {
    const wanted = Math.atan2(r.dirX, r.dirZ) - r.heading;
    const diff = Math.atan2(Math.sin(wanted), Math.cos(wanted));
    const turn = THREE.MathUtils.clamp(diff * 5, -TURN_SPEED, TURN_SPEED);
    r.turnRate += (turn - r.turnRate) * (1 - Math.exp(-dt * 8));
    r.heading += r.turnRate * dt;
    const { root, boardTilt, wheel } = r.visual;
    root.position.set(r.x, r.y + GROUND_LIFT, r.z);
    root.rotation.y = r.heading;

    // Spin the tyre, carve gently from side to side, lean into bends and follow the slope
    const carve = Math.sin(timeSec * 2.1 + r.phase);
    wheel.rotation.x += (r.speed * dt) / WHEEL_RADIUS;
    boardTilt.rotation.z = -r.turnRate * LEAN + carve * 0.06;
    boardTilt.rotation.y = carve * -0.09;
    const fx = Math.sin(r.heading) * 0.5;
    const fz = Math.cos(r.heading) * 0.5;
    const rise = this.map.heightMap.sample(r.x + fx, r.z + fz) - this.map.heightMap.sample(r.x - fx, r.z - fz);
    boardTilt.rotation.x = -Math.atan(rise) + 0.03 + Math.sin(timeSec * 1.3 + r.phase) * 0.025;

    // Animate golden/cyan floating arrow and ground ring
    r.visual.markerArrow.position.y = 2.75 + Math.sin(timeSec * 5.2 + r.phase) * 0.18;
    r.visual.markerArrow.rotation.y = timeSec * 2.2;
    const pulse = 1 + Math.sin(timeSec * 4.8 + r.phase) * 0.08;
    r.visual.markerRing.scale.set(pulse, 1, pulse);
  }
}
