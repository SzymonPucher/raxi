import { Mock, describe, expect, it, vi } from 'vitest';
import { BALANCE } from '../src/core/config/balance';
import { Rng } from '../src/core/Rng';
import { changeNumber } from '../src/powers/numbers';
import { PowerManager } from '../src/powers/PowerManager';
import { PowerPicker, eligiblePowers, rarityWeights } from '../src/powers/PowerOdds';
import { Crash, PowerSense } from '../src/powers/PowerTypes';
import { defaultPowerRegistry } from '../src/powers/PowerRegistry';
import { StatSystem } from '../src/powers/StatSystem';
import { generateDraftOffer } from '../src/powers/Draft';
import { BANDIT_PRIZES, BANDIT_SPIN_SECONDS, rollBandit } from '../src/powers/powers/gear';
import { BOMB_FUSE } from '../src/powers/powers/cursed';
import { delivered, makeMockCtx } from './helpers/powerCtx';

/** A taxi that owns these powers; naming one twice gives two stacks. The game keeps the counters in the manager, and so does this. */
function taxiWith(ids: string[], sense: Partial<PowerSense> = {}) {
  const powers = new PowerManager(new StatSystem());
  const ctx = makeMockCtx({ sense });
  ctx.counter = (key) => powers.getCounter(key);
  ctx.setCounter = (key, value) => powers.setCounter(key, value);
  ctx.gain = (number, amount) => changeNumber(powers, number, amount);
  for (const id of ids) expect(powers.acquire(id, ctx).ok).toBe(true);
  /** Lets this many seconds pass in steps as long as the game's */
  const drive = (seconds: number, now: Partial<PowerSense> = {}) => {
    Object.assign(ctx.sense, now);
    for (let i = 0; i < Math.round(seconds * 60); i++) powers.tick(1 / 60, ctx, false);
  };
  const crash = (kind: Crash['kind'], speedKmh = 50) => {
    const relief = powers.softenCrash({ kind, speedKmh }, ctx);
    if (!relief.shrugOff) powers.dispatch('safety:collision', { kind: kind === 'landing' ? 'wall' : kind, impulse: 3000, penalty: 0.1 }, ctx);
    return relief;
  };
  const pickUp = (routeLength = 600) =>
    powers.dispatch('fare:pickup', { fareId: 'f1', passengerType: 'regular', destinationName: 'Rynek', routeLength, parTime: 40, timeBonus: 10 } as never, ctx);
  const dropOff = (changes: Parameters<typeof delivered>[0] = {}) => powers.dispatch('fare:delivered', delivered(changes), ctx);
  return { powers, ctx, stats: powers.stats, drive, crash, pickUp, dropOff };
}

const calls = (fn: unknown) => (fn as Mock).mock.calls;
const total = (fn: unknown): number => calls(fn).reduce((sum, [n]) => sum + n, 0);

describe('Common gear', () => {
  it('Barn Door Spoiler grips harder the faster the taxi goes', () => {
    const { stats, drive } = taxiWith(['barn_door_spoiler', 'barn_door_spoiler']);
    const normal = stats.getBase('car.grip');
    drive(0.1, { speedKmh: 30 });
    expect(stats.get('car.grip')).toBeCloseTo(normal);
    drive(0.1, { speedKmh: 150 });
    expect(stats.get('car.grip')).toBeCloseTo(normal * 1.3);
    expect(stats.get('car.steer')).toBeCloseTo(1.07 ** 2);
  });

  it('Piggy Bank pays interest on the wallet, but no more than $15 a stack', () => {
    const { ctx, dropOff } = taxiWith(['piggy_bank', 'piggy_bank'], { wallet: 100 });
    dropOff();
    expect(ctx.addCash).toHaveBeenLastCalledWith(10);
    ctx.sense.wallet = 5000;
    dropOff();
    expect(ctx.addCash).toHaveBeenLastCalledWith(30);
    ctx.sense.wallet = 0;
    dropOff();
    expect(ctx.addCash).toHaveBeenCalledTimes(2);
  });

  it('Duct Tape only tapes what is broken', () => {
    const { ctx, stats, dropOff } = taxiWith(['duct_tape', 'duct_tape']);
    dropOff();
    expect(ctx.repairCar).not.toHaveBeenCalled();
    ctx.sense.condition = 60;
    dropOff();
    expect(ctx.repairCar).toHaveBeenCalledWith(6);
    expect(stats.get('car.damageSlowdown')).toBe(0);
  });

  it('Rooftop Billboard pays by the metre', () => {
    const { ctx, drive } = taxiWith(['roof_billboard', 'roof_billboard']);
    drive(8.05, { speedKmh: 36 }); // 80 m
    expect(total(ctx.addCash)).toBe(2);
  });

  it('Coin Trail lays five more coins with every stack', () => {
    const { ctx, pickUp } = taxiWith(['coin_trail', 'coin_trail', 'coin_trail']);
    pickUp();
    expect(ctx.world.layCoins).toHaveBeenCalledWith(20);
  });

  it('Drag Chute opens only when braking at speed', () => {
    const { stats, drive } = taxiWith(['drag_chute']);
    drive(0.1, { speedKmh: 100 });
    expect(stats.get('car.brake')).toBe(1);
    drive(0.1, { braking: true });
    expect(stats.get('car.brake')).toBeCloseTo(1.9);
    drive(0.1, { speedKmh: 50 });
    expect(stats.get('car.brake')).toBe(1);
  });
});

