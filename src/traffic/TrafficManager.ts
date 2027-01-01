import * as THREE from 'three';
import { BALANCE } from '../core/config/balance';
import { YELLOW_CLASSIC_CONFIG } from '../core/config/vehicle';
import { Rng } from '../core/Rng';
import { PhysicsWorld } from '../physics/PhysicsWorld';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { MapDefinition } from '../world/mapData';
import { RoadEdge, isTwoLaneCarriageway } from '../world/RoadGraph';
import { Footprint, footprintsTouch } from './footprint';
import { RIDE_CLEARANCE, TrafficCar, TrafficTurnCurve, pickTrafficKindForPoolIndex } from './TrafficCar';
import { TrafficLights } from './TrafficLights';

export interface NearMissHit {
  relSpeed: number;
  distance: number;
  carId: number;
}

/** Metres beyond the usual that a car may be away from a taxi in a barrel roll and still count as a near miss */
const ROLL_REACH = 4.5;

/** Cars wake up in the physics when something is about to come this close to them, in metres. */
const WAKE_MARGIN = 0.12;
/** Seconds after which a car that nothing has touched after all drives on */
const WAKE_TIME = 0.2;
/** Wrecks slower than this (m/s) push nobody around */
const WAKING_SPEED = 3;
const MAX_WAKES_PER_STEP = 4;

/** How fast cars move over for a horn or a siren, in m/s. */
const SWERVE_SPEED = 6.5;

/** Someone on the ground, seen from above. */
export interface LyingPerson {
  x: number;
  z: number;
}

/** Drivers notice someone on the ground from this far, and leave this much room beside their car. */
const SIGHT = 22;
const LYING_ROOM = 1.15;

/** Dedicated cyclist pool size added on top of BALANCE.trafficMaxCount so cyclists never crowd out cars. */
export const CYCLIST_POOL_COUNT = 10;
/** Police cars that only come when they are called */
export const BACKUP_POOL_COUNT = 9;
/** Drivers make way for a police car on a chase from this far */
const MAKE_WAY = 45;

/**
 * Computes the right-edge lateral lane offset for a cyclist on a road edge:
 * always farther to the right (closer to the curb) than regular car lanes while staying on asphalt.
 */
export function computeCyclistLaneOffset(
  edge: Pick<RoadEdge, 'width' | 'lanesPerDir' | 'isOneWay' | 'isRoundabout'>
): number {
  const halfW = edge.width * 0.5;
  const maxLane = Math.max(1, edge.lanesPerDir);
  const laneW = halfW / maxLane;
  const curbMargin = Math.min(0.85, Math.max(0.45, laneW * 0.25));
  return Math.max(0.5, halfW - curbMargin);
}

/** Computes a regular motor vehicle's lateral lane offset for a given lane index. */
export function computeCarLaneOffset(
  edge: Pick<RoadEdge, 'width' | 'lanesPerDir' | 'isOneWay'> & Partial<Pick<RoadEdge, 'roadType'>>,
  laneIdx: number
): number {
  const maxLane = Math.max(1, edge.lanesPerDir);
  const clampedIdx = Math.max(0, Math.min(maxLane - 1, laneIdx));
  const laneW = (edge.width * 0.5) / maxLane;
  if (edge.isOneWay && maxLane === 1) {
    // On a main road everyone keeps to the right-hand lane.
    return isTwoLaneCarriageway(edge) ? edge.width * 0.21 : 0;
  }
  if (edge.isOneWay && maxLane > 1) {
    return (clampedIdx - (maxLane - 1) * 0.5) * laneW;
  }
  return (clampedIdx + 0.5) * laneW;
}

function getTurnMargin(edgeLength: number, isRoundabout = false): number {
  return isRoundabout ? Math.min(2.8, edgeLength * 0.22) : Math.min(10.5, edgeLength * 0.28);
}

function sampleBezier(
  p0x: number,
  p0z: number,
  p1x: number,
  p1z: number,
  p2x: number,
  p2z: number,
  u: number
): { x: number; z: number; tx: number; tz: number } {
  const omt = 1 - u;
  const x = omt * omt * p0x + 2 * omt * u * p1x + u * u * p2x;
  const z = omt * omt * p0z + 2 * omt * u * p1z + u * u * p2z;
  const tx = 2 * omt * (p1x - p0x) + 2 * u * (p2x - p1x);
  const tz = 2 * omt * (p1z - p0z) + 2 * u * (p2z - p1z);
  return { x, z, tx, tz };
}

function computeBezierArcLength(
  p0x: number,
  p0z: number,
  p1x: number,
  p1z: number,
  p2x: number,
  p2z: number
): number {
  const steps = 10;
  let total = 0;
  let prevX = p0x;
  let prevZ = p0z;
  for (let s = 1; s <= steps; s++) {
    const pt = sampleBezier(p0x, p0z, p1x, p1z, p2x, p2z, s / steps);
    total += Math.hypot(pt.x - prevX, pt.z - prevZ);
    prevX = pt.x;
    prevZ = pt.z;
  }
  return Math.max(1.0, total);
}

/**
 * Pooled traffic manager (§7.1):
 * - 34..60 active cars around the player (scales with tier, Rush Hour, and traffic.density)
 * - Smooth quadratic Bezier turns through intersections (left, right, straight, U-turns at dead ends)
 * - Red-light stopping without despawning; stuck despawn only when truly gridlocked & out of close view
 * - Knocked dynamic physics on collision or Shockwave
 * - Horn reaction (stronger with Loud Horn)
 * - Near-miss detection
 */
export class TrafficManager {
  public readonly group = new THREE.Group();
  public readonly cars: TrafficCar[] = [];
  public readonly cyclists: TrafficCar[] = [];
  /** On the road during a chase and for a little while after it. Whoever calls them spawns them. */
  public readonly backup: TrafficCar[] = [];
  /** Everything on four wheels */
  private readonly motor: TrafficCar[] = [];
  private readonly allTraffic: TrafficCar[] = [];
  private readonly carById = new Map<number, TrafficCar>();
  private readonly candidateEdges: RoadEdge[];
  private readonly cyclistCandidateEdges: RoadEdge[];
  private spawnCooldown = 0;
  private cyclistSpawnCooldown = 0;
  /** Everyone this close to the taxi pulls over and stops; 0 = no siren */
  public sirenRadius = 0;

