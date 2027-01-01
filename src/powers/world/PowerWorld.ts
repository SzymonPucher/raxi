import { t } from '../../i18n';
import * as THREE from 'three';
import { PowerFx } from '../../fx/PowerFx';
import { PhysicsWorld } from '../../physics/PhysicsWorld';
import type { Police } from '../../police/Police';
import { TrafficCar } from '../../traffic/TrafficCar';
import { TrafficManager } from '../../traffic/TrafficManager';
import { ArcadeVehicle } from '../../vehicle/ArcadeVehicle';
import { MapDefinition } from '../../world/mapData';
import { PowerManager } from '../PowerManager';
import { PowerCtx, PowerWorldActions } from '../PowerTypes';
import { BowlingBall } from './BowlingBall';
import { Convoy, RIDE_HEIGHT } from './Convoy';
import { DoughnutBox } from './Doughnuts';
import { IceBlocks } from './IceBlocks';
import { OilSlicks } from './OilSlicks';
import { Ejection, TractorBeam } from './Passengers';
import { PocketRamp, RAMP_LENGTH } from './PocketRamp';
import { RouteLine, laneOffset, lineStraightOn, lineToStop } from './RouteLine';
import { CoinTrail, TimeGates } from './RouteTreats';
import { SmokeScreen } from './SmokeScreen';
import { WreckingBall } from './WreckingBall';

export interface PowerWorldHost {
  map: MapDefinition;
  physics: PhysicsWorld;
  vehicle: ArcadeVehicle;
  traffic: TrafficManager;
  police: Police;
  powers: PowerManager;
  fx: PowerFx;
  /** Where the next passenger gets off, or null with nobody on board */
  nextStop(): { x: number; z: number } | null;
  /** -1 = full left, 1 = full right */
  steering(): number;
  /** Where a piece of a part is on the taxi: metres to the right, up from the road and to the front */
  locatePart(powerId: string, piece: string, into: THREE.Vector3): boolean;
  shake(intensity: number, seconds: number): void;
  /** A car has just been wrecked, for the first time since it came into town */
  onWreck(car: TrafficCar): void;
  /** Puts the camera behind the taxi again after it jumped somewhere else */
  snapCamera(): void;
}

const SIREN_RADIUS = 90;
const GATE_SECONDS = 2;
const GATE_MOMENTUM = 3;
const ALL_COINS_SECONDS = 3;
const CAR_CASH = 3;
const STRIKE = 4;
const STRIKE_CASH = 25;
/** Seconds between two rockets from the rack */
const ROCKET_INTERVAL = 0.17;
/** Coin Magnet */
const MAGNET_REACH = 14;
const COIN_VALUE_MAX = 5;
const COIN_VALUE_STEP = 200;
/** Domino Effect: seconds a wreck can take another car with it, and from how far (m) */
const DOMINO_SECONDS = 1.6;
const DOMINO_REACH = 3.4;
/** An echo and a spare charge can follow while the first officer is still eating */
const DOUGHNUT_BOXES = 3;
/** Box of Doughnuts: metres from which a police car smells them */
const DOUGHNUT_REACH = 45;
/** Seconds that a police car spins on oil */
const SPIN_SECONDS = 1.8;

/** The things powers do to the town: coins on the road, a ball, a ramp, frozen cars and so on. */
export class PowerWorld implements PowerWorldActions {
  public readonly group = new THREE.Group();
  public readonly convoy: Convoy;
  public readonly ball: BowlingBall;
  public readonly ramp: PocketRamp;
  public readonly coins: CoinTrail;
  public readonly gates: TimeGates;
  public readonly ejection: Ejection;
  public readonly beam = new TractorBeam();
  private readonly chainBall: WreckingBall;
  private readonly dominoes = new Map<TrafficCar, number>();
  private readonly ice = new IceBlocks();
  public readonly smokeScreen = new SmokeScreen();
  public readonly oil: OilSlicks;
  public readonly doughnuts: DoughnutBox[];
  private siren = false;
  private rocket = false;
  private lastRoll = -1;
  private rocketsLeft = 0;
  private rocketTimer = 0;
  private readonly spot = new THREE.Vector3();
  private readonly other = new THREE.Vector3();