describe('Gear that reacts to the driving', () => {
  it('Bubble Wrap takes a crash for each Wrap, but no landing', () => {
    const { ctx, crash } = taxiWith(['bubble_wrap']);
    ctx.gain('wrap', 1);
    expect(crash('landing').shrugOff).toBe(false);
    expect(crash('traffic')).toEqual({ damage: 0, penalty: 0, shrugOff: true });
    expect(ctx.repairCar).toHaveBeenCalledWith(2);
    expect(crash('traffic').damage).toBe(1);
    ctx.gain('wrap', 1);
    expect(crash('wall').shrugOff).toBe(true);
  });

  it('Dashcam Channel pays more for every 2 Nerve', () => {
    const { powers, ctx } = taxiWith(['dashcam']);
    for (const nerve of [0, 1, 2, 5, 10]) {
      powers.setCounter('nerve', nerve);
      powers.dispatch('style:nearMiss', { relSpeed: 20, distance: 0.8 } as never, ctx);
    }
    expect(calls(ctx.addCash).map(([n]) => n)).toEqual([1, 1, 2, 3, 6]);
  });

  it.each([
    [0.3, 5, 0],
    [1, 0, 0],
    [1, 5, 1],
    [1, 10, 2],
  ])('Flint Tires: a drift of %s s with %s Heat gives a boost of %s s', (held, heat, boost) => {
    const { powers, ctx, drive } = taxiWith(['flint_tires']);
    powers.setCounter('heat', heat);
    drive(held, { drifting: true });
    expect(ctx.surge).not.toHaveBeenCalled();
    drive(0.5, { drifting: false });
    expect(calls(ctx.surge)).toHaveLength(boost ? 1 : 0);
    // The Heat still moves a little on the way
    if (boost) expect(Math.abs(calls(ctx.surge)[0][0] - boost)).toBeLessThan(0.25);
  });

  it('Windsock slingshots after 1.2 s behind a car and then rests', () => {
    const { ctx, drive } = taxiWith(['windsock'], { speedKmh: 80 });
    vi.mocked(ctx.world.slipstreamGap).mockReturnValue(8);
    drive(1);
    expect(ctx.surge).not.toHaveBeenCalled();
    drive(0.3);
    expect(calls(ctx.surge)).toEqual([[1.5]]);
    drive(2.5);
    expect(ctx.surge).toHaveBeenCalledTimes(1);
  });

  it('Last Orders Bell rings below 20 s and stops when there is time again', () => {
    const { ctx, stats, drive } = taxiWith(['last_orders_bell'], { timeLeft: 30 });
    drive(0.1);
    expect(stats.get('score.cashMult')).toBe(1);
    drive(0.1, { timeLeft: 19 });
    expect(stats.get('score.cashMult')).toBeCloseTo(1.5);
    expect(stats.get('car.topSpeed')).toBeCloseTo(stats.getBase('car.topSpeed') * 1.2);
    expect(calls(ctx.playSound)).toEqual([['bell']]);
    drive(0.1, { timeLeft: 25 });
    expect(stats.get('score.cashMult')).toBe(1);
  });

  it('Storm Umbrella pays in any bad weather and undoes the slippery road', () => {
    const { stats, drive } = taxiWith(['storm_umbrella'], { event: 'rushHour' });
    drive(0.1);
    expect(stats.get('score.cashMult')).toBeCloseTo(1.6);
    expect(stats.get('car.grip')).toBeCloseTo(stats.getBase('car.grip'));
    drive(0.1, { event: 'rain' });
    expect(stats.get('car.grip') * BALANCE.rainGripMult).toBeCloseTo(stats.getBase('car.grip'));
    drive(0.1, { event: null });
    expect(stats.get('score.cashMult')).toBe(1);
  });

  it('Crash Test Dummy pays for wrecks, and more with a big pile of Scrap', () => {
    const { powers, ctx } = taxiWith(['crash_dummy']);
    for (const scrap of [1, 40, 80, 400]) {
      powers.setCounter('scrap', scrap);
      powers.dispatch('car:wrecked', {} as never, ctx);
    }
    expect(calls(ctx.addCash).map(([n]) => n)).toEqual([1, 2, 3, 4]);
  });

  it('Holiday Luggage only cares for long rides', () => {
    const { ctx, pickUp, dropOff } = taxiWith(['holiday_luggage']);
    pickUp(900);
    dropOff({ routeLength: 900 });
    expect(ctx.addTime).not.toHaveBeenCalled();
    pickUp(1500);
    dropOff({ routeLength: 1500, cash: 80 });
    expect(ctx.addTime).toHaveBeenCalledWith(5, 'Holiday Luggage');
    expect(calls(ctx.addCash)).toEqual([[40]]);
  });

  it('Five-Star Rating counts to ten, and a bad grade costs two stars', () => {
    const { powers, ctx, dropOff } = taxiWith(['five_star_rating']);
    for (let i = 0; i < 12; i++) dropOff({ grade: i % 2 ? 'S' : 'A' });
    expect(powers.dropoffFactor(ctx.sense, 0)).toBeCloseTo(1.8);
    dropOff({ grade: 'B' });
    expect(powers.dropoffFactor(ctx.sense, 0)).toBeCloseTo(1.64);
  });

  it('Wrong-Way License pays a dollar a second in the oncoming lane', () => {
    const { ctx, stats, drive } = taxiWith(['wrong_way_license']);
    drive(3.05, { oncoming: true });
    expect(total(ctx.addCash)).toBe(3);
    expect(stats.get('car.topSpeed')).toBeCloseTo(stats.getBase('car.topSpeed') * 1.15);
    drive(3, { oncoming: false });
    expect(total(ctx.addCash)).toBe(3);
  });

  it('Bison Horns need a run-up and a car', () => {
    const { ctx, crash } = taxiWith(['bison_horns']);
    expect(crash('traffic', 60).shrugOff).toBe(false);
    expect(crash('wall', 90).shrugOff).toBe(false);
    expect(ctx.world.ramThrough).not.toHaveBeenCalled();
    expect(crash('traffic', 75).shrugOff).toBe(true);
    expect(ctx.world.ramThrough).toHaveBeenCalledOnce();
  });

  it('Hamster Drive gives +2% speed for each Momentum', () => {
    const { stats, drive } = taxiWith(['hamster_drive']);
    const normal = stats.getBase('car.topSpeed');
    // Every Momentum also gives 1% by itself
    drive(5.05, { speedKmh: 90 });
    expect(stats.get('car.topSpeed')).toBeCloseTo(normal * 1.1 * 1.05);
    drive(30);
    expect(stats.get('car.topSpeed')).toBeCloseTo(normal * 1.2 * 1.1);
    drive(6, { speedKmh: 0 });
    expect(stats.get('car.topSpeed')).toBeCloseTo(normal);
  });

  it('Garden Gnome repairs what is broken and wraps the taxi up', () => {
    const { powers, ctx, drive } = taxiWith(['garden_gnome'], { condition: 50 });
    drive(10.05);
    expect(ctx.repairCar).toHaveBeenCalledTimes(4);
    drive(10.05, { condition: 100 });
    expect(ctx.repairCar).toHaveBeenCalledTimes(4);
    expect(powers.getCounter('wrap')).toBe(1);
  });

  it('Pinball Bumpers bounce off walls only, and leaning on one gives one Scrap', () => {
    const { powers, ctx, drive, crash } = taxiWith(['pinball_bumpers']);
    expect(crash('traffic').shrugOff).toBe(false);
    expect(ctx.bounceOff).not.toHaveBeenCalled();
    expect(crash('wall').shrugOff).toBe(true);
    expect(ctx.bounceOff).toHaveBeenCalledOnce();
    expect(powers.getCounter('scrap')).toBe(1);
    for (let i = 0; i < 8; i++) {
      drive(0.5);
      crash('wall');
    }
    expect(ctx.bounceOff).toHaveBeenCalledTimes(9);
    expect(powers.getCounter('scrap')).toBe(1);
    drive(2.1);
    crash('wall');
    expect(powers.getCounter('scrap')).toBe(2);
  });

  it('Spring Fist waits for a car and reloads for 6 s', () => {
    const { ctx, drive } = taxiWith(['spring_fist']);
    const punch = vi.mocked(ctx.world.punchCarAhead);
    drive(1);
    expect(ctx.addStyle).not.toHaveBeenCalled();
    punch.mockReturnValue(true);
    drive(5.9);
    expect(ctx.addStyle).toHaveBeenCalledTimes(1);
    drive(0.3);
    expect(ctx.addStyle).toHaveBeenCalledTimes(2);
  });

  it('Kopciuch Stove burns three things at once and then goes out', () => {
    const { powers, ctx, stats, drive } = taxiWith(['kopciuch_stove']);
    for (let i = 0; i < 5; i++) powers.dispatch('style:propSmash', { kind: 'bench' } as never, ctx);
    drive(0.1);
    expect(stats.get('car.accel')).toBeCloseTo(1.24);
    drive(6);
    expect(stats.get('car.accel')).toBe(1);
  });

  it('Fireworks Rack goes off for an S grade', () => {
    const { ctx, dropOff } = taxiWith(['fireworks_rack']);
    dropOff({ grade: 'A' });
    expect(ctx.world.fireworks).not.toHaveBeenCalled();
    dropOff({ grade: 'S' });
    expect(ctx.world.fireworks).toHaveBeenCalledOnce();
    expect(ctx.rechargeAbilities).toHaveBeenCalledOnce();
    expect(ctx.addTime).toHaveBeenCalledWith(6, 'Fireworks');
  });

  it('One-Armed Bandit pays what the reels show, once they stand still', () => {
    const { ctx, drive, dropOff } = taxiWith(['one_armed_bandit']);
    ctx.rng.next = () => 0.99;
    dropOff();
    drive(BANDIT_SPIN_SECONDS - 0.1);
    expect(ctx.addCash).not.toHaveBeenCalled();
    drive(0.2);
    expect(calls(ctx.addCash)).toEqual([[100]]);
    // Two passengers at one stop: both spins count
    ctx.rng.next = () => 0.2;
    dropOff();
    dropOff();
    drive(BANDIT_SPIN_SECONDS + 0.1);
    expect(total(ctx.addCash)).toBe(116);
  });

  it('One-Armed Bandit hits the jackpot about six times in a hundred', () => {
    const rng = new Rng(4);
    const spins = Array.from({ length: 5000 }, () => rollBandit(rng.next()));
    const share = (prize: number) => spins.filter((s) => s === prize).length / spins.length;
    expect(share(BANDIT_PRIZES.seven)).toBeCloseTo(0.06, 1);
    expect(share(BANDIT_PRIZES.lemon)).toBeCloseTo(0.14, 1);
  });
});