  /** People who lie somewhere after they were run over; kept up to date by whoever sets it. */
  peopleLying: readonly LyingPerson[] = [];
  /** Police cars that have their siren on; kept up to date by whoever sets it. */
  sirens: readonly TrafficCar[] = [];
  private readonly dodging = new Set<TrafficCar>();

  constructor(
    private readonly map: MapDefinition,
    physics: PhysicsWorld,
    private readonly lights: TrafficLights
  ) {
    this.candidateEdges = map.graph.edges.filter((e) => !e.isShortcut && e.length >= 45);
    const nonHighwayEdges = this.candidateEdges.filter((e) => e.roadType !== 'highway');
    this.cyclistCandidateEdges = nonHighwayEdges.length > 0 ? nonHighwayEdges : this.candidateEdges;

    for (let i = 0; i < BALANCE.trafficMaxCount; i++) {
      const car = new TrafficCar(i + 1, pickTrafficKindForPoolIndex(i), physics, map.busModel);
      this.cars.push(car);
      this.motor.push(car);
      this.add(car);
    }

    for (let i = 0; i < CYCLIST_POOL_COUNT; i++) {
      const cyclist = new TrafficCar(BALANCE.trafficMaxCount + i + 1, 'cyclist', physics);
      this.cyclists.push(cyclist);
      this.add(cyclist);
    }

    for (let i = 0; i < BACKUP_POOL_COUNT; i++) {
      const car = new TrafficCar(BALANCE.trafficMaxCount + CYCLIST_POOL_COUNT + i + 1, 'police', physics);
      this.backup.push(car);
      this.motor.push(car);
      this.add(car);
    }
  }

  private add(car: TrafficCar): void {
    this.allTraffic.push(car);
    this.carById.set(car.id, car);
    this.group.add(car.mesh);
  }

  reset(): void {
    for (const c of this.allTraffic) {
      c.despawn();
    }
    this.spawnCooldown = 0;
    this.cyclistSpawnCooldown = 0;
    this.sirenRadius = 0;
    this.sirens = [];
  }

  /** Call before each physics step. */
  rememberPoses(): void {
    for (const c of this.allTraffic) if (c.active) c.rememberPose();
  }

  /** Draws the traffic between two physics steps, or it would judder on every screen that isn't at 60 Hz. */
  renderFrame(alpha: number): void {
    for (const c of this.allTraffic) if (c.active) c.draw(alpha);
  }

  getCarById(id: number): TrafficCar | undefined {
    return this.carById.get(id);
  }

  /** All cars and cyclists, also those that are not on the road right now. */
  get everyone(): readonly TrafficCar[] {
    return this.allTraffic;
  }

  /**
   * Pre-impact pass run before physics.step(): switches every kinematic traffic car that the taxi is about to touch
   * into a dynamic rigid body, so that Rapier never treats it as an infinite-mass battering ram. Cars that it only
   * passes, however closely, drive on.
   */
  preparePlayerCollisions(player: ArcadeVehicle, dt = 1 / 60): void {
    if (player.isGhost || player.isAboveTraffic) return;
    this.wakeInTheWayOf(player.footprint(), player.velocity, player.currPosition.y, dt);
  }

  /**
   * The same for wrecks that slide or fly into the traffic, up to the given link of the chain, and for
   * police cars on a chase.
   */
  preparePileUps(dt: number, maxGeneration: number): void {
    let left = MAX_WAKES_PER_STEP;
    for (const wreck of this.allTraffic) {
      if (left <= 0) return;
      if (!wreck.active || wreck.crushed) continue;
      if (!wreck.driver && (!wreck.struck || wreck.generation >= maxGeneration)) continue;
      const { vx, vz } = wreck.motion;
      if (vx * vx + vz * vz < WAKING_SPEED * WAKING_SPEED) continue;
      left -= this.wakeInTheWayOf(wreck.footprint(), { x: vx, z: vz }, wreck.y, dt, left);
    }
  }

  /** Looks two steps ahead. Returns how many cars it woke. */
  private wakeInTheWayOf(
    area: Footprint,
    velocity: { x: number; z: number },
    y: number,
    dt: number,
    most = Infinity
  ): number {
    let woken = 0;
    for (const c of this.allTraffic) {
      if (!c.active || c.knocked || c.driver || c.frozenFor > 0 || Math.abs(c.y - y) > 2.6) continue;
      const vx = (velocity.x - c.dirX * c.speed) * dt * 2;
      const vz = (velocity.z - c.dirZ * c.speed) * dt * 2;
      const way = Math.hypot(vx, vz);
      const reach = way + area.halfLength + c.spec.l * 0.5 + 2;
      if ((c.x - area.x) ** 2 + (c.z - area.z) ** 2 > reach * reach) continue;
      const target = c.footprint();
      const looks = Math.ceil(way / 1.2);
      for (let i = 0; i <= looks; i++) {
        const t = looks === 0 ? 0 : i / looks;
        if (!footprintsTouch({ ...area, x: area.x + vx * t, z: area.z + vz * t }, target, WAKE_MARGIN)) continue;
        c.wakeDynamicForCollision();
        woken++;
        break;
      }
      if (woken >= most) break;
    }
    return woken;
  }

  /** Shockwave (#24): blast all traffic within radius away. Returns the blasted cars. */
  pushTrafficAround(x: number, z: number, radius: number, force: number, carsOnly = false): TrafficCar[] {
    const blasted: TrafficCar[] = [];
    const r2 = radius * radius;
    for (const c of carsOnly ? this.motor : this.allTraffic) {
      if (!c.active) continue;
      const dx = c.x - x;
      const dz = c.z - z;
      const d2 = dx * dx + dz * dz;
      if (d2 <= r2 && d2 > 0.01) {
        const d = Math.sqrt(d2);
        const nx = dx / d;
        const nz = dz / d;
        const falloff = 1 - (d / radius) * 0.45;
        // Tumbles over backwards, away from the blast
        const spin = { x: nz * 3 * falloff, y: (Math.random() - 0.5) * 3, z: -nx * 3 * falloff };
        c.launch(nx * force * falloff, 4.5 * falloff, nz * force * falloff, spin);
        blasted.push(c);
      }
    }
    return blasted;
  }

