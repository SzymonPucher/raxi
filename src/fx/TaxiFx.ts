import * as THREE from 'three';
import { EventBus } from '../core/EventBus';
import { Shift } from '../gameplay/Shift';
import { PowerManager } from '../powers/PowerManager';
import { PowerSense } from '../powers/PowerTypes';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { TOY_SCALE } from '../vehicle/parts/shelf';
import { VehicleVisual } from '../vehicle/VehicleVisual';
import { EffectsManager } from './EffectsManager';
import { FloorLight } from './FloorLight';
import { PowerFx } from './PowerFx';
import { Ribbon } from './Ribbon';

export interface TaxiFxHost {
  events: EventBus;
  effects: EffectsManager;
  fx: PowerFx;
  powers: PowerManager;
  shift: Shift;
  sense: PowerSense;
  vehicle: ArcadeVehicle;
  visual: VehicleVisual;
  groundAt(x: number, z: number): number;
}

const SPARKS = [0xffffff, 0x4fc3f7, 0xffab40, 0xd580ff];
const REAR_WHEELS = [2, 3];

/**
 * Everything the parts on the taxi give off while they work: ribbons behind the wheels, sparks,
 * steam, smoke, confetti and light on the road.
 */
export class TaxiFx {
  public readonly group = new THREE.Group();
  private readonly rainbow = REAR_WHEELS.map(() => new Ribbon('rainbow', 1.6));
  private readonly fire = REAR_WHEELS.map(() => new Ribbon('fire', 1.1, 60, 0.45));
  private readonly vapour = [-1, 1].map(() => new Ribbon('vapour', 0.9));
  private readonly floor: FloorLight;
  private readonly unsubscribe: Array<() => void>;
  /** Seconds until each source gives off its next puff or spark */
  private readonly wait = new Map<string, number>();
  private time = 0;
  private party = 0;
  private styleGlow = 0;
  private wrapped = false;
  private wasBig = false;

  private readonly at = new THREE.Vector3();
  private readonly to = new THREE.Vector3();

  constructor(private readonly host: TaxiFxHost) {
    const { events, powers, fx, vehicle } = host;
    this.floor = new FloorLight(host.groundAt);
    this.group.add(this.floor.mesh);
    for (const ribbon of this.ribbons()) this.group.add(ribbon.mesh);
    this.unsubscribe = [
      events.on('power:activated', ({ powerId }) => {
        if (powerId === 'hydraulics') this.hop();
        if (powerId === 'nitro_tank') this.kick(0x9df0ff, 0x2f6bff);
        if (powerId === 'snooze_button') {
          const { x, z } = vehicle.currPosition;
          fx.wave(x, z, { from: 1, to: 26, seconds: 1.4, color: 0xb3e5fc, trail: 0x4f8fd8, depth: 12, wall: 1.2 });
        }
      }),
      events.on('style:jumpLand', ({ airtime }) => {
        const p = vehicle.currPosition;
        fx.dustRing(p.x, p.z, 2.6 + Math.min(3, airtime * 2.2), 1);
      }),
      events.on('style:event', () => {
        this.styleGlow = 1;
      }),
      events.on('fare:delivered', () => {
        const p = vehicle.currPosition;
        const jars = powers.getStacks('tip_jar') + powers.getStacks('piggy_bank');
        if (jars > 0) fx.glitter(p.x, p.y + 1.1, p.z, 5 + jars * 3);
        if (powers.has('celebrity_chauffeur')) fx.confetti(p.x, p.y + 1.4, p.z, 14);
      }),
      events.on('style:nearMiss', () => {
        if (powers.has('vampire_cab')) this.sip();
        else if (powers.has('rush_hour_hero')) {
          const p = vehicle.currPosition;
          fx.glow.burst(p.x, p.y + 0.6, p.z, 8, 7, { life: 0.4, size: 0.5, color: 0xfff176, endColor: 0xff3d00, stretch: 4 });
        }
      }),
    ];
  }

