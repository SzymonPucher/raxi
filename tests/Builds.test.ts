import { describe, expect, it } from 'vitest';
import { BALANCE } from '../src/core/config/balance';
import { Rng } from '../src/core/Rng';
import { CornerWatch } from '../src/gameplay/CornerWatch';
import { draftProgress } from '../src/gameplay/Shift';
import {
  BUILDS,
  BUILDS_IN_TOWN,
  BuildId,
  MAIN_BUILDS,
  PAIRS,
  SIDE_BUILDS,
  goesWith,
  pairsWith,
  pickTown,
  strongestBuild,
} from '../src/powers/builds';
import { generateDraftOffer } from '../src/powers/Draft';
import { NUMBERS, changeNumber, numberMax, numberShows, tickNumbers } from '../src/powers/numbers';
import { PowerManager } from '../src/powers/PowerManager';
import { defaultPowerRegistry } from '../src/powers/PowerRegistry';
import { IDLE_SENSE, PowerSense } from '../src/powers/PowerTypes';
import { StatSystem } from '../src/powers/StatSystem';
import { highlightWords } from '../src/ui/screens/PowerCard';
import { makeMockCtx } from './helpers/powerCtx';

const ALL = defaultPowerRegistry.all();

function taxiWith(ids: string[]) {
  const powers = new PowerManager(new StatSystem());
  const ctx = makeMockCtx();
  ctx.counter = (key) => powers.getCounter(key);
  ctx.setCounter = (key, value) => powers.setCounter(key, value);
  ctx.gain = (number, amount) => changeNumber(powers, number, amount);
  for (const id of ids) expect(powers.acquire(id, ctx).ok, id).toBe(true);
  const drive = (seconds: number, now: Partial<PowerSense>) => {
    for (let i = 0; i < Math.round(seconds * 60); i++) tickNumbers(powers, { ...IDLE_SENSE, ...now }, 1 / 60);
  };
  return { powers, ctx, drive };
}

describe('The families of powers', () => {
  it('has at least eight powers and a way in for every main build', () => {
    for (const id of MAIN_BUILDS) {
      const powers = ALL.filter((p) => p.builds?.includes(id));
      expect(powers.length, id).toBeGreaterThanOrEqual(8);
      expect(powers.some((p) => p.starter), id).toBe(true);
      for (const role of ['fuel', 'payoff'] as const) expect(powers.some((p) => p.role === role), `${id} ${role}`).toBe(true);
    }
  });

  it('only names builds, powers and numbers that exist', () => {
    const numbers = NUMBERS.map((n) => n.id);
    for (const p of ALL) {
      for (const b of p.builds ?? []) expect(BUILDS[b], p.id).toBeDefined();
      for (const n of p.keywords ?? []) expect(numbers, p.id).toContain(n);
    }
    for (const pair of PAIRS) for (const id of pair.powers) expect(defaultPowerRegistry.get(id), pair.name).toBeDefined();
  });

  it('completes a pair with its last power only', () => {
    expect(pairsWith('hot_rims', (id) => id === 'drift_king').map((p) => p.name)).toEqual(['Eternal Flame']);
    expect(pairsWith('hydraulics', (id) => id === 'moon_springs')).toEqual([]);
  });

  it('calls three powers of a kind a build, and prefers a main one', () => {
    expect(strongestBuild(taxiWith(['bison_horns', 'crash_dummy']).powers.getOwnedList())).toBeNull();
    expect(strongestBuild(taxiWith(['bison_horns', 'crash_dummy', 'scrap_dealer']).powers.getOwnedList())).toBe('wreck');
  });

  it('says what a card goes with, and nothing when it goes with nothing', () => {
    const { powers } = taxiWith(['bison_horns']);
    expect(goesWith(defaultPowerRegistry.get('scrap_dealer')!, powers.getOwnedList())?.id).toBe('bison_horns');
    expect(goesWith(defaultPowerRegistry.get('burnt_rubber')!, powers.getOwnedList())).toBeNull();
  });

  it('colours the words of a build once, and leaves other words alone', () => {
    const text = highlightWords(defaultPowerRegistry.get('burnt_rubber')!);
    expect(text).toContain(`<b style="color:${BUILDS.sideways.color}">Heat</b>`);
    for (const p of ALL) expect(highlightWords(p).replace(/<[^>]*>/g, ''), p.id).toBe(p.description);
  });
});