  /** Horn reaction (§7.1 + Loud Horn #10): cars & cyclists ahead swerve aside. */
  reactToHorn(px: number, pz: number, fwdX: number, fwdZ: number, loud: boolean): void {
    const range = loud ? 58 : 30;
    const carSwerveMag = loud ? 4.4 : 2.1;
    const cyclistSwerveMag = loud ? 1.05 : 0.6;
    for (const c of this.allTraffic) {
      if (!c.active || c.knocked || c.driver) continue;
      const dx = c.x - px;
      const dz = c.z - pz;
      const dist = Math.hypot(dx, dz);
      if (dist > range || dist < 1) continue;
      const dot = (dx * fwdX + dz * fwdZ) / dist;
      if (dot > 0.35) {
        c.swerveTarget = c.isCyclist ? cyclistSwerveMag : carSwerveMag;
        c.swerveTimer = loud ? 3.5 : 2.0;
      }
    }
  }

  /** Cars, vans and lorries on the road that pass the test, nearest to the point first. */
  private motorVehicles(x: number, z: number, radius: number, test: (c: TrafficCar) => boolean): TrafficCar[] {
    const distSq = (c: TrafficCar) => (c.x - x) ** 2 + (c.z - z) ** 2;
    return this.motor
      .filter((c) => c.active && !c.crushed && !c.flying && distSq(c) <= radius * radius && test(c))
      .sort((a, b) => distSq(a) - distSq(b));
  }

  /** The nearest car within reach that has not been hit yet. */
  nearestCar(x: number, z: number, radius: number, except?: TrafficCar): TrafficCar | null {
    return this.motorVehicles(x, z, radius, (c) => !c.knocked && c !== except)[0] ?? null;
  }

  /**
   * The nearest car in a lane of the given half width ahead of a point, wrecks included. With
   * `sameWay` it has to be driving, and in the same direction.
   */
  carAhead(
    from: { x: number; z: number; dirX: number; dirZ: number },
    maxDistance: number,
    halfWidth: number,
    sameWay = false
  ): TrafficCar | null {
    const ahead = this.motorVehicles(from.x, from.z, maxDistance, (c) => {
      const dx = c.x - from.x;
      const dz = c.z - from.z;
      const along = dx * from.dirX + dz * from.dirZ;
      const across = Math.abs(dz * from.dirX - dx * from.dirZ);
      if (along <= 0 || across > halfWidth) return false;
      return !sameWay || (!c.knocked && c.dirX * from.dirX + c.dirZ * from.dirZ > 0.7);
    });
    return ahead[0] ?? null;
  }

  /** How far to the right a car can go until it stands with two wheels on the kerb. */
  private distanceToKerb(c: TrafficCar, edge: RoadEdge): number {
    const room = edge.width * 0.5 - c.laneOffset - c.spec.w * 0.5 + 0.8;
    // Leaves some of it to the cars in the next lane
    return Math.max(0.5, edge.lanesPerDir > 1 ? Math.min(2.6, room) : room);
  }

  /**
   * On one-way streets cars drive in the middle, and the taxi may be about to pass one on its right.
   * Such a car would only get in the way by moving over.
   */
  private wouldCutAcross(c: TrafficCar, taxi: ArcadeVehicle): boolean {
    if (c.dirX * taxi.forwardDir.x + c.dirZ * taxi.forwardDir.z < 0.5) return false;
    const dx = c.x - taxi.currPosition.x;
    const dz = c.z - taxi.currPosition.z;
    const ahead = dx * c.dirX + dz * c.dirZ;
    const toTheLeft = dx * c.dirZ - dz * c.dirX;
    const besideTheTaxi = (c.spec.w + YELLOW_CLASSIC_CONFIG.chassisWidth) * 0.5 - 0.2;
    return toTheLeft > besideTheTaxi && ahead > -8 && ahead < 8 + taxi.speed;
  }

  /** Police cars that are fit to drive and not on their way home, the nearest one first. */
  policeNear(x: number, z: number, radius: number): TrafficCar[] {
    const onDuty = (c: TrafficCar) => c.spec.kind === 'police' && !c.knocked && !c.offDuty && c.frozenFor <= 0;
    return this.motorVehicles(x, z, radius, onDuty);
  }

  private hearsSiren(c: TrafficCar): boolean {
    return this.sirens.some((siren) => (siren.x - c.x) ** 2 + (siren.z - c.z) ** 2 < MAKE_WAY * MAKE_WAY);
  }

  /**
   * Vehicles that touch a rectangle on the road. Those that were just hit count as well, unless they
   * are flying or flat: a car about to crash into the taxi is a wreck to the physics a little earlier.
   */
  touching(area: Footprint, margin = 0): TrafficCar[] {
    return this.allTraffic.filter(
      (c) => c.active && !c.crushed && !c.flying && footprintsTouch(area, c.footprint(), margin)
    );
  }

  /** Turns everything within the radius to ice. Returns how many vehicles that were. */
  freezeAround(x: number, z: number, radius: number, seconds: number): number {
    let count = 0;
    for (const c of this.allTraffic) {
      if ((c.x - x) ** 2 + (c.z - z) ** 2 <= radius * radius && c.freeze(seconds)) count++;
    }
    return count;
  }

