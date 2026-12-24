import * as THREE from 'three';
import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { WaitingPassenger } from '../gameplay/PassengerSpawner';
import { TripLengthCategory, getTripColorHex } from '../gameplay/Passenger';
import { Crowd, GROUND_LIFT, Person } from '../people/Crowd';
import { Look, PASSENGER_LOOKS, lookOfSitter, lookOfWalker } from '../people/cast';
import { DROPOFF_COLOR, StopMarker } from '../fx/StopMarker';
import { PhysicsWorld } from '../physics/PhysicsWorld';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { BenchSeat } from '../world/MainSquare';
import { SignName } from '../world/garageModels';
import { MapDefinition, SidewalkSpot } from '../world/mapData';
import { Blow, Casualties } from './Casualties';
import { LooseBoard } from './LooseBoard';
import { OneWheelManager, OneWheelRiderSnapshot, OneWheelVariant } from './OneWheelRider';
import { PERSON_RADIUS, taxiTouches } from './taxiFootprint';

export type { OneWheelRiderSnapshot, OneWheelVariant };

/** One dot for a short trip, two for a medium one, three for a long one. */
const PICKUP_SIGNS: Record<TripLengthCategory, SignName> = {
  short: 'Pickup1',
  medium: 'Pickup2',
  long: 'Pickup3',
};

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
  /** Where they saw someone being run over a moment ago. */
  shock: Shock | null;
  /** Null while not on the street, and always when the models are not loaded. */
  person: Person | null;
}

interface Shock {
  x: number;
  z: number;
  seconds: number;
  /** Hurries away instead of stopping to stare. */
  flees: boolean;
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

/** Someone was hit by the taxi. */
export interface PedestrianHit {
  x: number;
  y: number;
  z: number;
  wasPassenger: boolean;
  passengerId?: string;
  bonusTimeSeconds?: number;
  oneWheelVariant?: OneWheelVariant;
}

export interface PedImpactResult {
  hits: PedestrianHit[];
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
/** Who is this close sees it when someone is run over, and gets out of there at this many times their pace. */
const SHOCK_RANGE = 24;
const HURRY = 1.9;
/** Waiting passengers start to wave when the taxi is this close. */
const HAIL_RANGE = 75;
/** Onewheels without a rider that lie about at most. */
const MAX_BOARDS = 6;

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
 * - Whoever the taxi hits goes limp and is moved by the physics from then on (Casualties)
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
    { marker: StopMarker; person: Person | null }
  >();
  private readonly heightAt = (x: number, z: number): number => this.map.heightMap.sample(x, z);
  private readonly destMarkers: StopMarker[] = [];
  private readonly oneWheel: OneWheelManager;
  /** Null without physics (headless tests): those who are hit are gone then. */
  readonly casualties: Casualties | null;
  private readonly boards: LooseBoard[] = [];

  constructor(
    private readonly map: MapDefinition,
    private readonly physics: PhysicsWorld | null = null
  ) {
    this.casualties = physics && new Casualties(physics, this.crowd, this.heightAt);
    this.oneWheel = new OneWheelManager(
      map,
      this.crowd,
      physics ? (rider, board, velocity) => this.throwOff(rider, board, velocity) : undefined
    );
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
        respawnTimer: 0,
        look: lookOfWalker(i),
        heading: 0,
        recoverTimer: 0,
        fistTimer: 0,
        pauseTimer: 0,
        nextPause: 0,
        shock: null,
        person: null,
      };
      this.peds.push(ped);
    }

    this.buildCrowdHotspots();

    this.group.add(this.crowd.group, this.oneWheel.group);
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

  /** Hands someone over to the physics. Returns who is left for the crowd to look after. */
  private runOver(person: Person | null, vx: number, vz: number): Person | null {
    if (!person || !this.casualties) return person;
    this.casualties.knockDown(person, new THREE.Vector3(vx, 0, vz));
    return null;
  }

