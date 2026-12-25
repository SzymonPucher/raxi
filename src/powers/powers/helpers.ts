import { PowerCtx } from '../PowerTypes';
import { StatMod } from '../StatSystem';

export const CASH_GREEN = '#69f0ae';

/** Counts a power's timer down and returns true on the step it runs out. */
export function countDown(ctx: PowerCtx, key: string, dt: number): boolean {
  const left = ctx.counter(key);
  if (left <= 0) return false;
  ctx.setCounter(key, Math.max(0, left - dt));
  return left - dt <= 0;
}

/** Adds up `amount` and returns how many times the sum has passed `every`. */
export function meter(ctx: PowerCtx, key: string, amount: number, every: number): number {
  const total = ctx.counter(key) + amount;
  const times = Math.floor(total / every);
  ctx.setCounter(key, total - times * every);
  return times;
}

/** More top speed and acceleration by the same share. */
export function faster(share: number): StatMod[] {
  return [
    { stat: 'car.topSpeed', mul: share },
    { stat: 'car.accel', mul: share },
  ];
}