  constructor(private readonly host: PowerWorldHost) {
    const { map, physics, traffic } = host;
    this.convoy = new Convoy(map.heightMap);
    this.ball = new BowlingBall(map, physics, traffic);
    this.chainBall = new WreckingBall((x, z) => map.heightMap.sample(x, z), traffic);
    this.ramp = new PocketRamp(map.heightMap, physics);
    this.coins = new CoinTrail(map);
    this.gates = new TimeGates(map);
    this.ejection = new Ejection((x, z) => map.heightMap.sample(x, z));
    this.oil = new OilSlicks((x, z) => map.heightMap.sample(x, z));
    this.doughnuts = Array.from({ length: DOUGHNUT_BOXES }, () => new DoughnutBox((x, z) => map.heightMap.sample(x, z)));
    this.group.add(
      this.convoy.group,
      this.ball.group,
      this.ramp.group,
      this.coins.group,
      this.gates.group,
      this.ejection.group,
      this.beam.group,
      this.chainBall.group,
      this.ice.mesh,
      this.smokeScreen.mesh,
      this.oil.group,
      ...this.doughnuts.map(({ group }) => group)
    );
  }

  reset(): void {
    this.convoy.clear();
    this.ball.stop();
    this.ramp.fold();
    this.coins.clear();
    this.gates.clear();
    this.ejection.clear();
    this.beam.clear();
    this.ice.clear();
    this.chainBall.clear();
    this.dominoes.clear();
    this.smokeScreen.clear();
    this.oil.clear();
    for (const box of this.doughnuts) box.clear();
    this.siren = false;
    this.rocket = false;
    this.rocketsLeft = 0;
    this.host.traffic.sirenRadius = 0;
  }

  /** A point on the taxi: metres to the right, up from the road and to the front. */
  private onTaxi(right: number, up: number, front: number, into = this.spot): THREE.Vector3 {
    const { currPosition, rightDir, upDir, forwardDir } = this.host.vehicle;
    return into
      .copy(currPosition)
      .addScaledVector(rightDir, right)
      .addScaledVector(upDir, up - RIDE_HEIGHT)
      .addScaledVector(forwardDir, front);
  }

  /** Where a part works from: its own place on the taxi, or the given one while it has no model. */
  private atPart(powerId: string, piece: string, right: number, up: number, front: number): THREE.Vector3 {
    const { other } = this;
    return this.host.locatePart(powerId, piece, other)
      ? this.onTaxi(other.x, other.y, other.z)
      : this.onTaxi(right, up, front);
  }

  private route(straightOn = 0): RouteLine | null {
    const { map, vehicle, powers } = this.host;
    const stop = this.host.nextStop();
    if (stop) return lineToStop(map, vehicle.currPosition, stop, powers.has('local_knowledge'));
    return straightOn > 0 ? lineStraightOn(map, vehicle.footprint(), straightOn) : null;
  }

  /** Counts a car as wrecked: once each, and never a cyclist. `falls` lets it take another one with it. */
  wreck(car: TrafficCar, falls = true): boolean {
    if (car.isCyclist || car.wrecked) return false;
    car.wrecked = true;
    if (falls && this.host.powers.has('domino_effect')) this.dominoes.set(car, DOMINO_SECONDS);
    this.host.onWreck(car);
    return true;
  }

  // --- What powers can ask for ---

  wreckAround(radius: number): number {
    const { vehicle, traffic, fx } = this.host;
    const p = vehicle.currPosition;
    fx.shockwave(p.x, p.y, p.z, radius);
    this.host.shake(0.6, 0.3);
    return this.wreckAll(traffic.pushTrafficAround(p.x, p.z, radius, 24, true));
  }

  wreckAll(cars: readonly TrafficCar[]): number {
    return cars.reduce((n, car) => n + (this.wreck(car) ? 1 : 0), 0);
  }

  wreckCar(carId: number): boolean {
    const car = this.host.traffic.getCarById(carId);
    if (!car?.active || car.isCyclist || car.wrecked) return false;
    this.throwAside(car, car.speedAlong(this.host.vehicle.forwardDir.x, this.host.vehicle.forwardDir.z), 9, 4);
    return this.wreck(car);
  }

  layCoins(count: number): void {
    const line = this.route();
    if (line) this.coins.lay(line, count);
  }

  layGates(count: number): void {
    const line = this.route();
    if (line) this.gates.lay(line, count);
  }

  slipstreamGap(): number | null {
    const from = this.host.vehicle.footprint();
    const car = this.host.traffic.carAhead(from, 18, 1.7, true);
    if (!car) return null;
    return Math.hypot(car.x - from.x, car.z - from.z) - from.halfLength - car.spec.l * 0.5;
  }