describe('The numbers', () => {
  it('stay at zero until a power names them, except Scrap', () => {
    const { powers, drive } = taxiWith(['tip_jar']);
    drive(5, { drifting: true, speedKmh: 120 });
    expect(powers.getCounter('heat')).toBe(0);
    expect(powers.getCounter('momentum')).toBe(0);
    changeNumber(powers, 'scrap', 3);
    expect(powers.getCounter('scrap')).toBe(3);
    expect(numberShows(powers, 'scrap')).toBe(false);
  });

  it('Heat rises in a drift, cools afterwards, and stays with Hot Rims and a passenger', () => {
    const { powers, ctx, drive } = taxiWith(['burnt_rubber']);
    drive(20, { drifting: true });
    expect(powers.getCounter('heat')).toBe(10);
    drive(8, {});
    expect(powers.getCounter('heat')).toBeCloseTo(8, 1);
    powers.acquire('hot_rims', ctx);
    drive(8, { fares: 1 });
    expect(powers.getCounter('heat')).toBeCloseTo(8, 1);
    expect(numberMax(powers, 'heat')).toBe(15);
  });

  it('Momentum gives speed, and fades only when the taxi is slow', () => {
    const { powers, drive } = taxiWith(['hamster_drive']);
    drive(20, { speedKmh: 90 });
    expect(powers.getCounter('momentum')).toBe(10);
    drive(5, { speedKmh: 60 });
    expect(powers.getCounter('momentum')).toBe(10);
    drive(2, { speedKmh: 20 });
    expect(powers.getCounter('momentum')).toBeCloseTo(6, 1);
  });

  it('a crash clears Nerve, or half of it with Nerves of Steel', () => {
    for (const [ids, left] of [[['dashcam'], 0], [['nerves_of_steel'], 5]] as Array<[string[], number]>) {
      const { powers } = taxiWith(ids);
      changeNumber(powers, 'nerve', 10);
      powers.onCrash();
      expect(powers.getCounter('nerve')).toBe(left);
    }
  });

  it('Wrap goes at the drop-off unless Packing Peanuts keep it', () => {
    for (const [ids, left] of [[['bubble_wrap'], 0], [['bubble_wrap', 'packing_peanuts'], 4]] as Array<[string[], number]>) {
      const { powers } = taxiWith(ids);
      changeNumber(powers, 'wrap', 4);
      powers.onDropoff();
      expect(powers.getCounter('wrap')).toBe(left);
    }
  });

  it('payoffs multiply each other on the fare', () => {
    const { powers } = taxiWith(['scrap_dealer', 'nerves_of_steel', 'danger_money']);
    changeNumber(powers, 'scrap', 50);
    changeNumber(powers, 'nerve', 10);
    expect(powers.dropoffFactor(IDLE_SENSE, 0)).toBeCloseTo(1.5 * 1.1 * 1.5);
  });

  it('one power gives no more than 30 s between two drop-offs', () => {
    const { powers } = taxiWith([]);
    expect(powers.rationTime('egg_timer', 25)).toBe(25);
    expect(powers.rationTime('egg_timer', 25)).toBe(5);
    expect(powers.rationTime('spare_parts', 25)).toBe(25);
    powers.onDropoff();
    expect(powers.rationTime('egg_timer', 25)).toBe(25);
  });
});

describe('Abilities', () => {
  it('a third one needs the Glovebox', () => {
    const { powers, ctx } = taxiWith(['shockwave', 'nitro_tank']);
    expect(powers.activeSlots).toHaveLength(2);
    powers.acquire('glovebox', ctx);
    powers.acquire('bowling_ball', ctx);
    expect(powers.activeSlots.map((s) => s?.def.id)).toEqual(['shockwave', 'nitro_tank', 'bowling_ball']);
  });

  it('the Echo Chamber sets off what happens at once a second time', () => {
    const { powers, ctx } = taxiWith(['bowling_ball', 'echo_chamber']);
    powers.tryActivateSlot(0, ctx);
    for (let i = 0; i < 120; i++) powers.tick(1 / 60, ctx, false);
    expect(ctx.world.bowl).toHaveBeenCalledTimes(2);
  });

  it('the Spare Battery holds a second use', () => {
    const { powers, ctx } = taxiWith(['bowling_ball', 'spare_battery']);
    for (let i = 0; i < 60 * 90; i++) powers.tick(1 / 60, ctx, false);
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(true);
    const rest = () => {
      for (let i = 0; i < 60; i++) powers.tick(1 / 60, ctx, false);
    };
    rest();
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(true);
    rest();
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(false);
  });
});