  update(
    dt: number,
    player: ArcadeVehicle,
    targetCount: number,
    rng: Rng,
    detectNearMisses: boolean
  ): NearMissHit[] {
    const nearMisses: NearMissHit[] = [];
    const px = player.currPosition.x;
    const pz = player.currPosition.z;
    const clampedTarget = Math.max(10, Math.min(BALANCE.trafficMaxCount, Math.round(targetCount)));

    let activeCount = 0;
    for (const c of this.cars) {
      if (c.active) activeCount++;
    }

    // How much further out than usual traffic appears, because the taxi gets there so soon
    const lead = Math.max(0, player.speed * BALANCE.trafficSpawnLeadSeconds - BALANCE.trafficSpawnMin);

    // Spawn motor vehicles up to targetCount
    this.spawnCooldown -= dt;
    if (activeCount < clampedTarget && this.spawnCooldown <= 0) {
      const toSpawn = Math.min(3, clampedTarget - activeCount);
      for (let s = 0; s < toSpawn; s++) {
        this.trySpawnCar(px, pz, lead, rng);
      }
      this.spawnCooldown = 0.25;
    }

    // Spawn cyclists independently so they never crowd out regular traffic cars
    let activeCyclistCount = 0;
    for (const c of this.cyclists) {
      if (c.active) activeCyclistCount++;
    }
    const targetCyclists = Math.max(
      4,
      Math.min(
        this.cyclists.length,
        Math.round((clampedTarget / BALANCE.trafficMaxCount) * this.cyclists.length)
      )
    );
    this.cyclistSpawnCooldown -= dt;
    if (activeCyclistCount < targetCyclists && this.cyclistSpawnCooldown <= 0) {
      const toSpawn = Math.min(2, targetCyclists - activeCyclistCount);
      for (let s = 0; s < toSpawn; s++) {
        this.trySpawnCyclist(px, pz, lead, rng);
      }
      this.cyclistSpawnCooldown = 0.35;
    }

    const despawnSq = (BALANCE.trafficDespawnDist + lead) ** 2;

    for (let i = 0; i < this.allTraffic.length; i++) {
      const c = this.allTraffic[i];
      if (!c.active) continue;

      if (c.driver) continue;

      if (c.nearMissCooldown > 0) c.nearMissCooldown -= dt;

      if (c.knocked && !c.struck && !c.crushed && c.knockedTimer > WAKE_TIME) c.driveOn();

      if (c.knocked) {
        const stays = c.updateWreck(dt);
        const distSq = (c.x - px) ** 2 + (c.z - pz) ** 2;
        if (!stays || c.knockedTimer >= BALANCE.trafficKnockedDespawnTime || distSq > despawnSq || c.y < -20) {
          c.despawn();
        }
        continue;
      }

      // Despawn when far out of range
      const distPlayerSq = (c.x - px) ** 2 + (c.z - pz) ** 2;
      if (distPlayerSq > despawnSq) {
        c.despawn();
        continue;
      }

      if (c.frozenFor > 0) {
        c.frozenFor = Math.max(0, c.frozenFor - dt);
        continue;
      }

      const pullsOver =
        !c.isCyclist &&
        c.edge !== null &&
        !c.turn &&
        (distPlayerSq < this.sirenRadius * this.sirenRadius || this.hearsSiren(c));
      if (pullsOver) {
        // Whoever has begun to move over also finishes it
        if (c.swerveOffset > 0 || !this.wouldCutAcross(c, player)) c.swerveTarget = this.distanceToKerb(c, c.edge!);
        c.swerveTimer = 0.8;
      }

      // Move over smoothly, and back once the horn or siren is forgotten. Going round someone comes first
      const asideBefore = c.swerveOffset;
      if (c.swerveTimer > 0) {
        c.swerveTimer -= dt;
        if (c.swerveTimer <= 0) c.swerveTarget = 0;
      }
      if (pullsOver || !this.dodging.has(c)) {
        const step = SWERVE_SPEED * dt;
        c.swerveOffset += THREE.MathUtils.clamp(c.swerveTarget - c.swerveOffset, -step, step);
      }

      // Compute current heading basis for braking/yielding checks
      let dirX = c.dirX;
      let dirZ = c.dirZ;
      let desiredSpeed = c.isCyclist ? c.cruiseSpeed : 12;
      let waitingAtRedLight = false;

      if (c.turn) {
        if (c.isCyclist) {
          desiredSpeed = c.turn.isSharpTurn
            ? Math.min(c.cruiseSpeed * 0.75, 4.8)
            : Math.min(c.cruiseSpeed, c.turn.nextEdge.speedLimit * 0.6);
        } else {
          desiredSpeed = c.turn.isSharpTurn
            ? Math.min(c.turn.nextEdge.speedLimit * 0.7, 9.0)
            : c.turn.nextEdge.speedLimit * 0.85;
        }
      } else {
        const edge = c.edge;
        if (!edge || edge.blocked) {
          // Only despawn blocked-road traffic if out of immediate sight, else U-turn cleanly
          if (distPlayerSq > 50 * 50 || !edge) {
            c.despawn();
            continue;
          }
          c.forward = !c.forward;
          c.progress = Math.max(1, edge.length - c.progress);
        }

        const curEdge = c.edge!;
        const fromN = this.map.graph.getNode(c.forward ? curEdge.from : curEdge.to)!;
        const toN = this.map.graph.getNode(c.forward ? curEdge.to : curEdge.from)!;
        const dx = toN.x - fromN.x;
        const dz = toN.z - fromN.z;
        const len = Math.max(0.01, Math.hypot(dx, dz));
        dirX = dx / len;
        dirZ = dz / len;

        desiredSpeed = c.isCyclist
          ? Math.min(c.cruiseSpeed, curEdge.speedLimit * 0.6)
          : curEdge.speedLimit * 0.85;
        const turnMargin = getTurnMargin(len, curEdge.isRoundabout);
        const distToStopLine = len - turnMargin - c.progress;

        // Yield to circulating traffic when entering a roundabout
        if (!curEdge.isRoundabout && distToStopLine > -1.0 && distToStopLine < 11.0) {
          const toAdj = this.map.graph.adjacency.get(toN.id) ?? [];
          const rbEdge = toAdj.find((a) => a.edge.isRoundabout);
          if (rbEdge?.edge.roundaboutId) {
            const rbId = rbEdge.edge.roundaboutId;
            let mustYield = false;
            for (let j = 0; j < this.allTraffic.length; j++) {
              if (i === j) continue;
              const o = this.allTraffic[j];
              if (!o.active || o.knocked) continue;
              const inSameRb =
                o.edge?.roundaboutId === rbId || o.turn?.nextEdge.roundaboutId === rbId;
              if (!inSameRb) continue;
              const toNodeX = toN.x - o.x;
              const toNodeZ = toN.z - o.z;
              const distToEntry = Math.hypot(toNodeX, toNodeZ);
              if (distToEntry < 18.0 && toNodeX * o.dirX + toNodeZ * o.dirZ > 0) {
                mustYield = true;
                break;
              }
            }
            if (mustYield) {
              desiredSpeed = Math.min(desiredSpeed, Math.max(0, (distToStopLine - 1.2) * 1.1));
              if (distToStopLine <= 2.4) {
                desiredSpeed = 0;
              }
            }
          }
        }

        // Stop neatly BEFORE the intersection stop line on a red light (never inside a roundabout)
        if (
          !curEdge.isRoundabout &&
          toN.hasTrafficLight &&
          distToStopLine > -1.0 &&
          distToStopLine < 14.0 &&
          this.lights.isRedForDirection(toN.id, dirX, dirZ)
        ) {
          desiredSpeed = Math.min(desiredSpeed, Math.max(0, (distToStopLine - 1.5) * 1.1));
          if (distToStopLine <= 3.0) {
            desiredSpeed = 0;
            waitingAtRedLight = true;
          }
        }
      }

      const rightX = -dirZ;
      const rightZ = dirX;

      // Brake for another traffic vehicle directly ahead along current heading
      const lookAheadDist = c.isCyclist ? 10 : 16;
      for (let j = 0; j < this.allTraffic.length; j++) {
        if (i === j) continue;
        const o = this.allTraffic[j];
        if (!o.active || o.crushed || o.flying) continue;
        const ox = o.x - c.x;
        const oz = o.z - c.z;
        const ahead = ox * dirX + oz * dirZ;
        if (ahead > 1.2 && ahead < lookAheadDist) {
          const lat = Math.abs(ox * rightX + oz * rightZ);
          const latLimit =
            c.isCyclist || o.isCyclist ? (c.spec.w + o.spec.w) * 0.5 + 0.35 : 2.25;
          if (lat < latLimit) {
            // Check if the other vehicle is moving in roughly the same or crossing direction
            const headDot = o.dirX * dirX + o.dirZ * dirZ;
            if (headDot > -0.4 || o.struck) {
              const safeGap = (c.spec.l + o.spec.l) * 0.5 + (c.isCyclist ? 1.8 : 2.4);
              desiredSpeed = Math.min(desiredSpeed, Math.max(0, (ahead - safeGap) * 1.5));
            }
          }
        }
      }

      // Brake gently if player is directly in front
      const pdx = px - c.x;
      const pdz = pz - c.z;
      const pAhead = pdx * dirX + pdz * dirZ;
      if (pAhead > 1.5 && pAhead < 14) {
        const pLat = Math.abs(pdx * rightX + pdz * rightZ);
        if (pLat < (c.isCyclist ? 1.7 : 2.3)) {
          desiredSpeed = Math.min(desiredSpeed, 0);
        }
      }

      desiredSpeed = pullsOver ? 0 : this.steerRoundPeople(c, dirX, dirZ, desiredSpeed, dt);

      // Smooth accel / braking
      const accelRate = c.isCyclist ? 4.2 : 6.8;
      const brakeRate = c.isCyclist ? 11.0 : 15.0;
      const rate = desiredSpeed > c.speed ? accelRate : brakeRate;
      c.speed += Math.sign(desiredSpeed - c.speed) * Math.min(Math.abs(desiredSpeed - c.speed), rate * dt);

      // Stuck timeout: NEVER despawn while waiting at a red light, and only despawn gridlocked cars far from player!
      if (c.speed < 0.6 && !waitingAtRedLight) {
        c.stuckTimer += dt;
        if (c.stuckTimer >= BALANCE.trafficStuckTimeout + 10 && distPlayerSq > 65 * 65) {
          c.despawn();
          continue;
        }
      } else {
        c.stuckTimer = 0;
      }

      let nx = c.x;
      let ny = c.y;
      let nz = c.z;
      let nyaw = c.yaw;
      let moveDirX = dirX;
      let moveDirZ = dirZ;

      if (c.turn) {
        // Follow smooth quadratic Bezier curve through the intersection!
        const turn = c.turn;
        turn.distTraveled += c.speed * dt;
        const u = Math.min(1, turn.distTraveled / turn.arcLength);
        const pt = sampleBezier(turn.p0x, turn.p0z, turn.p1x, turn.p1z, turn.p2x, turn.p2z, u);
        const tLen = Math.hypot(pt.tx, pt.tz);
        if (tLen > 0.001) {
          moveDirX = pt.tx / tLen;
          moveDirZ = pt.tz / tLen;
        }
        nx = pt.x;
        nz = pt.z;
        ny = this.map.heightMap.sample(nx, nz) + c.spec.h * 0.5 + RIDE_CLEARANCE;
        nyaw = Math.atan2(-moveDirX, -moveDirZ);

        if (u >= 1) {
          // Seamlessly hand off onto the outgoing road edge with zero jump!
          c.edge = turn.nextEdge;
          c.forward = turn.nextForward;
          c.laneOffset = turn.nextLaneOffset;
          c.progress = turn.nextStartProgress;
          c.turn = null;
        }
      } else {
        const edge = c.edge!;
        const fromN = this.map.graph.getNode(c.forward ? edge.from : edge.to)!;
        const toN = this.map.graph.getNode(c.forward ? edge.to : edge.from)!;
        const dx = toN.x - fromN.x;
        const dz = toN.z - fromN.z;
        const len = Math.max(0.01, Math.hypot(dx, dz));
        const turnMargin = getTurnMargin(len, edge.isRoundabout);

        c.progress += c.speed * dt;

        // Reached intersection entry -> start smooth Bezier turn/crossing curve!
        if (c.progress >= len - turnMargin) {
          const turnCurve = this.createIntersectionTurn(c, edge, fromN, toN, len, turnMargin, rng);
          c.turn = turnCurve;
          const pt = sampleBezier(
            turnCurve.p0x,
            turnCurve.p0z,
            turnCurve.p1x,
            turnCurve.p1z,
            turnCurve.p2x,
            turnCurve.p2z,
            0
          );
          nx = pt.x;
          nz = pt.z;
          ny = this.map.heightMap.sample(nx, nz) + c.spec.h * 0.5 + RIDE_CLEARANCE;
          const tLen = Math.hypot(pt.tx, pt.tz);
          if (tLen > 0.001) {
            moveDirX = pt.tx / tLen;
            moveDirZ = pt.tz / tLen;
          } else {
            moveDirX = dx / len;
            moveDirZ = dz / len;
          }
          nyaw = Math.atan2(-moveDirX, -moveDirZ);
        } else {
          const tFrac = Math.max(0, Math.min(1, c.progress / len));
          if (edge.isRoundabout && edge.roundaboutCenter) {
            const cx = edge.roundaboutCenter.x;
            const cz = edge.roundaboutCenter.z;
            const a0 = Math.atan2(fromN.z - cz, fromN.x - cx);
            const r0 = Math.hypot(fromN.x - cx, fromN.z - cz);
            const a1 = Math.atan2(toN.z - cz, toN.x - cx);
            const r1 = Math.hypot(toN.x - cx, toN.z - cz);
            let da = a1 - a0;
            while (da > Math.PI) da -= Math.PI * 2;
            while (da < -Math.PI) da += Math.PI * 2;
            const ang = a0 + da * tFrac;
            const rad = r0 + (r1 - r0) * tFrac + c.laneOffset + c.swerveOffset;
            nx = cx + Math.cos(ang) * rad;
            nz = cz + Math.sin(ang) * rad;
            const sign = da >= 0 ? 1 : -1;
            const tx = -Math.sin(ang) * sign;
            const tz = Math.cos(ang) * sign;
            const tLen = Math.max(0.001, Math.hypot(tx, tz));
            moveDirX = tx / tLen;
            moveDirZ = tz / tLen;
            ny = this.map.heightMap.sample(nx, nz) + c.spec.h * 0.5 + RIDE_CLEARANCE;
            nyaw = Math.atan2(-moveDirX, -moveDirZ);
          } else {
            moveDirX = dx / len;
            moveDirZ = dz / len;
            const rx = -moveDirZ;
            const rz = moveDirX;
            const lat = c.laneOffset + c.swerveOffset;
            nx = fromN.x + dx * tFrac + rx * lat;
            nz = fromN.z + dz * tFrac + rz * lat;
            ny = this.map.heightMap.sample(nx, nz) + c.spec.h * 0.5 + RIDE_CLEARANCE;
            nyaw = Math.atan2(-moveDirX, -moveDirZ);
          }
        }
      }

      const slopePitch = this.map.heightMap.sampleSlope(nx, nz, moveDirX, moveDirZ);
      // Nose points where the car is going while it moves over
      const swerveYaw = dt > 0 ? Math.atan2((c.swerveOffset - asideBefore) / dt, Math.max(9, c.speed)) * 0.5 : 0;
      c.setKinematicPose(nx, ny, nz, nyaw - swerveYaw, slopePitch);
      c.updateAnimation(dt);

      // Near miss check (§9.4)
      if (detectNearMisses && c.nearMissCooldown <= 0 && !player.isGhost) {
        const halfSumX = (c.spec.w + 1.9) * 0.5;
        const halfSumZ = (c.spec.l + YELLOW_CLASSIC_CONFIG.chassisLength) * 0.5;
        const dist = Math.hypot(px - nx, pz - nz);
        const clearance = dist - Math.min(halfSumX, halfSumZ);
        const slack = player.isRolling ? ROLL_REACH : c.isCyclist ? 1.4 : 0;
        if (clearance > 0.1 && clearance <= BALANCE.styleNearMissRadius + slack) {
          const tvx = moveDirX * c.speed;
          const tvz = moveDirZ * c.speed;
          const relSpeed = Math.hypot(player.velocity.x - tvx, player.velocity.z - tvz);
          // As long as they still come closer it may yet turn into a crash
          const ahead = ((nx - px) * (player.velocity.x - tvx) + (nz - pz) * (player.velocity.z - tvz)) / relSpeed;
          if (relSpeed >= BALANCE.styleNearMissRelSpeed && ahead < 0.5) {
            c.nearMissCooldown = 3.0;
            nearMisses.push({ relSpeed, distance: clearance, carId: c.id });
          }
        }
      }
    }

    return nearMisses;
  }

