import { describe, expect, it } from 'vitest';
import { Rng } from '../src/core/Rng';
import { createActiveFare, isFareRunningOut } from '../src/gameplay/Fare';
import { PASSENGER_TYPES } from '../src/gameplay/Passenger';
import { Shift } from '../src/gameplay/Shift';
import { PowerManager } from '../src/powers/PowerManager';
import { StatSystem } from '../src/powers/StatSystem';
import { restoreProgress, restoreScalars, saveProgress, scalarsOf } from '../src/save/ShiftSave';
import { Shop } from '../src/shop/Shop';

/** As it comes back from the browser's storage */
const stored = <T>(value: T): T => JSON.parse(JSON.stringify(value)) as T;

const fare = () =>
  createActiveFare({
    id: 'p7',
    passenger: PASSENGER_TYPES.grandma,
    destinationName: 'Rynek',
    destinationX: 10,
    destinationY: 0,
    destinationZ: -20,
    tripCategory: 'medium',
    routeLength: 600,
    tier: 1,
    patienceStatMult: 1,
  });

describe('Saved shift', () => {
  it('brings back the clock, the money, the car and the ride', () => {
    const shift = new Shift();
    shift.reset(4242);
    shift.firstPickupMade = true;
    shift.wallet.earn(500);
    shift.wallet.spend(120);
    shift.condition.setCondition(63);
    shift.timer.add(12.5);
    shift.timer.tick(3);
    shift.style.addEvent('air', 10, 1, 'AIR');
    for (let i = 0; i < 7; i++) shift.onDeliveryCompleted('A', 10, false);
    shift.difficulty.activeEvent = { kind: 'roadWorks', remaining: 9, duration: 30, blockedEdgeIds: ['e1'] };
    shift.activeFares = [{ ...fare(), elapsed: 14, accidents: 2 }];

    const again = new Shift();
    again.reset(4242);
    restoreProgress(again, stored(saveProgress(shift)));

    expect(again).toEqual(shift);
    expect(again.activeFares[0].passenger).toBe(PASSENGER_TYPES.grandma);
  });

  it('goes on with the same random numbers', () => {
    const rng = new Rng(99);
    for (let i = 0; i < 1000; i++) rng.next();
    const again = new Rng(99);
    restoreScalars(again, stored(scalarsOf(rng)));
    expect([again.next(), again.fork('draft').next()]).toEqual([rng.next(), rng.fork('draft').next()]);
  });

  it('leaves out what it does not know or what has the wrong type', () => {
    const target = { a: 1, b: 'x' };
    restoreScalars(target, { a: 'two', b: 'y', c: 3 });
    expect(target).toEqual({ a: 1, b: 'y' });
  });

  it('brings back powers without picking them again', () => {
    const powers = new PowerManager(new StatSystem());
    for (const id of ['turbocharger', 'turbocharger', 'glovebox', 'nitro_tank', 'hydraulics', 'devils_tail', 'duck_squad']) {
      expect(powers.acquire(id).ok, id).toBe(true);
    }
    powers.setCounter('duck_squad', 4);
    const slot = powers.getSlot('nitro_tank')!;
    Object.assign(slot, { isActive: true, activeRemaining: 2, cooldownRemaining: 11 });

    const again = new PowerManager(new StatSystem());
    const save = stored(powers.save());
    save.owned.push({ id: 'gone_since', stacks: 1, cleansed: false });
    again.restore(save);

    expect(again.getOwnedList()).toEqual(powers.getOwnedList());
    expect(again.stats.get('car.topSpeed')).toBe(powers.stats.get('car.topSpeed'));
    expect(again.stats.get('car.topSpeed')).toBeGreaterThan(new StatSystem().get('car.topSpeed'));
    expect(again.getCounter('duck_squad')).toBe(4);
    expect(again.activeSlots.map((s) => s?.powerId)).toEqual(['nitro_tank', 'hydraulics', undefined]);
    // An ability that was at work has ended, and still has to reload
    expect(again.getSlot('nitro_tank')).toMatchObject({ isActive: false, cooldownRemaining: 11 });
  });

  it('brings back the shelves of the garage', () => {
    const powerManager = new PowerManager(new StatSystem());
    const visit = { runSeed: 5, deliveryCount: 3, tier: 1, powerManager };
    const shop = new Shop();
    shop.getStock(visit).offers[0].purchased = true;
    const again = new Shop();
    again.restore(stored(shop.save()));
    expect(again.getStock(visit)).toEqual(shop.getStock(visit));
    expect(again.getStock(visit).offers[0].purchased).toBe(true);
  });
});

describe('A passenger who runs out of patience', () => {
  it('warns during the last 20 seconds', () => {
    const ride = fare();
    ride.elapsed = ride.patienceMax - 21;
    expect(isFareRunningOut(ride)).toBe(false);
    ride.elapsed += 2;
    expect(isFareRunningOut(ride)).toBe(true);
  });
});