describe('Rare and legendary gear', () => {
  it('Moon Springs halve gravity in the air and soften every landing', () => {
    const { stats, crash } = taxiWith(['moon_springs']);
    expect(stats.get('car.airGravity')).toBeCloseTo(0.5);
    expect(crash('landing').shrugOff).toBe(true);
    expect(crash('wall').shrugOff).toBe(false);
  });

  it('Duck Squad grows to eight and loses one per crash', () => {
    const { powers, stats, drive, crash, dropOff } = taxiWith(['duck_squad']);
    expect(powers.getCounter('duck_squad')).toBe(1);
    for (let i = 0; i < 12; i++) dropOff();
    drive(0.1);
    expect(stats.get('score.cashMult')).toBeCloseTo(1.32);
    crash('traffic');
    expect(powers.getCounter('duck_squad')).toBe(7);
  });

  it("Newton's Cradle recharges the abilities about every third time", () => {
    const { powers, ctx } = taxiWith(['newtons_cradle']);
    for (let i = 0; i < 1000; i++) powers.dispatch('power:activated', { powerId: 'x', slot: 0, duration: 1 }, ctx);
    const times = calls(ctx.rechargeAbilities).length;
    expect(times).toBeGreaterThan(300);
    expect(times).toBeLessThan(400);
  });

  it('Tesla Coil keeps its charge until a car comes near', () => {
    const { ctx, drive } = taxiWith(['tesla_coil']);
    const zap = vi.mocked(ctx.world.zapNearestCar).mockReturnValue(false);
    drive(6);
    expect(calls(ctx.playSound)).toEqual([]);
    zap.mockReturnValue(true);
    drive(0.05);
    expect(calls(ctx.playSound)).toEqual([['zap']]);
    drive(3.9);
    expect(calls(ctx.playSound)).toEqual([['zap']]);
  });

  it('Mini Raxi earns 35% of the fare again', () => {
    const { ctx, dropOff } = taxiWith(['mini_raxi']);
    dropOff({ cash: 100 });
    expect(calls(ctx.addCash)).toEqual([[35]]);
  });

  it('Golden Ticket and Mystery Crate do their thing at once', () => {
    const { powers, ctx } = taxiWith(['golden_ticket', 'mystery_crate']);
    expect(powers.getCounter('golden_ticket')).toBe(3);
    expect(ctx.grantRandomPowers).toHaveBeenCalledWith(2);
    const offer = generateDraftOffer({ rng: new Rng(5), powerManager: powers, tier: 0, draftNumber: 4, onlyRare: true });
    expect(offer.cards).toHaveLength(3);
    for (const card of offer.cards) expect(['rare', 'legendary']).toContain(card.rarity);
  });
});