  /** Drivers slow down for someone who lies in their way and pass beside them. Returns the speed they want. */
  private steerRoundPeople(c: TrafficCar, dirX: number, dirZ: number, speed: number, dt: number): number {
    // There is no swerving in the middle of a turn
    if (c.turn || !c.edge) {
      this.dodging.delete(c);
      return speed;
    }
    const room = c.spec.w * 0.5 + LYING_ROOM;
    const mostRight = c.edge.width * 0.5 - c.spec.w * 0.5 - c.laneOffset;
    let nearest = Infinity;
    let wanted = 0;
    for (const { x, z } of this.peopleLying) {
      const ahead = (x - c.x) * dirX + (z - c.z) * dirZ;
      if (ahead > SIGHT || ahead < -c.spec.l * 0.5 - 1 || ahead >= nearest) continue;
      // Seen from the middle of the lane, right is positive
      const side = (z - c.z) * dirX - (x - c.x) * dirZ + c.swerveOffset;
      if (Math.abs(side) > room) continue;
      nearest = ahead;
      const right = side + room;
      wanted = right < -(side - room) && right <= mostRight ? right : side - room;
    }
    if (nearest < Infinity) this.dodging.add(c);
    if (!this.dodging.has(c)) return speed;
    // Cars do not go sideways on the spot
    const step = Math.min(2.4, 0.6 + c.speed * 0.3) * dt;
    c.swerveOffset += THREE.MathUtils.clamp(wanted - c.swerveOffset, -step, step);
    if (nearest === Infinity) {
      if (Math.abs(c.swerveOffset) < 0.02) {
        c.swerveOffset = 0;
        this.dodging.delete(c);
      }
      return Math.min(speed, 8);
    }
    const clear = Math.abs(wanted - c.swerveOffset) < 0.25;
    return Math.min(speed, clear ? 5 : Math.max(1.4, (nearest - c.spec.l * 0.5 - 1.5) * 0.9));
  }