  /** The rider and the board part ways. */
  private throwOff(rider: Person, board: THREE.Object3D, velocity: THREE.Vector3): void {
    this.casualties!.knockDown(rider, velocity);
    this.boards.push(new LooseBoard(this.physics!, board, velocity));
    this.group.add(board);
    if (this.boards.length > MAX_BOARDS) this.boards.shift()!.dispose();
  }

  /** Call right before the physics step, so that the taxi can hit those who are down. */
  beforeStep(vehicle: ArcadeVehicle, dt: number): void {
    this.casualties?.beforeStep(vehicle, dt);
  }

  /** Call right after the physics step. Returns the blows that people took in it. */
  afterStep(vehicle: ArcadeVehicle, dt: number): readonly Blow[] {
    const { x, z } = vehicle.currPosition;
    for (let i = this.boards.length - 1; i >= 0; i--) {
      this.boards[i].follow(dt);
      if (this.boards[i].distanceTo(x, z) > BALANCE.pedDespawnRadius) this.boards.splice(i, 1)[0].dispose();
    }
    return this.casualties?.afterStep(vehicle, dt) ?? [];
  }

  /** Call once per picture, `alpha` of the way between the last two steps. */
  renderFrame(alpha: number): void {
    this.crowd.updateLimp(alpha);
    for (const board of this.boards) board.draw(alpha);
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
    } else if (p.stopped || p.pauseTimer > 0 || (p.shock && !p.shock.flees)) {
      person.play(look.idle, 0.35, (p.id * 0.37) % 1);
      const seen = p.shock ?? (p.stopped ? { x: px, z: pz } : null);
      if (seen) person.lookYaw = angleBetween(p.heading, Math.atan2(seen.x - p.x, seen.z - p.z));
    } else {
      person.play(p.shock && look.walk !== 'walkOld' ? 'walkBrisk' : look.walk, 0.3, (p.id * 0.29) % 1);
      // Small steps while turning on the spot
      person.walkAt(Math.max(pace, 0.45));
    }
  }

  reset(): void {
    this.casualties?.clear();
    for (const board of this.boards) board.dispose();
    this.boards.length = 0;
    for (let i = 0; i < this.peds.length; i++) {
      this.leave(this.peds[i]);
      this.peds[i].stopped = false;
      this.peds[i].respawnTimer = 0;
    }
    for (const v of this.passengerVisuals.values()) {
      this.crowd.remove(v.person);
      this.group.remove(v.marker.group);
      v.marker.dispose();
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
    activeDestinations: Array<{ x: number; y: number; z: number; radius?: number }>,
    rng: Rng,
    timeSec: number,
    allowSpecialSpawn = true,
    /** How close the taxi has to stop, and whether it has a free seat. */
    pickup = { radius: 6, open: true }
  ): PedImpactResult {
    const out: PedImpactResult = { hits: [], scares: [] };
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
        const { shock } = p;
        if (shock && (shock.seconds -= dt) <= 0) p.shock = null;
        if (shock?.flees && (p.x - shock.x) * p.walkDirX + (p.z - shock.z) * p.walkDirZ < 0) {
          p.walkDirX = -p.walkDirX;
          p.walkDirZ = -p.walkDirZ;
        }
        const stares = shock && !shock.flees;
        // Turning round takes a moment: they slow down, turn and set off again
        const ahead = stares
          ? Math.atan2(shock.x - p.x, shock.z - p.z)
          : Math.atan2(p.walkDirX, p.walkDirZ);
        p.heading = turnTowards(p.heading, ahead, TURN_SPEED * (shock ? 1.6 : 1) * dt);
        if (!shock) this.updatePause(p, dt);
        if (p.pauseTimer <= 0 && !stares) {
          pace = p.walkSpeed * (shock ? HURRY : 1) * Math.max(0, Math.cos(angleBetween(p.heading, ahead)));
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
            // There is no room to run any further
            if (shock) shock.flees = false;
            p.walkDirX = -p.walkDirX;
            p.walkDirZ = -p.walkDirZ;
          }
        }
      }
      p.y = this.map.heightMap.sample(p.x, p.z);

      const postDist = Math.hypot(p.x - px, p.z - pz);

      // Run over (only when the car is moving >= 5 km/h)
      if (!player.isGhost && Math.abs(py - p.y) < 2.2) {
        if (!carIsSlow && taxiTouches(player, p.x, p.z, PERSON_RADIUS, dt)) {
          this.animate(p, pace, px, pz);
          p.person = this.runOver(p.person, p.vx, p.vz);
          this.leave(p);
          activeCount--;
          p.respawnTimer = BALANCE.pedRespawnDelay;
          out.hits.push({ x: p.x, y: p.y, z: p.z, wasPassenger: false });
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
    for (const hit of oneWheelHits) out.hits.push({ ...hit, wasPassenger: false });

    // Waiting passenger direct impacts
    if (!player.isGhost) {
      for (const wp of waitingPassengers) {
        if (wp.runOver || pSpd <= 4.5 || Math.abs(wp.y - py) >= 2.2) continue;
        if (!taxiTouches(player, wp.x, wp.z, PERSON_RADIUS, dt)) continue;
        wp.runOver = true;
        const visual = this.passengerVisuals.get(wp.id);
        if (visual) visual.person = this.runOver(visual.person, 0, 0);
        out.hits.push({ x: wp.x, y: wp.y, z: wp.z, wasPassenger: true, passengerId: wp.id });
      }
    }

    for (const hit of out.hits) this.alarm(hit.x, hit.z);

    this.syncWaitingPassengerVisuals(waitingPassengers, pickup, timeSec, px, pz, dt);
    this.crowd.update(dt, px, pz);

    while (this.destMarkers.length < activeDestinations.length) {
      const marker = new StopMarker('dropoff', 'Dropoff', DROPOFF_COLOR, this.heightAt);
      this.destMarkers.push(marker);
      this.group.add(marker.group);
    }
    this.destMarkers.forEach((marker, i) => {
      const dest = activeDestinations[i];
      marker.group.visible = dest !== undefined;
      if (!dest) return;
      marker.place(dest.x, dest.y, dest.z, dest.radius ?? BALANCE.dropoffRadius);
      marker.update(timeSec, px, pz);
    });

    return out;
  }

  /** Everyone nearby saw it. The closest ones mostly want to get away. */
  private alarm(x: number, z: number): void {
    for (const p of this.peds) {
      const distance = Math.hypot(p.x - x, p.z - z);
      if (!p.active || distance > SHOCK_RANGE) continue;
      p.shock = { x, z, seconds: this.habits.range(6, 14), flees: this.habits.chance(distance < 8 ? 0.75 : 0.35) };
      p.pauseTimer = 0;
    }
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
      p.recoverTimer = 0;
      p.fistTimer = 0;
      p.pauseTimer = 0;
      p.shock = null;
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
    pickup: { radius: number; open: boolean },
    timeSec: number,
    playerX: number,
    playerZ: number,
    dt: number
  ): void {
    const liveIds = new Set(waiting.map((w) => w.id));
    for (const [id, vis] of this.passengerVisuals.entries()) {
      if (!liveIds.has(id)) {
        this.group.remove(vis.marker.group);
        vis.marker.dispose();
        this.crowd.remove(vis.person);
        this.passengerVisuals.delete(id);
      }
    }

    for (const wp of waiting) {
      let vis = this.passengerVisuals.get(wp.id);
      if (!vis) {
        const marker = new StopMarker(
          'pickup',
          PICKUP_SIGNS[wp.tripCategory],
          getTripColorHex(wp.tripCategory),
          this.heightAt
        );
        this.group.add(marker.group);
        const { wait, scale, colors } = PASSENGER_LOOKS[wp.type.id];
        const person = this.crowd.add(wp.type.id, wait, { ...colors, top: wp.type.shirtColor });
        if (person) {
          person.scale = scale;
          person.position.set(wp.x, wp.y + GROUND_LIFT, wp.z);
          person.yaw = Math.atan2(playerX - wp.x, playerZ - wp.z);
        }
        vis = { marker, person };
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

      vis.marker.place(wp.x, wp.y, wp.z, pickup.radius);
      vis.marker.update(timeSec, playerX, playerZ, pickup.open);
    }
  }
}
