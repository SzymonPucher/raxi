import { Mock, describe, expect, it } from 'vitest';
import { PowerManager } from '../src/powers/PowerManager';
import { IDLE_SENSE, PowerSense } from '../src/powers/PowerTypes';
import { StatSystem } from '../src/powers/StatSystem';
import { makeMockCtx } from './helpers/powerCtx';

const DT = 1 / 60;
const paid = (fn: unknown): number => (fn as Mock).mock.calls.reduce((sum, [dollars]) => sum + dollars, 0);

function taxiWith(...ids: string[]) {
  const powers = new PowerManager(new StatSystem());
  const ctx = makeMockCtx();
  ctx.counter = (key) => powers.getCounter(key);
  ctx.setCounter = (key, value) => powers.setCounter(key, value);
  for (const id of ids) expect(powers.acquire(id, ctx).ok, id).toBe(true);
  const wait = (seconds: number, now: Partial<PowerSense>) => {
    Object.assign(ctx.sense, IDLE_SENSE, now);
    for (let i = 0; i < Math.round(seconds / DT); i++) powers.tick(DT, ctx);
  };
  return { powers, ctx, wait };
}

describe('Powers for a wanted taxi', () => {
  it('Police Scanner, Uncle in Uniform and Fake Plates make the police kinder, never blind', () => {
    const { powers } = taxiWith('police_scanner', 'police_scanner', 'uncle_in_uniform', 'uncle_in_uniform', 'fake_plates');
    expect(powers.stats.get('police.notice')).toBeCloseTo(0.75 ** 2);
    expect(powers.stats.get('police.fine')).toBeCloseTo(0.7 ** 2);
    expect(powers.stats.get('police.patience')).toBeCloseTo(0.7);
  });

  it('Getaway Driver is faster while the police are after the taxi, and paid for getting away', () => {
    const { powers, ctx, wait } = taxiWith('getaway_driver');
    const speed = () => powers.stats.get('car.topSpeed');
    const usual = speed();
    wait(0.1, { wanted: true, hunted: true });
    expect(speed() / usual).toBeCloseTo(1.15);
    wait(0.1, { wanted: true });
    expect(speed() / usual, 'while they search').toBeCloseTo(1.15);
    powers.dispatch('police:escaped', { seconds: 30 }, ctx);
    expect(paid(ctx.addCash)).toBe(40);
    wait(0.1, {});
    expect(speed()).toBe(usual);
  });

  it('Wanted Poster makes a delivery worth more while the police are after the taxi', () => {
    const { powers, wait } = taxiWith('wanted_poster');
    expect(powers.dropoffFactor(IDLE_SENSE, 0)).toBe(1);
    expect(powers.dropoffFactor({ ...IDLE_SENSE, wanted: true }, 0)).toBeCloseTo(1.4);
    // The badge on its icon
    wait(0.1, { wanted: true });
    expect(powers.getCounter('wanted_poster')).toBe(1);
    wait(0.1, {});
    expect(powers.getCounter('wanted_poster')).toBe(0);
  });

  it('Breaking News pays by the second while they see the taxi', () => {
    const { powers, ctx, wait } = taxiWith('breaking_news');
    wait(10, { wanted: true, hunted: true });
    expect(paid(ctx.addCash)).toBeGreaterThanOrEqual(29);
    expect(paid(ctx.addCash)).toBeLessThanOrEqual(30);
    expect(powers.getCounter('breaking_news')).toBe(paid(ctx.addCash));
    wait(10, { wanted: true, hunted: false });
    expect(paid(ctx.addCash)).toBeLessThanOrEqual(30);
    powers.dispatch('police:escaped', { seconds: 30 }, ctx);
    expect(powers.getCounter('breaking_news')).toBe(0);
  });

  it('nobody earns anything on a break', () => {
    const { powers, ctx, wait } = taxiWith('breaking_news', 'getaway_driver');
    wait(10, { wanted: true, hunted: true, onBreak: true });
    powers.dispatch('police:escaped', { seconds: 30 }, ctx);
    expect(ctx.addCash).not.toHaveBeenCalled();
  });

  it('the smoke stops by itself after 3 s, and at once when the police have stopped the taxi', () => {
    const { powers, ctx, wait } = taxiWith('smoke_screen');
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(true);
    wait(2.9, {});
    expect(ctx.world.setSmoke).toHaveBeenLastCalledWith(true);
    wait(0.2, {});
    expect(ctx.world.setSmoke).toHaveBeenLastCalledWith(false);
    wait(16, {});
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(true);
    powers.stopAbilities(ctx);
    expect(ctx.world.setSmoke).toHaveBeenLastCalledWith(false);
  });

  it('a box of doughnuts is not used up when nobody is hungry', () => {
    const { powers, ctx } = taxiWith('doughnut_box');
    (ctx.world.throwDoughnuts as Mock).mockReturnValueOnce(false);
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(false);
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(true);
    expect(powers.tryActivateSlot(0, ctx).activated).toBe(false);
  });
});
