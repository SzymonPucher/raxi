import * as THREE from 'three';
import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { WaitingPassenger } from '../gameplay/PassengerSpawner';
import { TripLengthCategory, getTripColorHex } from '../gameplay/Passenger';
import { Crowd, GROUND_LIFT, Person } from '../people/Crowd';
import { Look, PASSENGER_LOOKS, lookOfSitter, lookOfWalker } from '../people/cast';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { BenchSeat } from '../world/MainSquare';
import { MapDefinition, SidewalkSpot } from '../world/mapData';
import { OneWheelManager, OneWheelRiderSnapshot, OneWheelVariant } from './OneWheelRider';

export type { OneWheelRiderSnapshot, OneWheelVariant };

interface DestinationMarker {
  group: THREE.Group;
  beamMat: THREE.MeshBasicMaterial;
  ring: THREE.Mesh;
  ringMat: THREE.MeshBasicMaterial;
  flagMat: THREE.MeshBasicMaterial;
  flagPivot: THREE.Group;
}

interface Pedestrian {
  id: number;
  active: boolean;
  inHotspot: boolean;
  x: number;
  y: number;
  z: number;
  anchorX: number;
  anchorZ: number;
  patrolRadius: number;
  vx: number;
  vz: number;
  walkDirX: number;
  walkDirZ: number;
  walkSpeed: number;
  stopped: boolean;
  diving: boolean;
  diveTimer: number;
  scareCooldown: number;
  chainTimer: number;
  respawnTimer: number;
  look: Look;
  /** Which way they face; they turn round on the spot rather than in an instant. */
  heading: number;
  /** Seconds left of getting up after a leap, and then of being cross with the driver. */
  recoverTimer: number;
  fistTimer: number;
  /** Seconds left of standing about, and until they stop for that again. */
  pauseTimer: number;
  nextPause: number;
  /** Null while not on the street, and always when the models are not loaded. */
  person: Person | null;
}

/** A line people walk up and down, on a sidewalk or across a pedestrian square */
interface PedWalk {
  /** Middle of the line */
  x: number;
  z: number;
  dirX: number;
  dirZ: number;
  /** People appear at most this far along the line from its middle, and this far beside it */
  spread: number;
  lateral: number;
  /** They turn round this far from the middle */
  patrolRadius: number;
}

interface PedHotspot {
  x: number;
  z: number;
  radius: number;
  densityWeight: number;
  walks: PedWalk[];
}

export interface PedExplosionEvent {
  x: number;
  y: number;
  z: number;
  isChain: boolean;
  wasPassenger: boolean;
  passengerId?: string;
  bonusTimeSeconds?: number;
  oneWheelVariant?: OneWheelVariant;
}

export interface PedImpactResult {
  explosions: PedExplosionEvent[];
  scares: number[];
}

export interface PedestrianSnapshot {
  id: number;
  x: number;
  y: number;
  z: number;
  vx: number;
  vz: number;
  stopped: boolean;
  diving: boolean;
  diveTimer: number;
}

const LEAP_SECONDS = 0.9;
const FIST_SECONDS = 1.8;
/** Radians per second. */
const TURN_SPEED = 3.4;
const LEAP_TURN_SPEED = 16;
/** Waiting passengers start to wave when the taxi is this close. */
const HAIL_RANGE = 75;

/** Turns `from` towards `to` by at most `step`, the short way round. */
function turnTowards(from: number, to: number, step: number): number {
  const d = angleBetween(from, to);
  return from + Math.max(-step, Math.min(step, d));
}