describe('Abilities', () => {
  it.each([
    ['yoink_magnet', 'yoinkCarAhead'],
    ['wormhole', 'wormhole'],
  ] as const)('%s stays ready when there is nothing to use it on', (id, action) => {
    const { powers, ctx } = taxiWith([id]);
    vi.mocked(ctx.world[action]).mockReturnValue(false);
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(false);
    expect(powers.getSlot(id)!.cooldownRemaining).toBe(0);
    vi.mocked(ctx.world[action]).mockReturnValue(true);
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(true);
    expect(powers.getSlot(id)!.cooldownRemaining).toBeGreaterThan(5);
  });

  it.each([
    ['borrowed_siren', 'setSiren', 6],
    ['rocket_booster', 'setRocket', 2.5],
    ['monster_raxi', 'setMonster', 8],
  ] as const)('%s switches itself off again', (id, action, seconds) => {
    const { powers, ctx, stats, drive } = taxiWith([id]);
    const accel = stats.get('car.accel');
    powers.tryActivateSlot(0, ctx);
    expect(ctx.world[action]).toHaveBeenLastCalledWith(true);
    drive(seconds - 0.2);
    expect(ctx.world[action]).toHaveBeenLastCalledWith(true);
    drive(0.4);
    expect(ctx.world[action]).toHaveBeenLastCalledWith(false);
    expect(stats.get('car.accel')).toBe(accel);
  });

  it('Snooze Button stops the clock for 5 s', () => {
    const { powers, ctx, drive } = taxiWith(['snooze_button']);
    powers.tryActivateSlot(0, ctx);
    expect(ctx.setClockStopped).toHaveBeenLastCalledWith(true);
    drive(5.1);
    expect(ctx.setClockStopped).toHaveBeenLastCalledWith(false);
  });

  it('nothing hurts on a rocket, and a monster only fears walls', () => {
    const { powers, ctx, crash, drive } = taxiWith(['rocket_booster', 'monster_raxi']);
    expect(crash('wall').shrugOff).toBe(false);
    powers.tryActivateSlot(0, ctx);
    expect(crash('wall').shrugOff).toBe(true);
    drive(3);
    powers.tryActivateSlot(1, ctx);
    expect(crash('traffic').shrugOff).toBe(true);
    expect(crash('wall').shrugOff).toBe(false);
  });

  it('an ability that is swapped out while it runs ends properly and leaves nothing behind', () => {
    const { powers, ctx, stats, drive } = taxiWith(['rocket_booster', 'monster_raxi']);
    powers.tryActivateSlot(1, ctx);
    drive(0.1);
    expect(stats.get('car.accel')).toBeGreaterThan(1);
    powers.acquire('deep_freeze', ctx, 1);
    expect(ctx.world.setMonster).toHaveBeenLastCalledWith(false);
    drive(0.1);
    expect(stats.get('car.accel')).toBe(1);
    expect(powers.has('monster_raxi')).toBe(false);

    powers.tryActivateSlot(0, ctx);
    powers.acquire('barrel_roll', ctx, 0);
    expect(ctx.world.setRocket).toHaveBeenLastCalledWith(false);
    expect(powers.has('rocket_booster')).toBe(false);
  });
});