  private *ribbons(): Iterable<Ribbon> {
    yield* this.rainbow;
    yield* this.fire;
    yield* this.vapour;
  }

  dispose(): void {
    for (const off of this.unsubscribe) off();
    this.host.effects.driftSmoke = null;
  }

  clear(): void {
    for (const ribbon of this.ribbons()) ribbon.clear();
    this.wait.clear();
    this.floor.mesh.visible = false;
    this.party = 0;
    this.styleGlow = 0;
    this.wrapped = false;
    this.wasBig = false;
  }

  /** True once every `seconds`, so that a slow frame does not leave a gap for good. */
  private every(what: string, seconds: number, dt: number): boolean {
    const left = (this.wait.get(what) ?? 0) - dt;
    this.wait.set(what, left > 0 ? left : seconds);
    return left <= 0;
  }

  /** Sparks and dust under all four wheels as the rams push the taxi off the ground. */
  private hop(): void {
    const { fx, vehicle } = this.host;
    const p = vehicle.currPosition;
    fx.dustRing(p.x, p.z, 5.2, 1.5);
    for (const w of vehicle.wheels) {
      const { x, y, z } = w.contactPoint;
      fx.glow.burst(x, y + 0.1, z, 7, 6, { life: 0.45, size: 0.5, color: 0xfff3c4, endColor: 0xff9100, gravity: 14, stretch: 4 }, 3);
    }
  }

  /** The first moment of a nitro boost. */
  private kick(color: number, endColor: number): void {
    const { fx, visual, vehicle } = this.host;
    for (const side of [-0.65, 0.65]) {
      const p = visual.pointOnBody(side, 0.32, 2.5, this.at);
      fx.glow.burst(p.x, p.y, p.z, 14, 8, { life: 0.4, size: 0.7, color, endColor, drag: 3, stretch: 3 });
      fx.glow.spawn(p.x, p.y, p.z, vehicle.velocity.x * 0.7, 0, vehicle.velocity.z * 0.7, { life: 0.25, size: 2.6, color, alpha: 0.7 });
    }
  }

  /** Vampire Cab: red motes fly from the side of the car it brushed past into the roof. */
  private sip(): void {
    const { fx, vehicle, visual } = this.host;
    const roof = visual.pointOnBody(0, 1.4, 0.5, this.at);
    for (let i = 0; i < 16; i++) {
      const side = i % 2 ? 1 : -1;
      const from = visual.pointOnBody(side * (2 + Math.random()), 0.4 + Math.random(), Math.random() * 3 - 1.5, this.to);
      const life = 0.35 + Math.random() * 0.2;
      fx.glow.spawn(
        from.x,
        from.y,
        from.z,
        vehicle.velocity.x + (roof.x - from.x) / life,
        vehicle.velocity.y + (roof.y - from.y) / life,
        vehicle.velocity.z + (roof.z - from.z) / life,
        { life, size: 0.5, endSize: 0.25, color: 0xff1744, endColor: 0x880e4f, stretch: 2.5 }
      );
    }
  }

  update(dt: number): void {
    this.time += dt;
    this.layRibbons(dt);
    this.lightRoad(dt);
    this.sparkle(dt);
    this.smoke(dt);
  }