function angleBetween(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * People on foot (§7.2), drawn by the Crowd with the models and movements made in Blender:
 * - Strollers who walk, turn round, stop for a while, leap out of the taxi's way and get cross
 * - Cartoon explosion on overlap + 0.3s chain reaction within 3m
 * - Waiting passengers who hail the cab, people on benches + destination beams
 */
export class PedestriansManager {
  public readonly group = new THREE.Group();
  private readonly peds: Pedestrian[] = [];
  private readonly hotspots: PedHotspot[] = [];
  /** Where there is room to walk up and down. */
  private readonly strollSpots: SidewalkSpot[];

  private readonly crowd = new Crowd();
  private readonly sitters: Person[] = [];
  /** Decides small habits, so that the game's own luck does not depend on them. */
  private readonly habits = new Rng(20261222);

  private readonly passengerVisuals = new Map<
    string,
    { group: THREE.Group; ring: THREE.Mesh; beacon: THREE.Mesh; person: Person | null }
  >();
  private readonly destMarkers: DestinationMarker[] = [];
  private readonly oneWheel: OneWheelManager;

  constructor(private readonly map: MapDefinition) {
    this.oneWheel = new OneWheelManager(map, this.crowd);
    this.strollSpots = map.sidewalkSpots.filter((spot) => spot.stroll !== null);
    const count = BALANCE.pedMaxCount;

    for (let i = 0; i < count; i++) {
      const ped: Pedestrian = {
        id: i + 1,
        active: false,
        inHotspot: false,
        x: 0,
        y: -100,
        z: 0,
        anchorX: 0,
        anchorZ: 0,
        patrolRadius: 18,
        vx: 0,
        vz: 0,
        walkDirX: 1,
        walkDirZ: 0,
        walkSpeed: 1.5,
        stopped: false,
        diving: false,
        diveTimer: 0,
        scareCooldown: 0,
        chainTimer: 0,
        respawnTimer: 0,
        look: lookOfWalker(i),
        heading: 0,
        recoverTimer: 0,
        fistTimer: 0,
        pauseTimer: 0,
        nextPause: 0,
        person: null,
      };
      this.peds.push(ped);
    }

    this.buildCrowdHotspots();

    this.group.add(this.crowd.group, this.oneWheel.group);

  }

  /**
   * Destination marker for an active fare: a trip-length coloured beam, a pulsing ground ring
   * and a waving flag on a pole. Built lazily so there is one per fare in the cab.
   */
  private createDestinationMarker(): DestinationMarker {
    const group = new THREE.Group();

    const beamMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      opacity: 0.34,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 4.6, 150, 14, 1, true), beamMat);
    beam.position.y = 75;

    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.75,
    });
    const ring = new THREE.Mesh(new THREE.RingGeometry(6.8, 8.2, 28), ringMat);
    ring.rotation.x = -Math.PI * 0.5;
    ring.position.y = 0.16;

    const pole = new THREE.Mesh(
      new THREE.CylinderGeometry(0.12, 0.12, 5, 6),
      new THREE.MeshBasicMaterial({ color: 0x222222 })
    );
    pole.position.y = 2.5;

    const flagMat = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide });
    const flag = new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.3, 0.08), flagMat);
    flag.position.x = 1.1;
    const flagPivot = new THREE.Group();
    flagPivot.position.y = 4.6;
    flagPivot.add(flag);

    group.add(beam, ring, pole, flagPivot);
    group.visible = false;
    this.group.add(group);
    return { group, beamMat, ring, ringMat, flagMat, flagPivot };
  }

  /**
   * Builds concentrated pedestrian crowd hotspots around major squares (Rynek), stations,
   * shopping malls/centers, civic hubs, and parks so crowds gather densely in lively focal areas
   * while ordinary residential and outskirts streets stay sparse.
   */
  private buildCrowdHotspots(): void {
    const spots = this.strollSpots;
    const majorStyles = new Set([
      'townhall',
      'train_station',
      'station',
      'mall',
      'retail_center',
      'tower',
      'basilika',
      'basilica',
      'stadium',
    ]);
    const secondaryStyles = new Set([
      'church',
      'hall',
      'campus',
      'cinema',
      'hospital',
      'bar',
      'block_estate',
      'beach',
    ]);

    for (const lm of this.map.landmarks) {
      const isMajor = majorStyles.has(lm.style);
      const isSecondary = secondaryStyles.has(lm.style);
      if (!isMajor && !isSecondary) continue;

      const radius = isMajor ? BALANCE.pedHotspotRadius : BALANCE.pedHotspotRadius * 0.75;
      const densityWeight = isMajor ? 1.0 : 0.65;
      const nearSpots = spots.filter(
        (s) =>
          s.landmarkId === lm.id ||
          Math.hypot(s.x - lm.curbX, s.z - lm.curbZ) <= radius * 0.68
      );
      if (nearSpots.length > 0) {
        this.hotspots.push({
          x: lm.curbX,
          z: lm.curbZ,
          radius,
          densityWeight,
          // Cluster people tightly along the sidewalk
          walks: nearSpots.map((s) => this.walkAlongSidewalk(s, 7.5, 0.85, 16)),
        });
      }
    }

    this.buildPedestrianZoneHotspots();
  }

  /** One crowd per car-free square or street, spread over the lines people stroll along there. */
  private buildPedestrianZoneHotspots(): void {
    const walksByStreet = new Map<string, PedWalk[]>();
    for (const { street, from, to } of this.map.pedestrianZone?.walks ?? []) {
      const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
      const walk: PedWalk = {
        x: (from[0] + to[0]) / 2,
        z: (from[1] + to[1]) / 2,
        dirX: (to[0] - from[0]) / length,
        dirZ: (to[1] - from[1]) / length,
        spread: length / 2,
        lateral: 0.6,
        patrolRadius: length / 2,
      };
      const walks = walksByStreet.get(street) ?? [];
      // Listed once per 20 m, so longer walks get more people
      for (let i = 0; i < Math.ceil(length / 20); i++) walks.push(walk);
      walksByStreet.set(street, walks);
    }
    for (const walks of walksByStreet.values()) {
      this.hotspots.push({
        x: walks.reduce((sum, w) => sum + w.x, 0) / walks.length,
        z: walks.reduce((sum, w) => sum + w.z, 0) / walks.length,
        radius: BALANCE.pedHotspotRadius,
        densityWeight: 1.0,
        walks,
      });
    }
  }

  private walkAlongSidewalk(
    spot: SidewalkSpot,
    spread: number,
    lateral: number,
    patrolRadius: number
  ): PedWalk {
    if (spot.stroll) {
      const [fromX, fromZ, toX, toZ] = spot.stroll;
      const length = Math.hypot(toX - fromX, toZ - fromZ);
      return {
        x: (fromX + toX) / 2,
        z: (fromZ + toZ) / 2,
        dirX: (toX - fromX) / length,
        dirZ: (toZ - fromZ) / length,
        spread: length / 2,
        lateral: 0.2,
        patrolRadius: length / 2,
      };
    }
    let dirX = 1;
    let dirZ = 0;
    const edge = this.map.graph.edgeMap.get(spot.edgeId);
    if (edge) {
      const a = this.map.graph.getNode(edge.from)!;
      const b = this.map.graph.getNode(edge.to)!;
      const len = Math.max(1, Math.hypot(b.x - a.x, b.z - a.z));
      dirX = (b.x - a.x) / len;
      dirZ = (b.z - a.z) / len;
    }
    return { x: spot.x, z: spot.z, dirX, dirZ, spread, lateral, patrolRadius };
  }

  /**
   * Computes how many pedestrians should be active around (px, pz):
   * - High (up to pedMaxCount) when inside or approaching a dense crowd hotspot
   * - Low (2..pedBaseSparseCount) on ordinary streets and outskirts so pedestrians aren't everywhere
   */
  private computeLocalTargetCount(px: number, pz: number): {
    targetCount: number;
    nearbyHotspots: PedHotspot[];
  } {
    const nearbyHotspots: PedHotspot[] = [];
    let hotspotInfluence = 0;

    for (let i = 0; i < this.hotspots.length; i++) {
      const hs = this.hotspots[i];
      const d = Math.hypot(hs.x - px, hs.z - pz);
      const reach = BALANCE.pedSpawnRadius + hs.radius * 0.5;
      if (d <= reach) {
        nearbyHotspots.push(hs);
        const closeness = Math.max(0, 1 - d / reach);
        hotspotInfluence += hs.densityWeight * (0.45 + 0.55 * closeness);
      }
    }

    const distFromCenter = Math.hypot(px, pz);
    const baseSparse =
      distFromCenter > this.map.cityCoreHalfSize
        ? Math.max(2, Math.floor(BALANCE.pedBaseSparseCount * 0.4))
        : BALANCE.pedBaseSparseCount;

    if (nearbyHotspots.length === 0) {
      return { targetCount: baseSparse, nearbyHotspots };
    }

    const most = Math.round(BALANCE.pedMaxCount * (this.map.crowdScale ?? 1));
    const extra = Math.round(Math.min(1, hotspotInfluence) * (most - baseSparse));
    return { targetCount: Math.min(most, baseSparse + extra), nearbyHotspots };
  }

  /** Puts people on benches. Call once per map. */
  seatPeople(seats: readonly BenchSeat[]): void {
    seats.forEach((seat, i) => {
      const { model, sit, scale, colors } = lookOfSitter(i);
      const person = this.crowd.add(model, sit, colors);
      if (!person) return;
      person.position.set(seat.x, seat.y, seat.z);
      person.yaw = seat.yaw;
      person.scale = scale;
      person.time = i * 1.7;
      this.sitters.push(person);
    });
  }

  dispose(): void {
    this.crowd.dispose();
  }

  private leave(p: Pedestrian): void {
    p.active = false;
    this.crowd.remove(p.person);
    p.person = null;
  }

  /** Shows what a pedestrian is doing. `pace` is how fast they walk now. */
  private animate(p: Pedestrian, pace: number, px: number, pz: number): void {
    const { person, look } = p;
    if (!person) return;
    person.position.set(p.x, p.y + GROUND_LIFT, p.z);
    person.yaw = p.heading;
    person.lookYaw = 0;
    if (p.diving || p.recoverTimer > 0) {
      if (person.clipName !== 'leap') person.play('leap', 0.08);
    } else if (p.fistTimer > 0) {
      if (person.clipName !== 'fist') person.play('fist', 0.2);
    } else if (p.stopped || p.pauseTimer > 0) {
      person.play(look.idle, 0.35, (p.id * 0.37) % 1);
      if (p.stopped) person.lookYaw = angleBetween(p.heading, Math.atan2(px - p.x, pz - p.z));
    } else {
      person.play(look.walk, 0.3, (p.id * 0.29) % 1);
      // Small steps while turning on the spot
      person.walkAt(Math.max(pace, 0.45));
    }
  }

  reset(): void {
    for (let i = 0; i < this.peds.length; i++) {
      this.leave(this.peds[i]);
      this.peds[i].stopped = false;
      this.peds[i].chainTimer = 0;
      this.peds[i].respawnTimer = 0;
    }
    for (const v of this.passengerVisuals.values()) {
      this.crowd.remove(v.person);
      this.group.remove(v.group);
    }
    this.passengerVisuals.clear();
    for (const m of this.destMarkers) m.group.visible = false;
    this.oneWheel.reset();
  }

  getActivePedestrians(): PedestrianSnapshot[] {
    const active: PedestrianSnapshot[] = [];
    for (let i = 0; i < this.peds.length; i++) {
      const p = this.peds[i];
      if (!p.active) continue;
      active.push({
        id: p.id,
        x: p.x,
        y: p.y,
        z: p.z,
        vx: p.vx,
        vz: p.vz,
        stopped: p.stopped,
        diving: p.diving,
        diveTimer: p.diveTimer,
      });
    }
    return active;
  }

  getActiveOneWheelRiders(): OneWheelRiderSnapshot[] {
    return this.oneWheel.getActiveRiders();
  }

  update(
    dt: number,
    player: ArcadeVehicle,
    waitingPassengers: WaitingPassenger[],
    activeDestinations: Array<{ x: number; y: number; z: number; tripCategory: TripLengthCategory }>,
    rng: Rng,
    timeSec: number,
    allowSpecialSpawn = true
  ): PedImpactResult {
    const out: PedImpactResult = { explosions: [], scares: [] };
    const px = player.currPosition.x;
    const py = player.currPosition.y;
    const pz = player.currPosition.z;
    const pSpd = player.speed;
    const pSpdKmh = Math.abs(pSpd) * 3.6;
    const carIsSlow = pSpdKmh < BALANCE.pedYieldSpeedKmh;
    const fwdX = player.forwardDir.x;
    const fwdZ = player.forwardDir.z;

    const { targetCount, nearbyHotspots } = this.computeLocalTargetCount(px, pz);
    let activeCount = 0;
    for (let i = 0; i < this.peds.length; i++) {
      if (this.peds[i].active) activeCount++;
    }

    const triggerChainAround = (ex: number, ez: number) => {
      const r2 = BALANCE.pedChainRadius * BALANCE.pedChainRadius;
      for (const other of this.peds) {
        if (!other.active || other.chainTimer > 0) continue;
        const d2 = (other.x - ex) ** 2 + (other.z - ez) ** 2;
        if (d2 <= r2) {
          other.chainTimer = BALANCE.pedChainDelay;
        }
      }
    };

    for (let i = 0; i < this.peds.length; i++) {
      const p = this.peds[i];
      if (!p.active) {
        if (p.respawnTimer > 0) {
          p.respawnTimer -= dt;
        } else if (activeCount < targetCount) {
          if (this.trySpawnPed(p, px, pz, nearbyHotspots, rng)) {
            activeCount++;
          }
        }
        continue;
      }

      if (p.scareCooldown > 0) p.scareCooldown -= dt;

      if (p.chainTimer > 0) {
        p.chainTimer -= dt;
        if (p.chainTimer <= 0) {
          this.leave(p);
          activeCount--;
          p.respawnTimer = BALANCE.pedRespawnDelay;
          out.explosions.push({ x: p.x, y: p.y, z: p.z, isChain: true, wasPassenger: false });
          triggerChainAround(p.x, p.z);
          continue;
        }
      }

      const dx = p.x - px;
      const dz = p.z - pz;
      const dist = Math.hypot(dx, dz);

      // Cull pedestrians beyond despawn radius, or trim excess background peds when leaving a hotspot
      if (
        dist > BALANCE.pedDespawnRadius ||
        (activeCount > targetCount && !p.inHotspot && dist > 65)
      ) {
        this.leave(p);
        activeCount--;
        p.respawnTimer = 0.5;
        continue;
      }

      // Dive-away AI
      if (!p.diving && dist < BALANCE.pedDiveDetectRadius && pSpd > 8) {
        const dot = (dx * fwdX + dz * fwdZ) / Math.max(0.1, dist);
        if (dot > 0.45) {
          const cross = fwdX * dz - fwdZ * dx;
          const sideSign = cross >= 0 ? 1 : -1;
          p.diving = true;
          p.stopped = false;
          p.diveTimer = BALANCE.pedDiveDuration;
          p.recoverTimer = LEAP_SECONDS - BALANCE.pedDiveDuration;
          p.fistTimer = this.habits.chance(0.6) ? FIST_SECONDS : 0;
          p.pauseTimer = 0;
          // Up again before they have finished: start the leap anew
          if (p.person?.clipName === 'leap') p.person.play('leap', 0.08);
          p.vx = -fwdZ * sideSign * BALANCE.pedDiveSpeed;
          p.vz = fwdX * sideSign * BALANCE.pedDiveSpeed;
        }
      }

      let pace = 0;
      if (p.diving) {
        p.stopped = false;
        p.x += p.vx * dt;
        p.z += p.vz * dt;
        p.heading = turnTowards(p.heading, Math.atan2(p.vx, p.vz), LEAP_TURN_SPEED * dt);
        p.diveTimer -= dt;
        if (p.diveTimer <= 0) p.diving = false;
      } else if (p.recoverTimer > 0 || p.fistTimer > 0) {
        p.vx = 0;
        p.vz = 0;
        if (p.recoverTimer > 0) p.recoverTimer -= dt;
        else {
          p.fistTimer -= dt;
          p.heading = turnTowards(p.heading, Math.atan2(-dx, -dz), TURN_SPEED * 1.6 * dt);
        }
      } else {
        // Turning round takes a moment: they slow down, turn and set off again
        const ahead = Math.atan2(p.walkDirX, p.walkDirZ);
        p.heading = turnTowards(p.heading, ahead, TURN_SPEED * dt);
        this.updatePause(p, dt);
        if (p.pauseTimer <= 0) {
          pace = p.walkSpeed * Math.max(0, Math.cos(angleBetween(p.heading, ahead)));
        }
        const nextX = p.x + p.walkDirX * pace * dt;
        const nextZ = p.z + p.walkDirZ * pace * dt;
        const nextDist = Math.hypot(nextX - px, nextZ - pz);
        const walkingIntoCar = nextDist < dist && nextDist < BALANCE.pedStopRadius;
        const shouldStopForCar =
          !player.isGhost &&
          Math.abs(py - p.y) < 2.2 &&
          (walkingIntoCar || (carIsSlow && dist < BALANCE.pedStopRadius));

        if (shouldStopForCar) {
          p.stopped = true;
          p.vx = 0;
          p.vz = 0;
        } else {
          p.stopped = false;
          p.x = nextX;
          p.z = nextZ;
          p.vx = p.walkDirX * pace;
          p.vz = p.walkDirZ * pace;

          // Keep pedestrians patrolling within their sidewalk/hotspot cluster instead of wandering away
          const adx = p.x - p.anchorX;
          const adz = p.z - p.anchorZ;
          if (
            adx * adx + adz * adz > p.patrolRadius * p.patrolRadius &&
            adx * p.walkDirX + adz * p.walkDirZ > 0
          ) {
            p.walkDirX = -p.walkDirX;
            p.walkDirZ = -p.walkDirZ;
          }
        }
      }
      p.y = this.map.heightMap.sample(p.x, p.z);

      const postDist = Math.hypot(p.x - px, p.z - pz);

      // Player overlap -> cartoon explosion (only when car is moving >= 5 km/h)
      if (!player.isGhost && Math.abs(py - p.y) < 2.2) {
        if (postDist < 1.85 && !carIsSlow) {
          this.leave(p);
          activeCount--;
          p.respawnTimer = BALANCE.pedRespawnDelay;
          out.explosions.push({ x: p.x, y: p.y, z: p.z, isChain: false, wasPassenger: false });
          triggerChainAround(p.x, p.z);
          continue;
        } else if (postDist < 2.85 && pSpd > 9 && p.scareCooldown <= 0) {
          p.scareCooldown = 3.0;
          out.scares.push(postDist - 1.85);
        }
      }

      this.animate(p, pace, px, pz);
    }

    // Special OneWheel bonus riders (+10s time bonus every 3 minutes)
    const oneWheelHits = this.oneWheel.update(dt, player, rng, timeSec, allowSpecialSpawn);
    for (const hit of oneWheelHits) {
      out.explosions.push({
        x: hit.x,
        y: hit.y,
        z: hit.z,
        isChain: false,
        wasPassenger: false,
        bonusTimeSeconds: hit.bonusTimeSeconds,
        oneWheelVariant: hit.oneWheelVariant,
      });
      triggerChainAround(hit.x, hit.z);
    }

    // Waiting passenger direct impacts
    if (!player.isGhost) {
      for (const wp of waitingPassengers) {
        if (wp.exploded) continue;
        const d = Math.hypot(wp.x - px, wp.z - pz);
        if (d < 1.75 && Math.abs(wp.y - py) < 2.2 && pSpd > 4.5) {
          wp.exploded = true;
          out.explosions.push({
            x: wp.x,
            y: wp.y,
            z: wp.z,
            isChain: false,
            wasPassenger: true,
            passengerId: wp.id,
          });
          triggerChainAround(wp.x, wp.z);
        }
      }
    }

    this.syncWaitingPassengerVisuals(waitingPassengers, timeSec, px, pz, dt);
    this.crowd.update(dt, px, pz);

    while (this.destMarkers.length < activeDestinations.length) {
      this.destMarkers.push(this.createDestinationMarker());
    }
    for (let i = 0; i < this.destMarkers.length; i++) {
      const dest = activeDestinations[i];
      const marker = this.destMarkers[i];
      if (!dest) {
        marker.group.visible = false;
        continue;
      }
      marker.group.visible = true;
      marker.group.position.set(dest.x, dest.y, dest.z);
      const colorHex = getTripColorHex(dest.tripCategory);
      marker.beamMat.color.setHex(colorHex);
      marker.ringMat.color.setHex(colorHex);
      marker.flagMat.color.setHex(colorHex);
      const pulse = 1 + Math.sin(timeSec * 5) * 0.05;
      marker.ring.scale.set(pulse, pulse, 1);
      marker.flagPivot.rotation.y = Math.sin(timeSec * 3.2 + i) * 0.35;
    }

    return out;
  }

  /** Every now and then people in busy places stop to look around, or at their phone. */
  private updatePause(p: Pedestrian, dt: number): void {
    if (p.pauseTimer > 0) {
      p.pauseTimer -= dt;
      return;
    }
    p.nextPause -= dt;
    if (p.nextPause > 0) return;
    p.pauseTimer = p.inHotspot ? this.habits.range(4, 11) : 0;
    p.nextPause = this.habits.range(14, 55);
  }

  private trySpawnPed(
    p: Pedestrian,
    px: number,
    pz: number,
    nearbyHotspots: PedHotspot[],
    rng: Rng
  ): boolean {
    const useHotspot = nearbyHotspots.length > 0 && rng.chance(0.88);

    for (let attempt = 0; attempt < 10; attempt++) {
      const walk = useHotspot
        ? rng.pick(rng.pick(nearbyHotspots).walks)
        : this.walkAlongSidewalk(rng.pick(this.strollSpots), 2.5, 0.6, 24);
      const along = rng.range(-walk.spread, walk.spread);
      const beside = rng.range(-walk.lateral, walk.lateral);
      const x = walk.x + walk.dirX * along - walk.dirZ * beside;
      const z = walk.z + walk.dirZ * along + walk.dirX * beside;

      const d = Math.hypot(x - px, z - pz);
      if (d < 22 || d > BALANCE.pedSpawnRadius) continue;
      const sign = rng.chance(0.5) ? 1 : -1;

      p.active = true;
      p.inHotspot = useHotspot;
      p.anchorX = walk.x;
      p.anchorZ = walk.z;
      p.patrolRadius = walk.patrolRadius;
      p.x = x;
      p.z = z;
      p.y = this.map.heightMap.sample(x, z);
      p.walkDirX = walk.dirX * sign;
      p.walkDirZ = walk.dirZ * sign;
      p.walkSpeed = rng.range(1.15, 1.6) * p.look.pace;
      p.stopped = false;
      p.diving = false;
      p.chainTimer = 0;
      p.recoverTimer = 0;
      p.fistTimer = 0;
      p.pauseTimer = 0;
      p.nextPause = this.habits.range(2, 40);
      p.heading = Math.atan2(p.walkDirX, p.walkDirZ);
      p.person = this.crowd.add(p.look.model, p.look.walk, p.look.colors);
      if (p.person) {
        p.person.scale = p.look.scale;
        p.person.time = this.habits.range(0, 1);
      }
      return true;
    }
    p.respawnTimer = 0.6;
    return false;
  }

  private syncWaitingPassengerVisuals(
    waiting: WaitingPassenger[],
    timeSec: number,
    playerX: number,
    playerZ: number,
    dt: number
  ): void {
    const liveIds = new Set(waiting.map((w) => w.id));
    for (const [id, vis] of this.passengerVisuals.entries()) {
      if (!liveIds.has(id)) {
        this.group.remove(vis.group);
        this.crowd.remove(vis.person);
        this.passengerVisuals.delete(id);
      }
    }

    for (const wp of waiting) {
      let vis = this.passengerVisuals.get(wp.id);
      if (!vis) {
        const colorHex = getTripColorHex(wp.tripCategory);
        const g = new THREE.Group();

        const ring = new THREE.Mesh(
          new THREE.RingGeometry(4.8, 6.0, 26),
          new THREE.MeshBasicMaterial({
            color: colorHex,
            side: THREE.DoubleSide,
            transparent: true,
            opacity: 0.72,
          })
        );
        ring.rotation.x = -Math.PI * 0.5;
        ring.position.y = 0.16;

        const beacon = new THREE.Mesh(
          new THREE.OctahedronGeometry(0.85, 0),
          new THREE.MeshBasicMaterial({ color: colorHex })
        );
        beacon.position.y = 3.5;

        const pillar = new THREE.Mesh(
          new THREE.CylinderGeometry(0.45, 0.9, 28, 8, 1, true),
          new THREE.MeshBasicMaterial({
            color: colorHex,
            transparent: true,
            opacity: 0.18,
            side: THREE.DoubleSide,
            depthWrite: false,
          })
        );
        pillar.position.y = 14;

        g.add(ring, beacon, pillar);
        g.position.set(wp.x, wp.y, wp.z);
        this.group.add(g);
        const { wait, scale, colors } = PASSENGER_LOOKS[wp.type.id];
        const person = this.crowd.add(wp.type.id, wait, { ...colors, top: wp.type.shirtColor });
        if (person) {
          person.scale = scale;
          person.position.set(wp.x, wp.y + GROUND_LIFT, wp.z);
          person.yaw = Math.atan2(playerX - wp.x, playerZ - wp.z);
        }
        vis = { group: g, ring, beacon, person };
        this.passengerVisuals.set(wp.id, vis);
      }

      // Turn to the approaching taxi and wave at it once the driver can see that
      const { person } = vis;
      if (person) {
        const { hail, wait } = PASSENGER_LOOKS[wp.type.id];
        const near = Math.hypot(playerX - wp.x, playerZ - wp.z) < HAIL_RANGE;
        person.play(near ? hail : wait, 0.35);
        person.yaw = turnTowards(
          person.yaw,
          Math.atan2(playerX - wp.x, playerZ - wp.z),
          TURN_SPEED * dt
        );
      }

      vis.beacon.position.y = 3.5 + Math.sin(timeSec * 4.5) * 0.45;
      vis.beacon.rotation.y = timeSec * 2.4;
      const pulse = 1 + Math.sin(timeSec * 5) * 0.05;
      vis.ring.scale.set(pulse, pulse, 1);
    }
  }
}