describe("Devil's Deals", () => {
  it('Loan Shark lends $250 and bites until the garage gets rid of it', () => {
    const { powers, ctx, dropOff } = taxiWith(['loan_shark']);
    expect(ctx.lendCash).toHaveBeenCalledWith(250);
    dropOff({ cash: 60 });
    expect(calls(ctx.takeCash)).toEqual([[12]]);
    powers.cleanseCurse('loan_shark');
    dropOff({ cash: 60 });
    expect(ctx.takeCash).toHaveBeenCalledTimes(1);
  });

  it('Fake Mustache is fined once per police car', () => {
    const { ctx, drive } = taxiWith(['fake_mustache'], { speedKmh: 90 });
    drive(1);
    expect(ctx.takeCash).not.toHaveBeenCalled();
    vi.mocked(ctx.world.policeNearby).mockReturnValue(true);
    drive(4.9);
    expect(calls(ctx.takeCash)).toEqual([[12]]);
    drive(10, { speedKmh: 60 });
    expect(ctx.takeCash).toHaveBeenCalledTimes(1);
  });

  it('Ticking Bomb goes off once per ride that takes too long', () => {
    const { powers, ctx, drive } = taxiWith(['ticking_bomb'], { fares: 1, parUsed: 1 });
    drive(1);
    expect(powers.getCounter('ticking_bomb')).toBe(80);
    expect(ctx.world.bombBlast).not.toHaveBeenCalled();
    drive(1, { parUsed: BOMB_FUSE + 0.01 });
    expect(ctx.world.bombBlast).toHaveBeenCalledTimes(1);
    expect(calls(ctx.damageCar)).toEqual([[15]]);
    drive(1, { fares: 0, parUsed: 0 });
    drive(1, { fares: 1, parUsed: 2 });
    expect(ctx.world.bombBlast).toHaveBeenCalledTimes(2);
  });

  it('Ticking Bomb is harmless once it is cleansed, however short the fuse was', () => {
    const { powers, ctx, drive, stats } = taxiWith(['ticking_bomb'], { fares: 1, parUsed: 1.2 });
    drive(0.1);
    expect(powers.getCounter('ticking_bomb')).toBe(96);
    powers.cleanseCurse('ticking_bomb');
    expect(powers.getCounter('ticking_bomb')).toBe(0);
    drive(1, { parUsed: 3 });
    expect(ctx.world.bombBlast).not.toHaveBeenCalled();
    expect(stats.get('score.cashMult')).toBeCloseTo(1.6);
  });

  it('every curse says what it costs, and every other power has none', () => {
    for (const power of defaultPowerRegistry.all()) {
      expect(Boolean(power.curse), power.id).toBe(power.rarity === 'cursed');
      if (power.curse) expect(power.curse.description).toMatch(/^CURSE: /);
    }
  });
});