  private layRibbons(dt: number): void {
    const { powers, sense, vehicle, visual } = this.host;
    const moving = vehicle.speed > 4;
    const colourful = powers.has('rainbow_tires') && vehicle.isDriftMode && moving;
    const burning = (powers.getSlot('flux_capacitor')?.isActive ?? false) && moving;
    const half = 0.16 + powers.getStacks('rainbow_tires') * 0.07;
    REAR_WHEELS.forEach((index, i) => {
      const w = vehicle.wheels[index];
      const { x, y, z } = w.contactPoint;
      const right = vehicle.rightDir;
      if (colourful && w.grounded) {
        this.at.set(x - right.x * half, y + 0.09, z - right.z * half);
        this.to.set(x + right.x * half, y + 0.09, z + right.z * half);
        this.rainbow[i].extend(this.at, this.to);
      } else {
        this.rainbow[i].cut();
      }
      if (burning && w.grounded) {
        this.at.set(x, y + 0.04, z);
        this.to.set(x, y + 0.85, z);
        this.fire[i].extend(this.at, this.to);
      } else {
        this.fire[i].cut();
      }
    });
    const flying = powers.has('frequent_flyer') && moving && (sense.airborne || sense.speedKmh > 95);
    this.vapour.forEach((ribbon, i) => {
      if (flying) {
        const side = (i === 0 ? -1 : 1) * 1.42;
        ribbon.extend(visual.pointOnBody(side, 0.48, 0.35, this.at), visual.pointOnBody(side, 0.6, 0.35, this.to));
      } else {
        ribbon.cut();
      }
    });
    for (const ribbon of this.ribbons()) ribbon.update(dt);
  }

  private lightRoad(dt: number): void {
    const { powers, shift, vehicle } = this.host;
    const combo = powers.has('disco_ball') ? Math.min(1, (shift.style.comboMult - 1) / 0.6) : 0;
    this.party += (combo - this.party) * Math.min(1, dt * 4);
    this.styleGlow = Math.max(0, this.styleGlow - dt * 1.8);
    const siren = powers.getSlot('borrowed_siren')?.isActive ? Math.max(0, Math.sin(this.time * 15)) : 0;
    const height = vehicle.currPosition.y - this.host.groundAt(vehicle.currPosition.x, vehicle.currPosition.z);
    const near = Math.max(0, 1 - Math.max(0, height - 0.8) / 3);
    this.floor.update(dt, vehicle.footprint(), {
      neon: powers.getStacks('show_off'),
      brightness: near * (0.75 + 0.1 * Math.sin(this.time * 2.4) + this.styleGlow * 0.55),
      disco: this.party * near,
      siren,
    });
  }