  setSmoke(on: boolean): void {
    this.smokeScreen.pour(on);
  }

  spillOil(): void {
    const p = this.onTaxi(0, 0, -4.6);
    this.oil.spill(p.x, p.z);
  }

  throwDoughnuts(): boolean {
    const { vehicle, police } = this.host;
    const guest = police.hungry(DOUGHNUT_REACH);
    if (!guest) return false;
    const { x, z } = vehicle.velocity;
    const speed = Math.hypot(x, z);
    const from = this.onTaxi(0, 1, -2.9);
    const room = speed > 1 ? police.eyes.freeWay(from, x / speed, z / speed, 70) : 70;
    const box = this.doughnuts.find(({ place }) => !place) ?? this.doughnuts[0];
    box.throw(from, vehicle.velocity, room, guest);
    return true;
  }

  dropRamp(): void {
    const { map, vehicle } = this.host;
    const from = vehicle.footprint();
    const distance = 15 + vehicle.speed * 0.5;
    let x = from.x + from.dirX * distance;
    let z = from.z + from.dirZ * distance;
    let { dirX, dirZ } = from;
    // Keep it on the asphalt when the street bends
    const road = map.graph.projectPoint(x, z, dirX, dirZ, 14);
    if (road && Math.abs(road.headingDot) > 0.75) {
      const along = Math.sign(road.headingDot);
      dirX = road.dirX * along;
      dirZ = road.dirZ * along;
      const room = Math.max(0, road.halfWidth - 1.9);
      const aside = Math.max(-room, Math.min(room, road.signedLateral));
      x = road.closestX + road.rightX * aside;
      z = road.closestZ + road.rightZ * aside;
    }
    this.ramp.drop(x, z, dirX, dirZ);
    this.host.fx.dustRing(x + dirX * RAMP_LENGTH * 0.5, z + dirZ * RAMP_LENGTH * 0.5, 5);
  }

  bowl(): void {
    const from = this.host.vehicle.footprint();
    this.ball.roll(from.x, from.z, from.dirX, from.dirZ, this.host.vehicle.speed);
    this.host.shake(0.3, 0.2);
  }

  yoinkCarAhead(): boolean {
    const { vehicle, traffic, fx } = this.host;
    const from = vehicle.footprint();
    const car = traffic.carAhead(from, 45, 5);
    if (!car) return false;
    const distance = Math.hypot(car.x - from.x, car.z - from.z);
    // High enough to sail over the roof and come down well behind the taxi
    const back = (distance + 24) / 2.2;
    const magnet = this.atPart('yoink_magnet', 'magnet', 0, 1.7, 1);
    this.other.set(car.x, car.y, car.z);
    for (let i = 0; i < 3; i++) {
      fx.lightning.strike(magnet, this.other, {
        color: i % 2 ? 0x40c4ff : 0xff4081,
        width: 0.4,
        life: 0.5,
        wild: 0.06 + i * 0.03,
      });
    }
    fx.glow.burst(car.x, car.y, car.z, 18, 6, { life: 0.5, size: 0.7, color: 0xffffff, endColor: 0xff4081, stretch: 3 }, 4);
    car.launch(vehicle.velocity.x - from.dirX * back, 12.5, vehicle.velocity.z - from.dirZ * back, {
      x: -from.dirZ * 3.4,
      y: (Math.random() - 0.5) * 3,
      z: from.dirX * 3.4,
    });
    this.wreck(car);
    return true;
  }

  ramThrough(): void {
    const { vehicle, traffic, fx } = this.host;
    const speed = vehicle.preImpactVelocity.length();
    for (const car of traffic.touching(vehicle.footprint(0.6), 0.5)) {
      this.throwAside(car, speed * 0.6, 5, 9);
      fx.smack(car.x, car.y + 0.3, car.z);
      this.wreck(car);
    }
    vehicle.driveOn(0.7);
    this.host.shake(0.55, 0.25);
  }

