import { POLICE } from '../core/config/police';
import { Rng } from '../core/Rng';
import type { PhysicsWorld } from '../physics/PhysicsWorld';
import { lineStraightOn } from '../powers/world/RouteLine';
import type { Collision } from '../traffic/Crashes';
import { RIDE_CLEARANCE, TrafficCar } from '../traffic/TrafficCar';
import { TrafficManager, computeCarLaneOffset } from '../traffic/TrafficManager';
import type { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import type { MapDefinition } from '../world/mapData';
import { Crime } from './crimes';
import { Cloud, Eyes } from './Eyes';
import { Trail } from './Trail';
import { Beat, Report, Unit, searchReach } from './Unit';
import { Wanted, WantedSave } from './Wanted';

/** What the powers on the taxi make of the police, each 1 without any */
export interface PoliceTraits {
  /** Share of the fine that has to be paid */
  fine: number;
  /** Share of the usual time they search for */
  patience: number;
  /** Share of the distance from which they notice someone speeding */
  notice: number;
}

export interface PoliceOptions {
  /** How fast the town runs compared to the taxi */
  pace: number;
  /** The taxi wears a blue light itself: nobody stops a colleague */
  disguised: boolean;
  traits: PoliceTraits;
}

export type PoliceNews =
  | { kind: 'chase'; crime: Crime }
  | { kind: 'crime'; crime: Crime; dollars: number }
  | { kind: 'joined' }
  | { kind: 'lostSight' }
  | { kind: 'spotted' }
  | { kind: 'escaped'; seconds: number }
  | { kind: 'unitLost'; x: number; z: number }
  | { kind: 'roadblock' }
  | { kind: 'busted' };

/** How fast someone may go past a patrol car near by */
export interface PatrolWarning {
  /** m/s from which on they come after the taxi */
  allowed: number;
  tooFast: boolean;
  distance: number;
}

/** A police car on the minimap */
export interface Blip {
  x: number;
  z: number;
  dirX: number;
  dirZ: number;
  kind: 'patrol' | 'chase' | 'search' | 'block' | 'away';
}

/** Seconds between two looks around */
const LOOKING = 0.1;
/** Height of the roof light above the middle of the taxi */
const ROOF = 0.55;
/** The same car is only worth a fine again after so many seconds */
const SAME_CAR = 10;
/** Whoever was rammed by the police does not pay for it, nor for what comes of it, for so long */
const RAMMED = 0.8;
/** How far above the taxi the player looks down the street from */
const LOOKOUT = 2.2;
/** Whoever drives into a police car on a chase this fast, in m/s, has meant it */
const ON_PURPOSE = 8;
/** Whoever joins in the first seconds belongs to those who began the chase */
const AT_ONCE = 1.5;
/** After a chase the patrol cars that came because of it leave town beyond this distance */
const OUT_OF_TOWN = 90;
/** Patrol cars show from this far during a chase: they are all after the taxi, or soon will be */
const CHASE_BLIPS = 230;
/** Seconds without a chance to get back into a lane until a car is simply gone, once nobody looks */
const LOST_ITS_WAY = 9;

const NO_TRAITS: PoliceTraits = { fine: 1, patience: 1, notice: 1 };

/** The patrol cars in town: what they see, who chases the taxi, and when it has been caught. */
export class Police {
  public readonly wanted = new Wanted();
  public readonly eyes: Eyes;
  /** From 0 to 1, at which the taxi has been stopped for good */
  public bust = 0;
  /** Officers standing close to a taxi that has come to a halt */
  public officers = 0;
  public warning: PatrolWarning | null = null;
  private units: Unit[] = [];
  private readonly trail = new Trail();
  private readonly beat: Beat;
  private readonly report: Report;
  private news: PoliceNews[] = [];
  private traits = NO_TRAITS;
  private disguised = false;
  private looking = 0;
  private speedingFor = 0;
  private nextPatrol = 0;
  private nextBlock = 0;
  /** Seconds since a police car ran into the taxi */
  private rammed = Infinity;
  private readonly hitCars = new Map<TrafficCar, number>();
  /** Patrol cars that the taxi has hit, and when they have pulled themselves together again */
  private readonly shaken = new Map<TrafficCar, number>();
  private time = 0;

  constructor(
    private readonly map: MapDefinition,
    physics: PhysicsWorld,
    private readonly traffic: TrafficManager,
    private readonly taxi: ArcadeVehicle,
    private readonly rng = new Rng()
  ) {
    this.eyes = new Eyes(physics, map.heightMap);
    this.beat = { map, traffic, taxi, eyes: this.eyes, trail: this.trail, rng: this.rng };
    this.report = { x: 0, z: 0, vx: 0, vz: 0, dirX: 0, dirZ: -1, inSight: false, searching: 0, units: this.units };
  }

  reset(): void {
    for (const { car } of this.units) if (car.active) car.despawn();
    this.units.length = 0;
    this.wanted.reset();
    this.trail.clear();
    this.hitCars.clear();
    this.shaken.clear();
    this.news = [];
    this.bust = 0;
    this.officers = 0;
    this.warning = null;
    this.speedingFor = 0;
    this.rammed = Infinity;
    this.eyes.clouds = [];
    this.traffic.sirens = [];
  }

  /** Cars that take part in the chase, or are on their way home from it */
  get cars(): readonly Unit[] {
    return this.units;
  }

  get fine(): number {
    return this.wanted.ticket.fine(this.traits.fine);
  }

  /** Nobody but the patrols of the town themselves can start a chase. */
  private patrols(radius: number): TrafficCar[] {
    const { x, z } = this.taxi.currPosition;
    return this.traffic.policeNear(x, z, radius).filter((car) => !car.driver);
  }

  // --- Crimes ---

  /** The taxi and a car have run into each other. */
  hit({ car, closing, vx, vz, nx, nz, x, y, z, joltB }: Collision): void {
    if (!car) return;
    const unit = this.units.find((u) => u.car === car);
    // Whoever brings along most of the speed is to blame, but those on a chase also get in the way
    const guilty = vx * nx + vz * nz >= closing * 0.5 && (!unit || closing >= ON_PURPOSE);
    if (unit) {
      unit.touched();
      if (!guilty) this.rammed = 0;
    }
    if (!guilty || this.rammed < RAMMED) return;
    const before = this.hitCars.get(car) ?? -Infinity;
    this.hitCars.set(car, this.time);
    if (this.time - before < SAME_CAR) return;
    if (car.spec.kind === 'police') {
      // A little nudge on the way out is no reason to start all over again
      if (this.wanted.phase === 'clear' && this.wanted.calm > 0 && joltB < 4) return;
      if (!unit) this.shaken.set(car, this.time + 0.5 + joltB * 0.06);
      this.commit('police', 1);
    } else {
      this.witnessed(car.isCyclist ? 'person' : 'car', x, y, z);
    }
  }

  ranOver(x: number, y: number, z: number): void {
    this.witnessed('person', x, y, z);
  }

  smashed(x: number, y: number, z: number): void {
    // Nobody is chased because of a dustbin
    if (this.wanted.phase === 'chase' && this.report.inSight && this.rammed > RAMMED) this.witnessed('vandalism', x, y, z);
  }

  private witnessed(crime: Crime, x: number, y: number, z: number): void {
    const place = { x, y: y + 0.6, z };
    const { witnessRadius, seeAround } = POLICE;
    if (this.wanted.phase === 'clear') {
      if (this.wanted.calm > 0 || this.disguised || this.taxi.isGhost) return;
      const who = this.patrols(witnessRadius).filter((car) => this.eyes.sees(car, place, seeAround, witnessRadius, 0.1));
      if (who.length > 0) this.commit(crime, 1, who);
    } else if (this.report.inSight || this.units.some((u) => u.alert && this.eyes.sees(u.car, place, seeAround, witnessRadius, 0.1))) {
      this.commit(crime, 1);
    }
  }

  /** Puts it on the ticket, and sends whoever has seen it after the taxi if that is the first thing on it. */
  private commit(crime: Crime, amount: number, witnesses: TrafficCar[] = []): void {
    const before = this.fine;
    // Going even faster makes the same offence worse, which is no news
    const known = crime === 'speeding' && this.wanted.ticket.has(crime);
    const starts = this.wanted.report(crime, amount);
    if (starts) this.start(crime, witnesses);
    else if (!known) this.news.push({ kind: 'crime', crime, dollars: Math.max(0, this.fine - before) });
  }

  private start(crime: Crime, witnesses: TrafficCar[]): void {
    const { currPosition: p, velocity: v } = this.taxi;
    this.bust = 0;
    this.trail.clear();
    this.trail.mark(p.x, p.z);
    Object.assign(this.report, { x: p.x, z: p.z, vx: v.x, vz: v.z, searching: 0, inSight: true });
    for (const unit of this.units) {
      unit.command('hunt');
      unit.siren = true;
    }
    // Nobody goes home now
    for (const car of this.traffic.backup) car.offDuty = false;
    for (const car of witnesses) this.recruit(car);
    this.nextPatrol = POLICE.patrolEvery;
    this.nextBlock = 0;
    this.news.push({ kind: 'chase', crime });
  }

  /** The car on the taxi's tail that would rather have a doughnut, or null if there is none within `radius`. */
  hungry(radius: number): Unit | null {
    const { currPosition: p, forwardDir } = this.taxi;
    let best: Unit | null = null;
    let least = radius;
    for (const unit of this.units) {
      if (!unit.alert || unit.order === 'leave') continue;
      const dx = unit.car.x - p.x;
      const dz = unit.car.z - p.z;
      // Those in front would have to turn round for it
      const ahead = dx * forwardDir.x + dz * forwardDir.z > 2;
      const way = Math.hypot(dx, dz) * (ahead ? 1.8 : 1);
      if (way >= least) continue;
      least = way;
      best = unit;
    }
    return best;
  }

  /** For tests and the debug panel: as if the nearest patrol car had seen the taxi hit somebody. */
  call(): void {
    this.commit('car', 1, this.patrols(90).slice(0, 1));
  }

  private recruit(car: TrafficCar, order: 'hunt' | 'block' | 'search' = 'hunt'): Unit | null {
    const unit = new Unit(car, this.beat);
    if (!car.takeWheel(unit.drive)) return null;
    car.offDuty = false;
    const { currPosition: p } = this.taxi;
    unit.distance = Math.hypot(car.x - p.x, car.z - p.z);
    unit.command(order);
    this.units.push(unit);
    if (order === 'hunt' && this.wanted.duration > AT_ONCE) this.news.push({ kind: 'joined' });
    return unit;
  }

  // --- Every step ---

  /** Before the physics step. Returns what has happened since the last one. */
  update(dt: number, { pace, disguised, traits }: PoliceOptions): PoliceNews[] {
    const { wanted, report, taxi } = this;
    const own = dt * pace;
    const { currPosition: p, velocity: v, forwardDir } = taxi;
    this.time += dt;
    this.rammed += dt;
    this.traits = traits;
    this.disguised = disguised;
    this.dropOut();
    for (const [car, at] of this.shaken) {
      if (this.time < at) continue;
      this.shaken.delete(car);
      if (wanted.phase !== 'clear' && car.active && car.knocked && !car.wrecked) this.recruit(car);
    }

    this.looking -= dt;
    if (this.looking <= 0) {
      this.looking = LOOKING;
      this.lookAround(LOOKING);
    }

    if (wanted.phase !== 'clear') {
      if (report.inSight) {
        Object.assign(report, { x: p.x, z: p.z, vx: v.x, vz: v.z, dirX: forwardDir.x, dirZ: forwardDir.z });
        this.trail.mark(p.x, p.z);
      } else if (wanted.phase === 'chase') {
        // They reckon that it goes on like that
        report.x += report.vx * own;
        report.z += report.vz * own;
      }
      report.searching = wanted.phase === 'search' ? report.searching + own : 0;
      this.follow(wanted.update(dt, report.inSight, traits.patience));
      this.arrest(dt);
      this.dispatch(own);
    } else {
      wanted.update(dt, false);
      this.bust = 0;
      this.officers = 0;
      this.sendHome(own);
    }

    this.chooseAttackers();
    for (const unit of this.units) if (unit.fit) unit.step(dt, pace, report);
    this.traffic.sirens = this.units.filter((u) => u.siren && u.order === 'hunt' && u.drive.speed > 3).map((u) => u.car);
    const { news } = this;
    this.news = [];
    return news;
  }

  /** Everybody stays where they are, as in the seconds before the shift goes on. */
  hold(dt: number): void {
    this.dropOut();
    for (const { fit, drive, car } of this.units) {
      if (!fit) continue;
      drive.go(car.x + car.dirX * 9, car.z + car.dirZ * 9, 0);
      drive.drive(dt);
    }
  }

  /** After the physics step. */
  afterStep(dt: number): void {
    for (const unit of this.units) if (unit.fit) unit.drive.follow(dt);
  }

  private follow(change: ReturnType<Wanted['update']>): void {
    if (change === 'lostSight') {
      for (const unit of this.units) if (unit.order === 'hunt' || unit.order === 'block') unit.command('search');
      for (const unit of this.units) unit.siren = false;
      this.news.push({ kind: 'lostSight' });
    } else if (change === 'spotted') {
      for (const unit of this.units) {
        unit.command('hunt');
        unit.siren = true;
      }
      this.trail.clear();
      this.news.push({ kind: 'spotted' });
    } else if (change === 'escaped') {
      this.disband();
      this.news.push({ kind: 'escaped', seconds: this.wanted.duration });
    }
  }

  /** Who is a wreck by now, or too far away to be of any use? */
  private dropOut(): void {
    for (const unit of this.units) {
      const { car, drive } = unit;
      if (!unit.fit) {
        if (car.active && this.wanted.phase !== 'clear') this.news.push({ kind: 'unitLost', x: car.x, z: car.z });
        continue;
      }
      if (drive.overturned > 0.6) {
        const { x, z } = drive.velocity;
        car.knock(x, z);
      } else if (unit.distance > POLICE.loseUnit) {
        car.despawn();
      } else if (unit.order === 'hunt' && unit.distance > POLICE.fallBehind && this.leavesBehind(car)) {
        car.despawn();
      } else if (unit.timesStuck > 3 && unit.distance > 25 && !this.inView(car.x, car.z)) {
        car.despawn();
      }
    }
    const fit = this.units.filter((u) => u.fit);
    if (fit.length < this.units.length) {
      // `report.units` is the same list
      this.units.length = 0;
      this.units.push(...fit);
    }
  }

  /** The taxi drives away from it, and would not see it vanish. */
  private leavesBehind(car: TrafficCar): boolean {
    const { currPosition: p, velocity: v } = this.taxi;
    return (car.x - p.x) * v.x + (car.z - p.z) * v.z < 0 && Math.hypot(v.x, v.z) > 12 && !this.inView(car.x, car.z);
  }

  private lookAround(seconds: number): void {
    const { taxi, wanted, report } = this;
    const { currPosition: p } = taxi;
    const roof = { x: p.x, y: p.y + ROOF, z: p.z };
    const searching = wanted.phase === 'search';
    const ahead = searching ? POLICE.coneLength : POLICE.seeAhead;
    const around = searching ? POLICE.seeAround * 0.7 : POLICE.seeAround;
    if (wanted.phase !== 'clear' && !taxi.isGhost && !this.disguised) {
      // Every patrol car that comes across the taxi joins in
      for (const car of this.patrols(ahead)) {
        const reach = searching ? around : POLICE.joinRadius;
        if (this.eyes.sees(car, roof, reach, ahead, POLICE.seeAheadCos)) this.recruit(car, searching ? 'search' : 'hunt');
      }
    }
    for (const unit of this.units) {
      unit.sees = !taxi.isGhost && unit.alert && this.eyes.sees(unit.car, roof, around, ahead, POLICE.seeAheadCos);
    }
    // Those the taxi has just run into do not need to look for it
    const dazed = this.shaken.size > 0 && wanted.duration < 3 && !taxi.isGhost;
    report.inSight = dazed || this.units.some((u) => u.sees);
    const limit = this.speedLimit();
    const times = taxi.speed / limit;
    this.warning = null;

    if (wanted.phase !== 'clear') {
      if (report.inSight && wanted.phase === 'chase' && times >= POLICE.speedingMult) this.commit('speeding', times);
      return;
    }
    if (wanted.calm > 0 || this.disguised || taxi.isGhost) {
      this.speedingFor = 0;
      return;
    }
    const near = this.patrols(POLICE.warnRadius);
    if (near.length === 0) {
      this.speedingFor = 0;
      return;
    }
    const allowed = limit * POLICE.speedingMult;
    const distance = Math.hypot(near[0].x - p.x, near[0].z - p.z);
    this.warning = { allowed, tooFast: taxi.speed > allowed, distance };
    const witnesses = taxi.speed > allowed ? near.filter((car) => this.eyes.sees(car, roof, this.reach, 0, 1)) : [];
    this.speedingFor = witnesses.length > 0 ? this.speedingFor + seconds : Math.max(0, this.speedingFor - seconds);
    if (this.speedingFor >= POLICE.speedingNotice) {
      this.speedingFor = 0;
      this.commit('speeding', times, witnesses);
    }
  }

  /** On the street the taxi is on, in m/s. Off the road that of the nearest one counts. */
  private speedLimit(): number {
    const { currPosition: p, forwardDir } = this.taxi;
    const road = this.map.graph.projectPoint(p.x, p.z, forwardDir.x, forwardDir.z, 45);
    return road && !road.edge.isShortcut ? road.edge.speedLimit : 50 / 3.6;
  }

  /** The taxi stands still and the police stand next to it: for long enough, and it has been caught. */
  private arrest(dt: number): void {
    const { taxi, wanted } = this;
    this.officers = 0;
    if (wanted.phase === 'chase' && taxi.speed < POLICE.bustSpeed && !taxi.isGhost) {
      const { x, z } = taxi.currPosition;
      const close = (u: Unit) => u.sees && u.drive.speed < 9 && Math.hypot(u.car.x - x, u.car.z - z) < POLICE.bustRadius;
      this.officers = this.units.filter(close).length;
    }
    const { bustSeconds } = POLICE;
    if (this.officers > 0) this.bust += dt / bustSeconds[Math.min(this.officers, bustSeconds.length) - 1];
    else this.bust = Math.max(0, this.bust - (dt * POLICE.bustEscape) / bustSeconds[0]);
    if (this.bust >= 1) this.news.push({ kind: 'busted' });
  }

  /** The longer it takes, the more patrol cars drive around near by, and in the end they block the road. */
  private dispatch(dt: number): void {
    const { wanted, units } = this;
    // Nobody knows where to send more of them while they have lost it
    if (wanted.phase === 'chase') this.nextPatrol -= dt;
    this.nextBlock -= dt;
    this.recall(POLICE.loseUnit);
    if (this.nextPatrol <= 0 && units.length + this.patrols(POLICE.loseUnit).length < POLICE.mostAround) {
      if (this.sendPatrol()) this.nextPatrol = POLICE.patrolEvery;
    }
    const block = wanted.phase === 'chase' && wanted.duration > POLICE.roadblockAfter && this.nextBlock <= 0;
    if (block && units.length < POLICE.mostAround) this.nextBlock = this.blockRoad() ? POLICE.roadblockEvery : 2;
  }

  /** One more patrol car in the traffic, where nobody sees it appear. It has to come across the taxi to join in. */
  private sendPatrol(): boolean {
    const { currPosition: p, velocity: v } = this.taxi;
    const spare = this.traffic.backup.find((car) => !car.active);
    if (!spare) return false;
    const speed = Math.hypot(v.x, v.z);
    const fits = (x: number, z: number) => {
      const dx = x - p.x;
      const dz = z - p.z;
      const distance = Math.hypot(dx, dz);
      // Those behind a taxi that drives away would never meet it
      const ahead = speed < 5 || dx * v.x + dz * v.z > distance * speed * 0.2;
      return ahead && distance > POLICE.patrolNear * 0.8 && !this.inView(x, z);
    };
    return this.traffic.spawnCar(spare, p.x + v.x * 2.5, p.z + v.z * 2.5, POLICE.patrolNear, POLICE.patrolFar, this.rng, fits);
  }

  /** Two cars across the street that the taxi is driving along, with just enough room to get past. */
  private blockRoad(): boolean {
    const { taxi, map, traffic } = this;
    const { currPosition: p, velocity: v } = taxi;
    const speed = Math.hypot(v.x, v.z);
    const spare = traffic.backup.filter((car) => !car.active).slice(0, 2);
    if (speed < 9 || spare.length < 2) return false;
    const line = lineStraightOn(map, { x: p.x, z: p.z, dirX: v.x / speed, dirZ: v.z / speed }, 190);
    const ahead = Math.max(95, speed * 3.2);
    if (line.length < ahead + 15) return false;
    const place = line.at(ahead);
    if (this.inView(place.x, place.z) && ahead < 130) return false;
    const road = map.graph.projectPoint(place.x, place.z, place.dirX, place.dirZ, 6);
    if (!road || road.edge.isRoundabout || road.distToNearestNode < 9) return false;
    if (traffic.everyone.some((c) => c.active && Math.hypot(c.x - place.x, c.z - place.z) < 11)) return false;
    // One across each lane, turned a little, and the gap now on this side, now on that
    const wide = road.halfWidth >= 4.4;
    const gap = this.rng.chance(0.5) ? 1 : -1;
    const places = wide
      ? [
          { along: 0, right: gap * (road.halfWidth - 2.4) },
          { along: 7, right: -gap * 1.6 },
        ]
      : [{ along: 0, right: gap * 1.3 }];
    places.forEach(({ along, right }, i) => {
      const car = spare[i];
      const at = line.at(ahead + along);
      const x = at.x - at.dirZ * right;
      const z = at.z + at.dirX * right;
      const way = this.rng.chance(0.5) ? 1 : -1;
      const yaw = Math.atan2(-at.dirX, -at.dirZ) + way * (Math.PI / 2 - 0.25);
      const y = map.heightMap.sample(x, z) + car.spec.h * 0.5 + RIDE_CLEARANCE;
      car.spawnOnEdge(road.edge, road.headingDot >= 0, road.t * road.edge.length, 0, x, y, z, yaw);
      car.speed = 0;
      this.recruit(car, 'block');
    });
    this.news.push({ kind: 'roadblock' });
    return true;
  }

  /** Might the player be looking at this place? */
  private inView(x: number, z: number): boolean {
    const { currPosition: p, forwardDir } = this.taxi;
    const dx = x - p.x;
    const dz = z - p.z;
    const distance = Math.hypot(dx, dz);
    // The camera is a little behind the taxi
    if (dx * forwardDir.x + dz * forwardDir.z < distance * 0.45) return distance < 32;
    if (distance > 210) return false;
    const y = this.map.heightMap.sample(x, z) + 1;
    return this.eyes.clear({ x: p.x, y: p.y + LOOKOUT, z: p.z }, { x, y, z });
  }

  /** Only some of them go for the taxi at the same time, the others wait for their turn. */
  private chooseAttackers(): void {
    const hunters = this.units.filter((u) => u.order === 'hunt').sort((a, b) => a.distance - b.distance);
    hunters.forEach((unit, i) => (unit.attacks = i < POLICE.attackers));
  }

  // --- When it is over ---

  /** The ticket has been written: nobody looks for the taxi for a while. */
  letGo(): void {
    this.wanted.end(POLICE.calmAfterFine);
    this.disband();
  }

  private disband(): void {
    for (const unit of this.units) {
      unit.command('leave');
      unit.siren = false;
      unit.age = 0;
    }
    this.bust = 0;
    this.officers = 0;
    this.trail.clear();
  }

  /** Back into the lanes, and those who were only called for the chase out of town. */
  private sendHome(dt: number): void {
    const { currPosition: p } = this.taxi;
    for (const unit of this.units) {
      const { car } = unit;
      if (this.joinLane(unit)) continue;
      const near = Math.hypot(car.x - p.x, car.z - p.z) < 30;
      if (unit.age > LOST_ITS_WAY && !near && (!this.inView(car.x, car.z) || unit.age > LOST_ITS_WAY * 3)) car.despawn();
    }
    if (dt > 0) this.recall(OUT_OF_TOWN);
  }

  /** Patrol cars that only came because of the chase are gone once they are far away and nobody looks. */
  private recall(beyond: number): void {
    const { currPosition: p } = this.taxi;
    for (const car of this.traffic.backup) {
      if (!car.active || car.driver || car.knocked) continue;
      if (Math.hypot(car.x - p.x, car.z - p.z) > beyond && !this.inView(car.x, car.z)) car.despawn();
    }
  }

  private joinLane(unit: Unit): boolean {
    const { car, drive } = unit;
    if (!car.upright || drive.speed < 2.5 || drive.stunned > 0) return false;
    const road = this.map.graph.projectPoint(car.x, car.z, car.dirX, car.dirZ, 12);
    if (!road || road.edge.isShortcut || road.edge.isRoundabout || road.edge.blocked) return false;
    const forward = road.headingDot >= 0;
    if (Math.abs(road.headingDot) < 0.985 || (road.edge.isOneWay && !forward)) return false;
    const { length } = road.edge;
    const progress = (forward ? road.t : 1 - road.t) * length;
    if (progress < 4 || progress > length - 14) return false;
    const lateral = forward ? road.signedLateral : -road.signedLateral;
    const lane = computeCarLaneOffset(road.edge, road.edge.lanesPerDir - 1);
    if (Math.abs(lateral - lane) > 1.4) return false;
    car.joinTraffic(road.edge, forward, progress, lane, lateral);
    car.offDuty = this.traffic.backup.includes(car);
    return true;
  }

  // --- For the screen ---

  /** @param everywhere shows all patrol cars in town, not only the near ones */
  blips(everywhere = false): Blip[] {
    const list: Blip[] = this.units.map(({ car, order, peckish }) => ({
      x: car.x,
      z: car.z,
      dirX: car.dirX,
      dirZ: car.dirZ,
      kind: order === 'leave' || peckish ? 'away' : order === 'hunt' ? 'chase' : order,
    }));
    const { phase } = this.wanted;
    const radius = everywhere ? 420 : phase === 'clear' ? POLICE.patrolBlipRadius : CHASE_BLIPS;
    for (const { x, z, dirX, dirZ } of this.patrols(radius)) {
      list.push({ x, z, dirX, dirZ, kind: phase === 'search' ? 'search' : 'patrol' });
    }
    return list;
  }

  /** Where they look for the taxi, while they have lost it */
  get searchArea(): { x: number; z: number; radius: number } | null {
    const { x, z, searching } = this.report;
    return this.wanted.phase === 'search' ? { x, z, radius: searchReach(searching) } : null;
  }

  /** How close to a patrol car one may not speed, or not show up at all during a chase */
  get reach(): number {
    return this.wanted.phase === 'clear' ? POLICE.speedingRadius * this.traits.notice : POLICE.joinRadius;
  }

  setClouds(clouds: readonly Cloud[]): void {
    this.eyes.clouds = clouds;
  }

  save(): WantedSave | null {
    return this.wanted.save();
  }

  /** The taxi is back on the street after the page was closed: they look for it around there. */
  restore(saved: WantedSave | null | undefined): void {
    this.reset();
    this.wanted.restore(saved);
    const { x, z } = this.taxi.currPosition;
    Object.assign(this.report, { x, z, vx: 0, vz: 0, searching: 0, inSight: false });
    this.nextPatrol = 1;
  }
}