  private sparkle(dt: number): void {
    const { powers, shift, vehicle, visual, fx } = this.host;
    const { velocity } = vehicle;

    const level = powers.getCounter('flint_tires');
    if (level > 0 && this.every('flint', 0.022, dt)) {
      for (const index of REAR_WHEELS) {
        const { contactPoint: p, grounded } = vehicle.wheels[index];
        if (!grounded) continue;
        const v = 0.35 + Math.random() * 0.4;
        fx.glow.spawn(
          p.x,
          p.y + 0.12,
          p.z,
          velocity.x * v + (Math.random() - 0.5) * 6,
          2 + Math.random() * 4,
          velocity.z * v + (Math.random() - 0.5) * 6,
          { life: 0.35 + Math.random() * 0.2, size: 0.4 + level * 0.1, color: 0xffffff, endColor: SPARKS[level], gravity: 13, stretch: 4 }
        );
      }
    }

    if (powers.has('drift_king') && vehicle.isDriftMode && vehicle.speed > 6 && this.every('embers', 0.035, dt)) {
      const { x, y, z } = vehicle.wheels[REAR_WHEELS[Math.random() < 0.5 ? 0 : 1]].contactPoint;
      fx.glow.spawn(x, y + 0.15, z, (Math.random() - 0.5) * 2, 1.6 + Math.random() * 2, (Math.random() - 0.5) * 2, {
        life: 0.5 + Math.random() * 0.3,
        size: 0.95,
        endSize: 0.15,
        color: 0xffc04d,
        endColor: 0xff2a00,
        drag: 1,
      });
    }

    if (powers.getSlot('nitro_tank')?.isActive && this.every('nitro', 0.03, dt)) {
      const p = visual.pointOnBody(Math.random() < 0.5 ? -0.65 : 0.65, 0.32, 3.2, this.at);
      fx.glow.spawn(p.x, p.y, p.z, velocity.x * 0.45, Math.random() * 1.5, velocity.z * 0.45, {
        life: 0.35,
        size: 0.6,
        color: 0xd6fbff,
        endColor: 0x2f6bff,
        stretch: 3,
      });
    }

    if (powers.getSlot('rocket_booster')?.isActive && this.every('rocket', 0.016, dt)) {
      // Several at a time, spread over the way the taxi makes in between
      for (let i = 0; i < 3; i++) {
        const p = visual.pointOnBody((Math.random() - 0.5) * 0.5, 1.25 + (Math.random() - 0.5) * 0.28, 3.5 + Math.random(), this.at);
        fx.glow.spawn(p.x, p.y, p.z, velocity.x * 0.35, (Math.random() - 0.5) * 3, velocity.z * 0.35, {
          life: 0.25 + Math.random() * 0.2,
          size: 0.7,
          endSize: 0.15,
          color: 0xffa040,
          endColor: 0xe03000,
          alpha: 0.75,
          stretch: 3,
        });
      }
    }

    if (powers.getCounter('ticking_bomb') > 0 && this.every('fuse', 0.05, dt)) {
      if (visual.partPosition('ticking_bomb', 'spark', this.at)) {
        const { x, y, z } = this.at;
        fx.glow.burst(x, y, z, 3, 2.6, { life: 0.35, size: 0.34, color: 0xfff3c4, endColor: 0xff6d00, gravity: 8, stretch: 3 }, 1.4);
        fx.glow.spawn(x, y, z, velocity.x, velocity.y, velocity.z, { life: 0.09, size: 0.7 + Math.random() * 0.5, color: 0xffc46b });
      }
    }

    if (powers.getSlot('borrowed_siren')?.isActive && this.every('siren', 0.21, dt)) {
      if (visual.partPosition('borrowed_siren', 'lamp', this.at)) {
        const { x, y, z } = this.at;
        fx.glow.spawn(x, y, z, velocity.x, velocity.y, velocity.z, { life: 0.17, size: 3.6, endSize: 2, color: 0x448aff, alpha: 0.9 });
      }
    }

    // Glints: on the ball while the party is on, on the crown before a triple, on the open crate
    if (this.party > 0.1 && this.every('disco', 0.12, dt)) this.glint('disco_ball', 'ball', 0.1, 0xffffff);
    if (powers.has('midas_meter') && shift.deliveries % 3 === 2 && this.every('midas', 0.14, dt)) {
      this.glint('midas_meter', 'crown', 0.16, 0xffd740);
    }
    if (powers.has('mystery_crate') && this.every('crate', 0.5, dt)) this.glint('mystery_crate', 'light', 0.08, 0x84ffff);

    const wrapped = powers.getCounter('wrap') > 0;
    if (this.wrapped && !wrapped) {
      const { x, y, z } = vehicle.currPosition;
      fx.glow.burst(x, y + 0.3, z, 34, 7, { life: 0.5, size: 0.75, endSize: 1.1, color: 0xe1f5fe, endColor: 0x81d4fa, drag: 3 }, 1.5);
    }
    this.wrapped = wrapped;

    if (powers.has('tesla_coil') && powers.getCounter('tesla_coil') > 3 && this.every('coil', 0.16, dt)) {
      if (visual.partPosition('tesla_coil', 'charge', this.at)) {
        const angle = Math.random() * Math.PI * 2;
        this.to.set(this.at.x + Math.cos(angle) * 0.7, this.at.y + (Math.random() - 0.3) * 0.5, this.at.z + Math.sin(angle) * 0.7);
        fx.lightning.strike(this.at, this.to, { color: 0x82b1ff, width: 0.1, wild: 0.2, life: 0.1 });
      }
    }
  }

  private glint(powerId: string, piece: string, spread: number, color: number): void {
    const { fx, vehicle, visual } = this.host;
    if (!visual.partPosition(powerId, piece, this.at)) return;
    const jitter = () => (Math.random() - 0.5) * 2 * spread;
    const { x, y, z } = this.at;
    const v = vehicle.velocity;
    fx.glow.spawn(x + jitter(), y + jitter(), z + jitter(), v.x, v.y + 0.4, v.z, { life: 0.45, size: 0.3, color, star: true });
  }