  punchCarAhead(): boolean {
    const { vehicle, traffic, fx } = this.host;
    if (vehicle.speed < 8 || vehicle.isGhost || vehicle.isAboveTraffic) return false;
    const from = vehicle.footprint();
    const car = traffic.carAhead(from, 14, 1.8);
    if (!car) return false;
    const gap = Math.hypot(car.x - from.x, car.z - from.z) - from.halfLength - car.spec.l * 0.5;
    const closing =
      vehicle.velocity.x * from.dirX + vehicle.velocity.z * from.dirZ - car.speedAlong(from.dirX, from.dirZ);
    if (closing < 4 || gap > Math.min(5, closing * 0.35)) return false;
    this.throwAside(car, vehicle.speed * 0.6 + 12, 7, 7);
    fx.smack(car.x - from.dirX * car.spec.l * 0.4, car.y + 0.2, car.z - from.dirZ * car.spec.l * 0.4);
    this.host.shake(0.45, 0.2);
    this.wreck(car);
    return true;
  }

  zapNearestCar(radius: number): boolean {
    const { vehicle, traffic, fx } = this.host;
    const p = vehicle.currPosition;
    const car = traffic.nearestCar(p.x, p.z, radius);
    if (!car) return false;
    const coil = this.atPart('tesla_coil', 'charge', 0, 2.4, -1.15);
    fx.zap(coil, this.other.set(car.x, car.y + car.spec.h * 0.4, car.z));
    this.throwAside(car, vehicle.speed * 0.4, 10, 5.5);
    this.wreck(car);
    return true;
  }

  /** Throws a car forwards and to the side it is already on. */
  private throwAside(car: TrafficCar, forward: number, aside: number, up: number): void {
    const from = this.host.vehicle.footprint();
    const lateral = (car.z - from.z) * from.dirX - (car.x - from.x) * from.dirZ;
    const side = (lateral || this.host.steering() || 1) > 0 ? 1 : -1;
    car.launch(
      from.dirX * forward - from.dirZ * side * aside,
      up,
      from.dirZ * forward + from.dirX * side * aside,
      { x: from.dirZ * 3.5, y: side * -2.5, z: -from.dirX * 3.5 }
    );
  }

  freezeTraffic(radius: number, seconds: number): number {
    const { vehicle, traffic, fx } = this.host;
    const p = vehicle.currPosition;
    fx.freezeWave(p.x, p.y, p.z, Math.min(60, radius));
    return traffic.freezeAround(p.x, p.z, radius, seconds);
  }

  setSiren(on: boolean): void {
    this.siren = on;
    this.host.traffic.sirenRadius = on ? SIREN_RADIUS : 0;
  }

  get sirenOn(): boolean {
    return this.siren;
  }

  wormhole(distance: number): boolean {
    const { map, vehicle, traffic, fx } = this.host;
    const line = this.route(distance + 5);
    if (!line) return false;
    // Not into the arms of the passenger's welcome party
    const jump = Math.min(distance, line.length - (this.host.nextStop() ? 26 : 4));
    if (jump < 45) return false;
    const exit = line.at(jump);
    const side = laneOffset(map, exit);
    const x = exit.x - exit.dirZ * side;
    const z = exit.z + exit.dirX * side;
    const ground = map.heightMap.sample(x, z);

    fx.portal(this.onTaxi(0, 1.1, 2.6).clone(), vehicle.forwardDir);
    traffic.pushTrafficAround(x, z, 10, 13);
    vehicle.teleport(x, ground + RIDE_HEIGHT + 0.12, z, exit.dirX, exit.dirZ);
    this.convoy.regroup(vehicle);
    this.host.snapCamera();
    fx.portal(this.onTaxi(0, 1.1, -3.2).clone(), vehicle.forwardDir);
    this.host.shake(0.7, 0.3);
    return true;
  }

  setMonster(on: boolean): void {
    const { vehicle, fx } = this.host;
    vehicle.setMonster(on);
    const p = vehicle.currPosition;
    fx.dustRing(p.x, p.z, 6, 1.8);
    if (on) vehicle.hop(1.1);
  }

  setRocket(on: boolean): void {
    this.rocket = on;
    if (!on) return;
    const { fx } = this.host;
    const p = this.onTaxi(0, 0.3, -2.6);
    fx.dustRing(p.x, p.z, 7, 2);
    fx.glow.burst(p.x, p.y, p.z, 22, 9, { life: 0.45, size: 0.8, color: 0xffcc80, endColor: 0xff3d00, drag: 2, stretch: 2 });
    this.host.shake(0.9, 0.5);
  }

  /** How far the camera should back off to see who follows the taxi */
  get cameraRetreat(): number {
    return Math.min(3, this.convoy.places.length * 0.6);
  }

