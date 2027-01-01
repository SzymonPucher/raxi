import { POLICE } from '../core/config/police';
import { Rng } from '../core/Rng';
import { RouteLine, lineStraightOn, lineToStop } from '../powers/world/RouteLine';
import { TrafficCar } from '../traffic/TrafficCar';
import type { TrafficManager } from '../traffic/TrafficManager';
import type { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import type { MapDefinition } from '../world/mapData';
import type { Eyes } from './Eyes';
import { Pursuit } from './Pursuit';
import type { Trail } from './Trail';

/**
 * `hunt`: after the taxi. `search`: look for it. `block`: stand across the road. `leave`: back to the traffic.
 */
export type Order = 'hunt' | 'search' | 'block' | 'leave';

/** What they try next, from behind: into its boot, into its side so that it spins, or past it and brake. */
type Trick = 'ram' | 'spin' | 'pass';

/** What everybody hears over the radio */
export interface Report {
  /** Where the taxi is, or was when somebody last saw it, and how fast it goes */
  x: number;
  z: number;
  vx: number;
  vz: number;
  /** Which way it points */
  dirX: number;
  dirZ: number;
  inSight: boolean;
  /** Seconds since they began to search */
  searching: number;
  units: readonly Unit[];
}

/** Something tasty on the road */
export interface Treat {
  x: number;
  z: number;
  /** How long it takes to eat it */
  seconds: number;
}

export interface Beat {
  map: MapDefinition;
  traffic: TrafficManager;
  taxi: ArcadeVehicle;
  eyes: Eyes;
  trail: Trail;
  rng: Rng;
}

/** Seconds between two decisions */
const THINKING = 0.11;
/** Within this distance they see what they are doing, and get physical */
const CLOSE = 42;
/** Houses are only solid this far around the taxi */
const SOLID = 120;
/** Ways round an obstacle, in radians to the right */
const DETOURS = [0, 0.16, -0.16, 0.34, -0.34, 0.58, -0.58, 0.9, -0.9, 1.35, -1.35];
/** Where a taxi that hardly moves is boxed in: metres ahead of it and to its right */
const SLOTS = [
  [5, 0],
  [-5, 0],
  [0.3, -2.25],
  [0.3, 2.25],
] as const;

/** How far from the place where it was seen last they look for the taxi, after so many seconds. */
export const searchReach = (seconds: number): number => 30 + Math.min(110, seconds * 7);

/** Metres from which a doughnut can be reached through the window, and seconds after which nobody wants it any more */
const IN_REACH = 5;
const APPETITE = 8;

/** So close behind another car, metre by metre from middle to middle, they touch */
const BUMPER_TO_BUMPER = 5.5;
/** Half the length and half the width of the taxi */
const TAXI = { l: 2.35, w: 0.95 };
/** Whoever goes home and has the taxi in front of the bumper backs off, until there is enough room to turn round */
const MAKE_WAY = { from: 1.8, until: 2.6 };
/** They do not drive past a taxi this close ahead either, but leave the other way */
const OTHER_WAY = 25;

const clamp = (v: number, least: number, most: number) => Math.max(least, Math.min(most, v));

/** Half the width and half the length of the taxi, as it shows to someone who looks this way. */
function outline({ forwardDir: f }: ArcadeVehicle, dirX: number, dirZ: number): { across: number; along: number } {
  const level = Math.min(1, Math.abs(f.x * dirX + f.z * dirZ));
  const turned = Math.sqrt(1 - level * level);
  return { across: level * TAXI.w + turned * TAXI.l, along: level * TAXI.l + turned * TAXI.w };
}

/** One police car on a chase: decides where to go, and tells the driver. */
export class Unit {
  public readonly drive: Pursuit;
  public order: Order = 'hunt';
  /** Has the taxi in sight */
  public sees = false;
  public siren = true;
  /** Metres to where the taxi is thought to be */
  public distance = Infinity;
  /** One of those who may touch the taxi right now */
  public attacks = true;
  /** Seconds since it was sent out */
  public age = 0;
  /** Seconds left of a break */
  public eating = 0;
  /** Doughnuts it has its eyes on, and nothing else */
  public treat: Treat | null = null;
  private appetite = 0;
  private slot = -1;
  private thinking = 0;
  /** Leaves the taxi alone for so many seconds */
  private pause = 0;
  private trick: Trick = 'ram';
  /** Seconds of pushing the taxi along */
  private pushing = 0;
  private side: 1 | -1 = 1;
  private lastDetour = 0;
  private route: RouteLine | null = null;
  private routeAge = 0;
  private goal: { x: number; z: number } | null = null;
  private stuck = 0;
  /** Seconds of reversing, and which way the rear swings */
  private reversing = 0;
  public timesStuck = 0;
  /** Seconds it has been standing at a road block */
  private waiting = 0;
  /** On the way home with the taxi right in front */
  private blocked = false;

  constructor(
    public readonly car: TrafficCar,
    private readonly beat: Beat
  ) {
    this.drive = new Pursuit(car, beat.map.heightMap);
    this.thinking = beat.rng.next() * THINKING;
    this.plan();
  }

  /** Still has wheels to drive on */
  get fit(): boolean {
    return this.car.active && this.car.driver === this.drive;
  }

  get alert(): boolean {
    return this.fit && !this.peckish && this.car.frozenFor <= 0 && this.drive.stunned <= 0;
  }

  /** Eats, or is on the way to do so */
  get peckish(): boolean {
    return this.eating > 0 || this.treat !== null;
  }

  tempt(treat: Treat): void {
    this.treat = treat;
    this.appetite = APPETITE;
    this.route = null;
    this.slot = -1;
    this.reversing = 0;
  }

  /** The blue lights stay on for as long as it is after the taxi, whether with the siren or without. */
  get lit(): boolean {
    return this.fit && this.order !== 'leave' && !this.peckish;
  }

  /** It has just touched the taxi, or the taxi it. */
  touched(): void {
    this.pushing = 0;
    this.pause = POLICE.ramPause * this.beat.rng.range(0.8, 1.3);
    this.plan();
  }

  private plan(): void {
    const { rng } = this.beat;
    this.side = rng.chance(0.5) ? 1 : -1;
    this.trick = rng.weightedPick<Trick>(['ram', 'spin', 'pass'], [1.2, 0.8, 1]);
  }

  command(order: Order): void {
    if (order === this.order) return;
    this.order = order;
    this.route = null;
    this.goal = null;
    this.waiting = 0;
    this.slot = -1;
    this.blocked = false;
  }

  /** Before every physics step. */
  step(dt: number, pace: number, report: Report): void {
    const own = dt * pace;
    this.age += own;
    this.pause = Math.max(0, this.pause - own);
    this.routeAge += own;
    this.distance = Math.hypot(report.x - this.car.x, report.z - this.car.z);
    // Without a bang nobody else notices. Whoever drives past it is not pushing, though
    const { velocity } = this.drive;
    const together = Math.hypot(report.vx - velocity.x, report.vz - velocity.z) < 3 && Math.hypot(report.vx, report.vz) > 7;
    const pushes = this.order === 'hunt' && !this.peckish && this.distance < BUMPER_TO_BUMPER && together;
    this.pushing = pushes ? this.pushing + own : 0;
    if (this.pushing > 0.7) this.touched();
    this.appetite -= own;
    if (this.appetite <= 0) this.treat = null;
    if (this.eating > 0) {
      this.eating -= own;
      this.drive.go(this.car.x + this.car.dirX * 8, this.car.z + this.car.dirZ * 8, 0);
    } else if (this.reversing > 0) {
      this.reversing -= own;
    } else {
      this.thinking -= own;
      if (this.thinking <= 0) {
        this.thinking = THINKING;
        this.think(report);
      }
      this.watchForWalls(own);
    }
    this.drive.drive(dt, pace);
  }

  private think(report: Report): void {
    const { drive } = this;
    drive.topSpeed = POLICE.topSpeed;
    drive.skill = POLICE.skill;
    drive.eager = 1;
    if (this.treat) this.fetch(this.treat);
    else if (this.order === 'block') {
      const { car } = this;
      this.waiting += THINKING;
      drive.go(car.x + car.dirX * 8, car.z + car.dirZ * 8, 0);
      const passed = (car.x - report.x) * report.vx + (car.z - report.z) * report.vz < 0;
      if ((passed && this.distance > 14) || this.waiting > 16) this.command('hunt');
    } else if (this.order === 'leave') this.leave();
    else if (this.order === 'search') this.search(report);
    else this.hunt(report);
  }

  /** Straight to the box, and stops next to it. */
  private fetch({ x, z, seconds }: Treat): void {
    const { car, drive } = this;
    const way = Math.hypot(x - car.x, z - car.z);
    if (way < IN_REACH && drive.speed < 7) {
      this.treat = null;
      this.eating = seconds;
    } else {
      this.steer(x, z, Math.min(drive.topSpeed, 2 + Math.sqrt(2 * 13 * Math.max(0, way - 3))), true);
    }
  }

  /** Wanted to drive, but did not get anywhere: backwards and out of there. */
  private watchForWalls(dt: number): void {
    const { car, drive } = this;
    const hangsOn = this.order === 'hunt' && this.slot >= 0 && this.distance < 7;
    const blocked = Math.abs(drive.wanted) > 2.5 && drive.speed < 1 && drive.stunned <= 0 && !hangsOn;
    this.stuck = blocked ? this.stuck + dt : Math.max(0, this.stuck - dt * 2);
    if (this.stuck < 0.35) return;
    // With a wall right in front there is no point in trying any longer
    if (this.stuck < 0.8 && this.beat.eyes.freeWay(car, car.dirX, car.dirZ, 4) > car.spec.l * 0.5 + 0.7) return;
    this.stuck = 0;
    this.timesStuck++;
    this.reversing = 0.9 + this.beat.rng.next() * 0.7;
    const swing = (this.timesStuck % 2 === 0 ? 1 : -1) * 5;
    drive.go(car.x - car.dirX * 9 - car.dirZ * swing, car.z - car.dirZ * 9 + car.dirX * swing, -7);
    this.route = null;
  }

  // --- After the taxi ---

  private hunt(report: Report): void {
    const { car, drive, distance } = this;
    const { x, z, vx, vz } = report;
    const speed = Math.hypot(vx, vz);
    // Further away than that they catch up, or nobody would ever see them
    if (distance > 70) {
      drive.topSpeed *= 1.15;
      drive.eager = 1.25;
    }
    const open = distance < CLOSE && this.freeTowards(x, z, distance) >= distance - 3;
    if (!open) {
      this.slot = -1;
      this.approach(x + vx * 0.3, z + vz * 0.3, drive.topSpeed);
      return;
    }
    if (speed < 7 && this.attacks) {
      this.boxIn(report);
      return;
    }
    this.slot = -1;
    const hx = speed > 3 ? vx / speed : report.dirX;
    const hz = speed > 3 ? vz / speed : report.dirZ;
    const dx = car.x - x;
    const dz = car.z - z;
    const ahead = dx * hx + dz * hz;
    const right = dz * hx - dx * hz;
    const sameWay = car.dirX * hx + car.dirZ * hz;
    /** So many metres ahead of the taxi and to its right, in a moment */
    const at = (a: number, r: number, soon = 0.25) => ({
      x: x + vx * soon + hx * a - hz * r,
      z: z + vz * soon + hz * a + hx * r,
    });

    if (ahead > 4 && sameWay > 0.2) {
      // In front: gets in its way and slows down
      const to = at(ahead + 13, 0);
      const pace = this.pause > 0 || !this.attacks ? speed - 1 : ahead > 17 ? speed - 9 : speed - 7;
      this.steer(to.x, to.z, Math.max(ahead > 9 ? 5 : 2.5, pace));
    } else if (ahead > 4) {
      // Comes towards it: meets it half-way, but not at full speed
      const soon = clamp(ahead / Math.max(10, speed + drive.speed), 0, 1.2);
      const to = at(1, this.attacks ? 0 : 4, soon);
      this.steer(to.x, to.z, ahead < 22 ? 6 : 14, !this.attacks);
    } else if (this.pause > 0 || !this.attacks) {
      // Behind, and draws breath
      const gap = this.attacks ? 9 : 15;
      const to = at(-2, clamp(right, -2.5, 2.5));
      this.steer(to.x, to.z, Math.max(3, speed + (-ahead - gap) * 0.8), true);
    } else if (this.trick === 'ram') {
      const to = at(-1, 0);
      this.steer(to.x, to.z, speed + POLICE.ramSpeed + clamp(-ahead - 8, 0, 20) * 0.5);
    } else if (this.trick === 'spin') {
      const level = ahead > -3.6 && Math.abs(right) < 3.4 && Math.abs(right) > 1.2;
      // First beside its rear wheel, then across its way
      const to = level ? at(5, -Math.sign(right) * 1.2) : at(-0.6, this.side * 2.7);
      this.steer(to.x, to.z, speed + (level ? 2.5 : POLICE.ramSpeed + 2));
    } else {
      const to = at(ahead > -7 ? 11 : 3, this.side * 3.3);
      this.steer(to.x, to.z, speed + POLICE.ramSpeed + 5);
    }
  }

  /** The taxi hardly moves: one in front, one behind, one on either side. */
  private boxIn({ x, z, dirX, dirZ, units }: Report): void {
    const { car } = this;
    const places = SLOTS.map(([a, r]) => ({ x: x + dirX * a - dirZ * r, z: z + dirZ * a + dirX * r }));
    const taken = units.filter((u) => u !== this && u.slot >= 0 && u.distance <= this.distance).map((u) => u.slot);
    const to = (i: number) => Math.hypot(places[i].x - car.x, places[i].z - car.z);
    const free = [0, 1, 2, 3].filter((i) => !taken.includes(i));
    if (free.length === 0) {
      this.slot = -1;
      this.steer(x, z, this.distance > 11 ? 8 : 0, true);
      return;
    }
    const wish = free.reduce((a, b) => (to(b) < to(a) ? b : a));
    // Nobody changes his mind for half a metre
    if (this.slot < 0 || !free.includes(this.slot) || to(wish) < to(this.slot) - 2) this.slot = wish;
    const place = places[this.slot];
    const left = to(this.slot);
    this.steer(place.x, place.z, left < 1.3 ? 0 : Math.min(13, 2 + left * 1.4));
  }

  /** The quickest way to a place: straight on, the way the taxi has gone, or along the streets. */
  private approach(x: number, z: number, speed: number): void {
    const { car, beat } = this;
    const distance = Math.hypot(x - car.x, z - car.z);
    if (distance < SOLID * 0.7 && this.freeTowards(x, z, distance) >= distance - 2) {
      this.steer(x, z, speed);
      return;
    }
    if (this.distance < SOLID) {
      const from = beat.trail.nearest(car.x, car.z, 26);
      const last = beat.trail.length - 1;
      if (from >= 0 && from < last) {
        const visible = (p: { x: number; z: number }) => {
          const way = Math.hypot(p.x - car.x, p.z - car.z);
          return way < 4 || this.freeTowards(p.x, p.z, way) >= way - 0.5;
        };
        const i = beat.trail.furthest(Math.min(last, from + 1), visible);
        const p = beat.trail.at(i);
        const next = beat.trail.at(i + 3);
        this.steer(p.x, p.z, this.paceInto(p.x, p.z, next.x - p.x, next.z - p.z, speed));
        return;
      }
    }
    this.alongStreets(x, z, speed);
  }

  private alongStreets(x: number, z: number, speed: number): boolean {
    const { car, drive, beat } = this;
    let here = this.route?.nearest(car.x, car.z);
    const moved = this.goal ? Math.hypot(this.goal.x - x, this.goal.z - z) : Infinity;
    if (!this.route || !here || here.off > 14 || (this.routeAge > 1.2 && moved > 12)) {
      this.route = lineToStop(beat.map, car, { x, z }, false);
      this.routeAge = 0;
      this.goal = { x, z };
      here = this.route.nearest(car.x, car.z);
    }
    const left = this.route.length - here.at;
    if (left < 6) {
      this.steer(x, z, Math.min(speed, 9));
      return false;
    }
    const look = clamp(drive.speed * 0.75, 9, 26);
    const p = this.route.at(here.at + look);
    const next = this.route.at(here.at + look + 12);
    this.steer(p.x, p.z, this.paceInto(p.x, p.z, next.dirX, next.dirZ, speed));
    return true;
  }

  /** How fast to go towards a corner after which the way leads in this direction. */
  private paceInto(x: number, z: number, onX: number, onZ: number, most: number): number {
    const dx = x - this.car.x;
    const dz = z - this.car.z;
    const way = Math.hypot(dx, dz);
    const on = Math.hypot(onX, onZ);
    if (way < 0.5 || on < 0.5) return most;
    const bend = Math.acos(clamp((dx * onX + dz * onZ) / (way * on), -1, 1));
    const corner = (46 - 37 * Math.min(1, bend / 1.35)) * this.drive.skill;
    return Math.min(most, Math.sqrt(corner * corner + 2 * 12 * Math.max(0, way - 5)));
  }

  // --- Looking for it ---

  private search(report: Report): void {
    const { beat, car } = this;
    const { rng, map } = beat;
    const first = !this.goal || (this.goal.x === report.x && this.goal.z === report.z);
    const there = this.goal && Math.hypot(this.goal.x - car.x, this.goal.z - car.z) < 13;
    if (!this.goal || there || this.routeAge > 11) {
      // First to where it was seen last, then further and further around the way it was going
      let to = { x: report.x, z: report.z };
      if (this.goal || report.searching > 3) {
        const reach = searchReach(report.searching);
        const angle = rng.next() * Math.PI * 2;
        const far = reach * Math.sqrt(rng.next());
        const on = clamp(Math.hypot(report.vx, report.vz), 0, 25) > 4 ? 2 : 0;
        to = { x: report.x + report.vx * on + Math.cos(angle) * far, z: report.z + report.vz * on + Math.sin(angle) * far };
        const road = map.graph.projectPoint(to.x, to.z, 0, 0, 60);
        if (road) to = { x: road.closestX, z: road.closestZ };
      }
      this.goal = to;
      this.route = lineToStop(map, car, to, false);
      this.routeAge = 0;
    }
    const age = this.routeAge;
    // Right after it has vanished they know which way it went
    if (first && report.searching < 6) this.approach(this.goal.x, this.goal.z, 27);
    else this.alongStreets(this.goal.x, this.goal.z, POLICE.searchSpeed);
    // `alongStreets` only plans anew when the way was lost
    this.routeAge = Math.min(this.routeAge, age);
  }

  // --- Going home ---

  /** Right after a ticket they stand all around the taxi: away from it, and without touching it again. */
  private makeWay(): boolean {
    const { car, drive, beat } = this;
    const { currPosition: p } = beat.taxi;
    const dx = p.x - car.x;
    const dz = p.z - car.z;
    const ahead = dx * car.dirX + dz * car.dirZ;
    const aside = Math.abs(dz * car.dirX - dx * car.dirZ);
    const { across, along } = outline(beat.taxi, car.dirX, car.dirZ);
    const gap = ahead - car.spec.l * 0.5 - along;
    const inFront = ahead > 0 && aside < car.spec.w * 0.5 + across + 0.1;
    this.blocked = inFront && gap < (this.blocked ? MAKE_WAY.until : MAKE_WAY.from);
    // Those right beside it drive straight on
    if (!this.blocked && Math.hypot(dx, dz) > car.spec.l * 0.5 + TAXI.l + 0.5) return false;
    const way = this.blocked ? -1 : 1;
    drive.go(car.x + car.dirX * 9 * way, car.z + car.dirZ * 9 * way, 4 * way);
    return true;
  }

  /** Along the street until it drives in a lane like everybody else, and the traffic can take over. */
  private leave(): void {
    const { car, drive, beat } = this;
    this.slot = -1;
    if (this.makeWay()) return;
    const road = beat.map.graph.projectPoint(car.x, car.z, car.dirX, car.dirZ, 22);
    if (!road) {
      if (!this.alongStreets(car.x + car.dirX * 30, car.z + car.dirZ * 30, 9)) this.route = null;
      return;
    }
    let line = lineStraightOn(beat.map, car, 40);
    const { currPosition: taxi } = beat.taxi;
    const met = line.nearest(taxi.x, taxi.z);
    if (met.off < 5 && met.at > 0.5 && met.at < OTHER_WAY) {
      line = lineStraightOn(beat.map, { x: car.x, z: car.z, dirX: -car.dirX, dirZ: -car.dirZ }, 40);
    }
    const look = clamp(drive.speed, 8, 14);
    const p = line.at(line.nearest(car.x, car.z).at + look);
    // To the right-hand side, unless the street is one-way
    const aside = road.edge.isOneWay ? 0 : road.halfWidth * 0.5;
    const near = Math.hypot(taxi.x - car.x, taxi.z - car.z) < 18;
    this.steer(p.x - p.dirZ * aside, p.z + p.dirX * aside, near ? 6 : 11, true);
  }

  // --- Steering ---

  /** Where there is more room to turn round: 1 is right, -1 left, and 0 if it does not matter. */
  private sideToTurn(): number {
    const { car, beat } = this;
    const right = beat.eyes.freeWay(car, -car.dirZ, car.dirX, 9);
    const left = beat.eyes.freeWay(car, car.dirZ, -car.dirX, 9);
    return Math.abs(right - left) < 1.5 ? 0 : Math.sign(right - left);
  }

  private freeTowards(x: number, z: number, length: number): number {
    const { car } = this;
    const dx = x - car.x;
    const dz = z - car.z;
    const way = Math.hypot(dx, dz);
    return way < 0.5 ? length : this.beat.eyes.freeWay(car, dx / way, dz / way, length);
  }

  /** Metres until another car is in the way. */
  private freeOfCars(dirX: number, dirZ: number, length: number, shy: boolean): number {
    const { car, drive } = this;
    let free = length;
    const meets = (x: number, z: number, speed: number, halfWidth: number, halfLength: number) => {
      const ahead = (x - car.x) * dirX + (z - car.z) * dirZ;
      const aside = Math.abs((z - car.z) * dirX - (x - car.x) * dirZ);
      if (ahead < 0.5 || aside > car.spec.w * 0.5 + halfWidth + 0.3) return;
      // Someone just as fast is no obstacle, but on the way home there is no hurry
      const closing = Math.max(this.order === 'leave' ? 0.6 : 0.15, (drive.speed - speed) / Math.max(6, drive.speed));
      free = Math.min(free, Math.max(0, ahead - car.spec.l * 0.5 - halfLength) / Math.min(1, closing));
    };
    const reach = (length + 8) ** 2;
    for (const c of this.beat.traffic.everyone) {
      if (!c.active || c === car || c.crushed || c.flying) continue;
      if ((c.x - car.x) ** 2 + (c.z - car.z) ** 2 > reach) continue;
      meets(c.x, c.z, c.speedAlong(dirX, dirZ), c.spec.w * 0.5, c.spec.l * 0.35);
    }
    const { taxi } = this.beat;
    const { currPosition: p, velocity: v } = taxi;
    if (shy && !taxi.isGhost) {
      const { across, along } = outline(taxi, dirX, dirZ);
      meets(p.x, p.z, v.x * dirX + v.z * dirZ, across, along * 0.8);
    }
    return free;
  }

  /** @param shy goes round the taxi as well */
  private steer(x: number, z: number, speed: number, shy = false): void {
    const { car, drive, beat } = this;
    const dx = x - car.x;
    const dz = z - car.z;
    const way = Math.max(0.01, Math.hypot(dx, dz));
    if (speed <= 0) {
      drive.go(x, z, 0);
      return;
    }
    const look = Math.min(Math.max(4, way), clamp(drive.speed * 0.8, 9, 30));
    const ax = dx / way;
    const az = dz / way;
    let best = { x: ax, z: az, free: 0, score: -Infinity, turn: 0 };
    for (const turn of DETOURS) {
      const cos = Math.cos(turn);
      const sin = Math.sin(turn);
      const dirX = ax * cos - az * sin;
      const dirZ = az * cos + ax * sin;
      const solid = beat.eyes.freeWay(car, dirX, dirZ, look);
      const free = Math.min(solid, this.freeOfCars(dirX, dirZ, look, shy));
      const score = free / look - Math.abs(turn) * 0.4 - (turn * this.lastDetour < 0 ? 0.1 : 0);
      if (score > best.score) best = { x: dirX, z: dirZ, free, score, turn };
      if (turn === 0 && free >= look) break;
    }
    this.lastDetour = best.turn;
    drive.roomier = best.x * car.dirX + best.z * car.dirZ < -0.2 ? this.sideToTurn() : 0;
    const most = best.free < look ? Math.sqrt(2 * 10 * Math.max(0, best.free - 2)) + 3.5 : Infinity;
    drive.go(car.x + best.x * look, car.z + best.z * look, Math.min(speed, most));
  }
}