  private smoke(dt: number): void {
    const { powers, vehicle, visual, effects, sense } = this.host;
    const { velocity } = vehicle;

    const level = powers.getCounter('flint_tires');
    const rainbow = powers.has('rainbow_tires');
    const king = powers.has('drift_king');
    effects.driftSmoke = !(level || rainbow || king)
      ? null
      : () => {
          if (rainbow) return this.hue(this.time * 0.9 + Math.random() * 0.12);
          if (king) return Math.random() < 0.5 ? 0xffb27a : 0xff7a3d;
          return SPARKS[level];
        };

    if (powers.has('kopciuch_stove')) {
      const logs = powers.getCounter('kopciuch_stove');
      if (this.every('stove', logs > 0 ? 0.07 : 0.3, dt) && visual.partPosition('kopciuch_stove', 'fire', this.at)) {
        // The chimney stands behind the door of the stove
        const { x, y, z } = this.at;
        effects.puff(x, y + 0.5 * TOY_SCALE, z, velocity.x * 0.55, 1.3 + logs * 0.35, velocity.z * 0.55, {
          life: 0.8 + logs * 0.15,
          from: 0.4,
          to: 1.1 + logs * 0.4,
          color: logs > 0 ? 0x2c2826 : 0x77716b,
          rise: 0.5,
          opacity: 0.6 + logs * 0.09,
        });
      }
    }

    if (powers.has('coffee_thermos') && this.every('coffee', 0.45, dt)) {
      if (visual.partPosition('coffee_thermos', 'still', this.at)) {
        const { x, y, z } = this.at;
        effects.puff(x, y + 0.5 * TOY_SCALE, z, velocity.x * 0.85, 0.7, velocity.z * 0.85, { life: 0.7, from: 0.1, to: 0.45, color: 0xffffff, rise: 0.2 });
      }
    }

    if (powers.getSlot('deep_freeze')?.isActive && this.every('frost', 0.05, dt)) {
      if (visual.partPosition('deep_freeze', 'glow', this.at)) {
        const { x, y, z } = this.at;
        effects.puff(x, y + 0.1, z, velocity.x * 0.6 + (Math.random() - 0.5), 0.8, velocity.z * 0.6 + (Math.random() - 0.5), {
          life: 0.7,
          from: 0.25,
          to: 1.4,
          color: 0xd8f6ff,
          rise: -0.6,
        });
      }
    }

    if (powers.getSlot('rocket_booster')?.isActive && this.every('exhaust', 0.03, dt)) {
      const p = visual.pointOnBody((Math.random() - 0.5) * 0.35, 1.2, 4.7, this.at);
      effects.puff(p.x, p.y, p.z, velocity.x * 0.12, 0.6, velocity.z * 0.12, { life: 1.1, from: 0.7, to: 3.4, color: 0xf1ede6, rise: 0.3 });
    }

    const big = vehicle.isMonster;
    if (big && this.every('stacks', sense.throttle > 0.1 ? 0.06 : 0.2, dt)) {
      const p = visual.pointOnBody(Math.random() < 0.5 ? -0.87 : 0.87, 1.92, 1.8, this.at);
      effects.puff(p.x, p.y, p.z, velocity.x * 0.5, 2.6, velocity.z * 0.5, { life: 0.8, from: 0.25, to: 1.4, color: 0x2e2a28, rise: 0.4 });
    }
    // Back on its own wheels with a thud
    if (this.wasBig && !big) this.host.fx.dustRing(vehicle.currPosition.x, vehicle.currPosition.z, 5, 1.4);
    this.wasBig = big;
  }

  private readonly colour = new THREE.Color();

  private hue(h: number): number {
    return this.colour.setHSL(h % 1, 1, 0.68).getHex();
  }
}