  get rocketOn(): boolean {
    return this.rocket;
  }

  barrelRoll(): void {
    const { vehicle, fx } = this.host;
    const steer = this.host.steering();
    const direction = Math.abs(steer) > 0.05 ? Math.sign(steer) : -this.lastRoll;
    this.lastRoll = direction;
    vehicle.barrelRoll(direction);
    const p = this.onTaxi(-direction * 0.9, 0.3, 0);
    fx.dustRing(p.x, p.z, 3.6, 1.2);
  }

  fireworks(rockets: number): void {
    this.rocketsLeft = rockets;
    this.rocketTimer = 0;
  }

  bombBlast(): void {
    const { vehicle, traffic, fx } = this.host;
    const p = this.atPart('ticking_bomb', 'bomb', 0, 1.2, -2.2);
    fx.blast(p.x, p.y, p.z);
    this.wreckAll(traffic.pushTrafficAround(p.x, p.z, 11, 17));
    vehicle.hop(1.6);
    this.host.shake(1.3, 0.6);
  }

  /** The passenger leaves through the roof and glides to (x, z). */
  eject(x: number, z: number): void {
    const { vehicle, fx } = this.host;
    const roof = this.atPart('ejector_seat', 'seat', 0.3, 1.5, -0.5);
    this.ejection.launch(roof, vehicle.velocity, x, z);
    fx.glow.burst(roof.x, roof.y, roof.z, 18, 5, { life: 0.5, size: 1.1, color: 0xfff3c4, endColor: 0xff6d00, drag: 2 });
  }

  /** The passenger floats from (x, y, z) into the saucer on the roof. */
  beamUp(x: number, y: number, z: number): void {
    this.beam.lift(x, y, z);
  }

  // --- Every step ---

  update(dt: number, ctx: PowerCtx): void {
    const { vehicle, powers } = this.host;
    this.updateTreats(ctx);
    this.convoy.setSize(ctx.counter('duck_squad'), powers.has('mini_raxi'), vehicle);
    this.convoy.update(dt, vehicle);
    this.ramp.update(dt, vehicle);
    this.updateBall(dt, ctx);
    this.smashIce(dt, ctx);
    if (vehicle.isMonster) this.flatten(dt, ctx);
    if (this.rocket) this.plough(dt, ctx, t('BLAST OFF'));
    else if (ctx.counter('meltdown') && !vehicle.isGhost && !vehicle.isAboveTraffic) this.plough(dt, ctx, t('MELTED'));
    if (powers.has('wrecking_ball')) this.swingBall(dt, ctx);
    this.topple(dt, ctx);
    this.launchFireworks(dt);
    this.shakeOff(dt, ctx);
  }

  /** Smoke, oil and doughnuts for those on the taxi's tail. */
  private shakeOff(dt: number, ctx: PowerCtx): void {
    const { vehicle, police, traffic, fx } = this.host;
    this.smokeScreen.update(dt, this.onTaxi(0, 0.45, -2.7), vehicle.velocity);
    police.setClouds(this.smokeScreen.clouds);

    for (const car of this.oil.update(dt, traffic.everyone)) {
      const chaser = police.cars.find((unit) => unit.fit && unit.car === car);
      if (chaser) {
        chaser.drive.slip(SPIN_SECONDS);
        continue;
      }
      const { vx, vz } = car.motion;
      if (!car.knocked) {
        car.knock(vx, vz);
        car.body.setAngvel({ x: 0, y: (Math.random() < 0.5 ? -1 : 1) * (4 + Math.random() * 2), z: 0 }, true);
      }
      this.wreck(car);
      ctx.playSound('swish');
    }

    for (const box of this.doughnuts) {
      if (!box.place || !box.update(dt)) continue;
      const { x, y, z } = box.group.position;
      fx.debris.burst(x, y + 0.3, z, 14, 2.5, 3, { color: 0xf48fb1, size: 0.14, life: 1 });
    }
  }