describe('The draft', () => {
  const draft = (seed: number, powers: PowerManager, draftNumber: number, town = pickTown(new Rng(seed)), tier = 1) => ({
    town,
    cards: generateDraftOffer({ rng: new Rng(seed), powerManager: powers, tier, draftNumber, town }).cards,
  });

  it('deals five main builds and a side one per shift', () => {
    const town = pickTown(new Rng(4));
    expect(town.filter((b) => MAIN_BUILDS.includes(b))).toHaveLength(BUILDS_IN_TOWN);
    expect(town.filter((b) => SIDE_BUILDS.includes(b))).toHaveLength(1);
  });

  it('starts with cards of three different builds', () => {
    for (let seed = 1; seed <= 60; seed++) {
      const { cards, town } = draft(seed, taxiWith([]).powers, 1, undefined, 0);
      expect(cards).toHaveLength(3);
      const picks = cards.map((c) => (c.builds ?? []).filter((b) => town.includes(b)));
      expect(cards.every((c) => c.starter)).toBe(true);
      const distinct = (i: number, used: BuildId[]): boolean =>
        i === picks.length || picks[i].some((b) => !used.includes(b) && distinct(i + 1, [...used, b]));
      expect(distinct(0, []), cards.map((c) => c.id).join()).toBe(true);
    }
  });

  it('always has a card that works for the build on the taxi, and never one from out of town', () => {
    for (let seed = 1; seed <= 100; seed++) {
      const { powers } = taxiWith(['bison_horns', 'crash_dummy']);
      const town: BuildId[] = ['wreck', 'air', 'shave', 'flat', 'gloves', 'last'];
      const { cards } = draft(seed, powers, 3, town);
      expect(cards.some((c) => c.builds?.includes('wreck') && c.role !== 'tool')).toBe(true);
      for (const c of cards) expect(!c.builds || c.builds.some((b) => town.includes(b)), c.id).toBe(true);
    }
  });

  it('comes after rides 1, 3, 5, 7 and 9, and then after every third', () => {
    const after: number[] = [];
    for (let rides = 1; rides <= 18; rides++) if (draftProgress(rides).done === 0) after.push(rides);
    expect(after).toEqual([1, 3, 5, 7, 9, 12, 15, 18]);
  });
});

describe('Fast corners', () => {
  /** Drives a bend at this speed with this sideways pull. Returns what the watch reported. */
  const bend = (kmh: number, pull: number, seconds: number) => {
    const watch = new CornerWatch();
    const speed = kmh / 3.6;
    const found: number[] = [];
    let angle = 0;
    for (let t = 0; t < seconds; t += 1 / 60) {
      angle += (pull / speed) * (1 / 60);
      const hit = watch.tick(1 / 60, speed * Math.cos(angle), speed * Math.sin(angle), true);
      if (hit !== null) found.push(hit);
    }
    return found;
  };

  it('count once when they are fast, tight and long enough', () => {
    const [kmh, ...more] = bend(180, BALANCE.cornerMinAccel + 1, 3);
    expect(kmh).toBeCloseTo(180, 0);
    expect(more).toEqual([]);
  });

  it('do not count at town speed, on a gentle bend or for a twitch', () => {
    expect(bend(90, 15, 3)).toEqual([]);
    expect(bend(200, 8, 3)).toEqual([]);
    expect(bend(200, 15, 0.3)).toEqual([]);
  });
});

describe('Steering at speed', () => {
  it('gets help only from powers the player has picked', () => {
    const { powers, drive } = taxiWith(['hamster_drive', 'tailwind', 'fotoradar', 'sound_barrier']);
    drive(20, { speedKmh: 250 });
    expect(powers.stats.get('car.steer')).toBe(powers.stats.getBase('car.steer'));
    expect(powers.stats.get('car.grip')).toBe(powers.stats.getBase('car.grip'));
  });
});