  /**
   * Builds a smooth C1-continuous quadratic Bezier curve from the incoming stop line
   * to the outgoing road lane (supports straight crossings, right/left turns, and dead-end U-turns).
   */
  private createIntersectionTurn(
    c: TrafficCar,
    edge: RoadEdge,
    fromN: { x: number; y: number; z: number; id: string },
    toN: { x: number; y: number; z: number; id: string },
    edgeLen: number,
    inMargin: number,
    rng: Rng
  ): TrafficTurnCurve {
    const d0x = (toN.x - fromN.x) / edgeLen;
    const d0z = (toN.z - fromN.z) / edgeLen;
    const r0x = -d0z;
    const r0z = d0x;

    // Entry point right at the stop line on the incoming lane
    const lat0 = c.laneOffset + c.swerveOffset * 0.35;
    const p0x = toN.x - d0x * inMargin + r0x * lat0;
    const p0z = toN.z - d0z * inMargin + r0z * lat0;
    const y0 = fromN.y + (toN.y - fromN.y) * ((edgeLen - inMargin) / edgeLen);

    const adj = this.map.graph.adjacency.get(toN.id) ?? [];
    const options = adj.filter(
      (a) => a.edge.id !== edge.id && !a.edge.isShortcut && !a.edge.blocked
    );

    let nextEdge: RoadEdge;
    let nextForward: boolean;

    if (options.length === 0) {
      // Dead end (e.g. riverbank): perform a smooth U-turn back onto the opposite lane instead of disappearing!
      nextEdge = edge;
      nextForward = !c.forward;
      c.roundaboutEntryEdgeId = null;
      c.roundaboutSteps = 0;
    } else if (edge.isRoundabout) {
      const filtered =
        c.roundaboutEntryEdgeId && options.length > 1
          ? options.filter((o) => o.edge.id !== c.roundaboutEntryEdgeId)
          : options;
      const ringOpts = filtered.filter((o) => o.edge.isRoundabout);
      const exitOpts = filtered.filter((o) => !o.edge.isRoundabout);

      let pick: { to: string; edge: RoadEdge };
      if (
        exitOpts.length > 0 &&
        (c.roundaboutSteps >= 4 || ringOpts.length === 0 || (c.roundaboutSteps >= 1 && rng.chance(0.45)))
      ) {
        pick = rng.pick(exitOpts);
        c.roundaboutEntryEdgeId = null;
        c.roundaboutSteps = 0;
      } else if (ringOpts.length > 0) {
        pick = ringOpts[0];
        c.roundaboutSteps++;
      } else {
        pick = rng.pick(filtered);
        c.roundaboutEntryEdgeId = null;
        c.roundaboutSteps = 0;
      }
      nextEdge = pick.edge;
      nextForward = pick.edge.from === toN.id;
    } else {
      // Weight choices nicely: ~50% straight when available, ~50% left/right turns
      // Cyclists prefer non-highway streets when available
      const candidateOptions = c.isCyclist
        ? (() => {
            const nonHighway = options.filter((o) => o.edge.roadType !== 'highway');
            return nonHighway.length > 0 ? nonHighway : options;
          })()
        : options;
      const weights = candidateOptions.map((opt) => {
        const destN = this.map.graph.getNode(opt.to)!;
        const ndx = destN.x - toN.x;
        const ndz = destN.z - toN.z;
        const nlen = Math.max(0.01, Math.hypot(ndx, ndz));
        const dot = (ndx / nlen) * d0x + (ndz / nlen) * d0z;
        return dot > 0.7 ? 1.8 : 1.0;
      });
      const pick = rng.weightedPick(candidateOptions, weights);
      nextEdge = pick.edge;
      nextForward = pick.edge.from === toN.id;
      if (nextEdge.isRoundabout) {
        c.roundaboutEntryEdgeId = edge.id;
        c.roundaboutSteps = 0;
      }
    }

    const outFrom = this.map.graph.getNode(nextForward ? nextEdge.from : nextEdge.to)!;
    const outTo = this.map.graph.getNode(nextForward ? nextEdge.to : nextEdge.from)!;
    const odx = outTo.x - outFrom.x;
    const odz = outTo.z - outFrom.z;
    const olen = Math.max(0.01, Math.hypot(odx, odz));
    const d2x = odx / olen;
    const d2z = odz / olen;
    const r2x = -d2z;
    const r2z = d2x;

    const maxLane = Math.max(1, nextEdge.lanesPerDir);
    const laneW = (nextEdge.width * 0.5) / maxLane;
    // Cyclists stay near the right edge of the lane; cars keep same lane index
    let nextLaneOffset: number;
    if (c.isCyclist) {
      nextLaneOffset = computeCyclistLaneOffset(nextEdge);
    } else if (nextEdge.isOneWay && maxLane === 1) {
      nextLaneOffset = computeCarLaneOffset(nextEdge, 0);
    } else if (nextEdge.isOneWay && maxLane > 1) {
      const idx = Math.min(maxLane - 1, Math.floor(Math.abs(c.laneOffset) / Math.max(1.5, laneW)));
      nextLaneOffset = (idx - (maxLane - 1) * 0.5) * laneW;
    } else {
      const desiredLaneIdx = Math.min(maxLane - 1, Math.floor(c.laneOffset / Math.max(1.5, laneW)));
      nextLaneOffset = (desiredLaneIdx + 0.5) * laneW;
    }
    const outMargin = getTurnMargin(olen, nextEdge.isRoundabout);

    const p2x = outFrom.x + d2x * outMargin + r2x * nextLaneOffset;
    const p2z = outFrom.z + d2z * outMargin + r2z * nextLaneOffset;
    const y2 = outFrom.y + (outTo.y - outFrom.y) * (outMargin / olen);

    const dot = d0x * d2x + d0z * d2z;
    let p1x: number;
    let p1z: number;
    let isSharpTurn = false;

    if (dot > 0.85) {
      // Straight crossing
      p1x = (p0x + p2x) * 0.5;
      p1z = (p0z + p2z) * 0.5;
    } else if (dot < -0.75) {
      // Smooth U-turn arc around the dead-end node
      p1x = (p0x + p2x) * 0.5 + d0x * 7.5;
      p1z = (p0z + p2z) * 0.5 + d0z * 7.5;
      isSharpTurn = true;
    } else {
      // Exact ray intersection of incoming & outgoing lane lines for natural right/left turn arcs!
      isSharpTurn = true;
      const det = d0z * d2x - d0x * d2z;
      if (Math.abs(det) > 0.08) {
        const sRaw = ((p2x - p0x) * -d2z - (p2z - p0z) * -d2x) / det;
        const s = Math.max(2.5, Math.min(inMargin * 1.55, sRaw));
        p1x = p0x + d0x * s;
        p1z = p0z + d0z * s;
      } else {
        p1x = toN.x;
        p1z = toN.z;
      }
    }

    const arcLength = computeBezierArcLength(p0x, p0z, p1x, p1z, p2x, p2z);
    return {
      p0x,
      p0z,
      p1x,
      p1z,
      p2x,
      p2z,
      y0,
      y2,
      arcLength,
      distTraveled: 0,
      isSharpTurn,
      nextEdge,
      nextForward,
      nextLaneOffset,
      nextStartProgress: outMargin,
    };
  }