  private updateTreats(ctx: PowerCtx): void {
    const { vehicle, fx } = this.host;
    const p = vehicle.currPosition;
    const coinsBefore = this.coins.left;
    const gatesBefore = this.gates.left;
    // The ride is over: what is left on the road goes with it
    if (coinsBefore + gatesBefore > 0 && !this.host.nextStop()) {
      this.coins.clear();
      this.gates.clear();
    }

    const magnet = this.host.powers.has('coin_magnet');
    const found = this.coins.collect(p.x, p.y, p.z, magnet ? MAGNET_REACH : undefined);
    if (found > 0) {
      const worth = magnet ? Math.min(COIN_VALUE_MAX, 1 + Math.floor(ctx.sense.wallet / COIN_VALUE_STEP)) : 1;
      ctx.addCash(found * worth);
      ctx.playSound('coin');
      fx.glitter(p.x, p.y + 0.6, p.z, 5);
      if (this.coins.left === 0) {
        const seconds = ctx.addTime(ALL_COINS_SECONDS, 'Coin Trail');
        ctx.showPopup(t('🪙 ALL COINS +{seconds}s', { seconds: seconds.toFixed(1) }), '#ffd740');
      }
    }
    if (this.coins.left !== ctx.counter('coin_trail')) ctx.setCounter('coin_trail', this.coins.left);

    if (this.gates.pass(p.x, p.z) > 0) {
      const seconds = ctx.addTime(GATE_SECONDS, 'Time Gate');
      ctx.gain('momentum', GATE_MOMENTUM);
      ctx.surge(1);
      ctx.playSound('ding');
      ctx.showPopup(t('⛩️ TIME GATE +{seconds}s', { seconds: seconds.toFixed(1) }), '#69f0ae');
      fx.glow.burst(p.x, p.y + 0.8, p.z, 30, 12, {
        life: 0.6,
        size: 0.8,
        color: 0xe0fff0,
        endColor: 0x00e5ff,
        drag: 1.5,
        stretch: 4,
      });
    }
    if (this.gates.left !== ctx.counter('time_gates')) ctx.setCounter('time_gates', this.gates.left);
  }

  private updateBall(dt: number, ctx: PowerCtx): void {
    if (!this.ball.rolling) return;
    const before = this.ball.pins;
    const cars = this.ball.update(dt);
    const hits = cars.length;
    if (hits === 0) return;
    this.wreckAll(cars);
    const { fx } = this.host;
    ctx.addCash(hits * CAR_CASH);
    ctx.addStyle(hits * 20, t('BOWLED'));
    ctx.playSound('crunch');
    fx.smack(this.ball.x, this.ball.y + 0.6, this.ball.z);
    if (before < STRIKE && this.ball.pins >= STRIKE && !ctx.sense.onBreak) {
      ctx.addCash(STRIKE_CASH);
      ctx.playSound('jackpot');
      ctx.showPopup(t('🎳 STRIKE! +${cash}', { cash: STRIKE_CASH }), '#ffd600', true);
      fx.confetti(this.ball.x, this.ball.y + 1, this.ball.z, 24);
    }
  }

  /** Frozen cars burst when the taxi runs into them; cyclists just thaw. */
  private smashIce(dt: number, ctx: PowerCtx): void {
    const { vehicle, traffic, fx } = this.host;
    if (vehicle.isGhost || vehicle.isMonster) return;
    const reach = 0.35 + vehicle.speed * dt * 1.2;
    for (const car of traffic.touching(vehicle.footprint(), reach)) {
      if (car.frozenFor <= 0) continue;
      if (car.isCyclist) {
        car.frozenFor = 0;
        continue;
      }
      fx.shatter(car.x, car.y, car.z, vehicle.velocity.x, vehicle.velocity.z);
      this.wreck(car, false);
      car.despawn();
      ctx.addCash(CAR_CASH);
      ctx.addStyle(15, t('ICE BREAKER'));
      ctx.playSound('freeze');
      this.host.shake(0.3, 0.15);
    }
  }

  /** Monster Raxi: cars under the giant wheels end up flat. */
  private flatten(dt: number, ctx: PowerCtx): void {
    const { vehicle, traffic, fx } = this.host;
    for (const car of traffic.touching(vehicle.footprint(0.45), vehicle.speed * dt)) {
      if (car.isCyclist || !car.upright) {
        this.throwAside(car, vehicle.speed * 0.5, 6, 3);
        continue;
      }
      car.crush();
      this.wreck(car, false);
      vehicle.hop(0.35);
      ctx.addCash(CAR_CASH);
      ctx.addStyle(25, t('CRUSHED'));
      ctx.playSound('crunch');
      fx.dustRing(car.x, car.z, 4.5, 1.4);
      fx.glow.burst(car.x, car.y, car.z, 10, 7, { life: 0.4, size: 0.5, color: 0xffecb3, endColor: 0xff6d00, gravity: 14, stretch: 4 }, 3);
      this.host.shake(0.55, 0.22);
    }
  }