describe('The odds in the whole pool', () => {
  const draw = (powers: PowerManager, tier: number, rounds = 4000) => {
    const rng = new Rng(11);
    const pool = eligiblePowers(defaultPowerRegistry, powers, tier);
    const seen = new Map<string, number>();
    for (let i = 0; i < rounds; i++) {
      const { id } = new PowerPicker(rng, powers, tier).pick(pool)!;
      seen.set(id, (seen.get(id) ?? 0) + 1);
    }
    return { pool, seen, rounds };
  };

  it('keeps the shares of the rarities, however many powers each one has', () => {
    const { pool, seen, rounds } = draw(new PowerManager(new StatSystem()), 0);
    const weights = rarityWeights(0);
    const sum = Object.values(weights).reduce((a, b) => a + b, 0);
    for (const rarity of ['common', 'uncommon', 'rare', 'legendary'] as const) {
      const drawn = pool.filter((p) => p.rarity === rarity).reduce((n, p) => n + (seen.get(p.id) ?? 0), 0);
      expect(drawn / rounds).toBeCloseTo(weights[rarity] / sum, 1);
    }
  });

  it('reaches every power that is unlocked, and no other', () => {
    const { pool, seen } = draw(new PowerManager(new StatSystem()), 3, 9000);
    for (const power of pool) expect(seen.get(power.id), power.id).toBeGreaterThan(0);
    expect(pool.every((p) => p.rarity !== 'cursed')).toBe(true);
    const early = eligiblePowers(defaultPowerRegistry, new PowerManager(new StatSystem()), 0);
    expect(early.some((p) => p.id === 'storm_umbrella')).toBe(false);
  });

  it('stops offering a power that is maxed out', () => {
    const powers = new PowerManager(new StatSystem());
    for (let i = 0; i < 3; i++) powers.acquire('tip_jar');
    expect(draw(powers, 0).seen.has('tip_jar')).toBe(false);
  });
});