  private trySpawnCar(px: number, pz: number, lead: number, rng: Rng): void {
    const inactive = this.cars.filter((c) => !c.active);
    if (inactive.length === 0) return;
    this.spawnCar(rng.pick(inactive), px, pz, BALANCE.trafficSpawnMin + lead, BALANCE.trafficSpawnMax + lead, rng);
  }

  /**
   * Puts a car on a street somewhere between the two distances from a point.
   * @param fits has the last word on the place
   * @returns false if no street was free
   */
  spawnCar(
    slot: TrafficCar,
    px: number,
    pz: number,
    near: number,
    far: number,
    rng: Rng,
    fits?: (x: number, z: number) => boolean
  ): boolean {
    for (let attempt = 0; attempt < 16; attempt++) {
      const edge = rng.pick(this.candidateEdges);
      if (edge.blocked) continue;
      const a = this.map.graph.getNode(edge.from)!;
      const b = this.map.graph.getNode(edge.to)!;
      const mx = (a.x + b.x) * 0.5;
      const mz = (a.z + b.z) * 0.5;
      const d = Math.hypot(mx - px, mz - pz);
      if (d < near || d > far) continue;

      const forward = edge.isOneWay ? true : rng.chance(0.5);
      const fromN = forward ? a : b;
      const toN = forward ? b : a;
      const dx = toN.x - fromN.x;
      const dz = toN.z - fromN.z;
      const len = Math.max(1, Math.hypot(dx, dz));
      const margin = getTurnMargin(len, edge.isRoundabout);
      const tMin = Math.min(0.4, (margin + 4) / len);
      const tMax = Math.max(tMin + 0.05, 1 - (margin + 6) / len);
      const t = rng.range(tMin, tMax);
      const maxLane = Math.max(1, edge.lanesPerDir);
      const laneOffset = computeCarLaneOffset(edge, rng.int(0, maxLane - 1));
      const dirX = dx / len;
      const dirZ = dz / len;
      const sx = fromN.x + dx * t - dirZ * laneOffset;
      const sz = fromN.z + dz * t + dirX * laneOffset;
      // A long street can reach much closer than its middle
      if (Math.hypot(sx - px, sz - pz) < near || (fits && !fits(sx, sz))) continue;
      const sy = this.map.heightMap.sample(sx, sz) + slot.spec.h * 0.5 + RIDE_CLEARANCE;

      if (
        this.allTraffic.some(
          (o) => o.active && Math.hypot(o.x - sx, o.z - sz) < (o.isCyclist ? 8 : 13)
        )
      ) {
        continue;
      }

      slot.spawnOnEdge(edge, forward, t * len, laneOffset, sx, sy, sz, Math.atan2(-dirX, -dirZ));
      return true;
    }
    return false;
  }