  /** Rocket Booster and Meltdown: everything in the way flies off to the sides. */
  private plough(dt: number, ctx: PowerCtx, label: string): void {
    const { vehicle, traffic, fx } = this.host;
    for (const car of traffic.touching(vehicle.footprint(0.7), vehicle.speed * dt * 2)) {
      this.throwAside(car, vehicle.speed * 0.8, 11, 7);
      this.wreck(car);
      ctx.addStyle(10, label);
      ctx.playSound('crunch');
      fx.smack(car.x, car.y, car.z);
    }
  }

  /** Wrecking Ball: swings out behind the taxi in a drift. */
  private swingBall(dt: number, ctx: PowerCtx): void {
    const { vehicle, fx } = this.host;
    const drifting = ctx.sense.drifting && !vehicle.isGhost && !ctx.sense.airborne;
    const cars = this.chainBall.update(dt, drifting, this.onTaxi(0, 0.55, -2.5), vehicle.rightDir, vehicle.velocity);
    for (const car of cars) {
      const { at } = this.chainBall;
      const away = Math.hypot(car.x - at.x, car.z - at.z) || 1;
      car.launch(
        vehicle.velocity.x * 0.4 + ((car.x - at.x) / away) * 13,
        5.5,
        vehicle.velocity.z * 0.4 + ((car.z - at.z) / away) * 13,
        { x: 3, y: (Math.random() - 0.5) * 6, z: 3 }
      );
      fx.smack(at.x, at.y + 0.3, at.z);
      ctx.playSound('clank');
      if (this.wreck(car)) ctx.addStyle(15, t('WRECKING BALL'));
    }
  }

  /** Domino Effect: a flying wreck knocks over the first car it comes close to. */
  private topple(dt: number, ctx: PowerCtx): void {
    for (const [car, left] of this.dominoes) {
      if (left <= 0 || !car.active) {
        this.dominoes.delete(car);
        continue;
      }
      this.dominoes.set(car, left - dt);
      const next = this.host.traffic.nearestCar(car.x, car.z, DOMINO_REACH + car.spec.l * 0.25, car);
      if (!next || next.wrecked || Math.abs(next.y - car.y) > 2.5) continue;
      this.dominoes.delete(car);
      const dx = next.x - car.x;
      const dz = next.z - car.z;
      const d = Math.hypot(dx, dz) || 1;
      next.launch((dx / d) * 9, 4.5, (dz / d) * 9, { x: (dz / d) * 3, y: 1, z: (-dx / d) * 3 });
      this.host.fx.smack(next.x, next.y + 0.3, next.z);
      ctx.playSound('crunch');
      if (this.wreck(next, false)) ctx.showPopup(t('DOMINO!'), '#ffe082');
    }
  }

  private launchFireworks(dt: number): void {
    if (this.rocketsLeft <= 0) return;
    this.rocketTimer -= dt;
    if (this.rocketTimer > 0) return;
    this.rocketTimer = ROCKET_INTERVAL;
    this.rocketsLeft--;
    const { fx, vehicle } = this.host;
    const rack = this.atPart('fireworks_rack', 'rockets', 0, 1.9, -1.3);
    fx.launchRocket(rack, vehicle.velocity, vehicle.forwardDir, this.rocketsLeft);
  }

  // --- Every frame ---

  draw(dt: number, alpha: number): void {
    const { vehicle, traffic, fx } = this.host;
    const p = vehicle.currPosition;
    this.coins.draw(dt, p.x, p.y, p.z);
    this.chainBall.draw();
    this.gates.draw(dt);
    this.convoy.draw(dt, alpha, vehicle.speed);
    this.ball.draw(alpha);
    this.ramp.draw();
    this.ice.draw(dt, traffic);
    this.smokeScreen.draw(dt);
    for (const box of this.doughnuts) box.draw();
    this.beam.draw(dt, this.atPart('tractor_beam', 'ufo', 0, 2.1, -0.75));
    if (this.ejection.thrusting) {
      const seat = this.ejection.group.position;
      fx.glow.spawn(seat.x, seat.y - 0.3, seat.z, 0, -6, 0, { life: 0.4, size: 1.3, color: 0xfff3c4, endColor: 0xff3d00 });
    }
    this.ejection.draw(dt);
  }
}