  private trySpawnCyclist(px: number, pz: number, lead: number, rng: Rng): void {
    const inactive = this.cyclists.filter((c) => !c.active);
    if (inactive.length === 0) return;
    const slot = rng.pick(inactive);

    for (let attempt = 0; attempt < 16; attempt++) {
      const edge = rng.pick(this.cyclistCandidateEdges);
      if (edge.blocked) continue;
      const a = this.map.graph.getNode(edge.from)!;
      const b = this.map.graph.getNode(edge.to)!;
      const mx = (a.x + b.x) * 0.5;
      const mz = (a.z + b.z) * 0.5;
      const d = Math.hypot(mx - px, mz - pz);
      if (d < BALANCE.trafficSpawnMin + lead || d > BALANCE.trafficSpawnMax + lead) continue;

      const forward = edge.isOneWay ? true : rng.chance(0.5);
      const fromN = forward ? a : b;
      const toN = forward ? b : a;
      const dx = toN.x - fromN.x;
      const dz = toN.z - fromN.z;
      const len = Math.max(1, Math.hypot(dx, dz));
      const margin = getTurnMargin(len, edge.isRoundabout);
      const tMin = Math.min(0.4, (margin + 4) / len);
      const tMax = Math.max(tMin + 0.05, 1 - (margin + 6) / len);
      const t = rng.range(tMin, tMax);
      const laneOffset = computeCyclistLaneOffset(edge);
      const dirX = dx / len;
      const dirZ = dz / len;
      const sx = fromN.x + dx * t - dirZ * laneOffset;
      const sz = fromN.z + dz * t + dirX * laneOffset;
      // A long street can reach much closer than its middle
      if (Math.hypot(sx - px, sz - pz) < BALANCE.trafficSpawnMin + lead) continue;
      const sy = this.map.heightMap.sample(sx, sz) + slot.spec.h * 0.5 + RIDE_CLEARANCE;

      if (this.allTraffic.some((o) => o.active && Math.hypot(o.x - sx, o.z - sz) < 9)) {
        continue;
      }

      slot.spawnOnEdge(edge, forward, t * len, laneOffset, sx, sy, sz, Math.atan2(-dirX, -dirZ));
      return;
    }
  }
}
