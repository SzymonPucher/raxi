import { vi } from 'vitest';
import { GameEvents } from '../../src/core/EventBus';
import { Rng } from '../../src/core/Rng';
import { IDLE_SENSE, PowerCtx, PowerSense, PowerWorldActions } from '../../src/powers/PowerTypes';

type Writable<T> = { -readonly [K in keyof T]: T[K] };

/** A context whose calls can be checked. Counters and `sense` are real, so powers can keep state. */
export function makeMockCtx(options: { seed?: number; sense?: Partial<PowerSense> } = {}): Writable<PowerCtx> {
  const counters = new Map<string, number>();
  const world: PowerWorldActions = {
    slipstreamGap: vi.fn(() => null),
    layCoins: vi.fn(),
    layGates: vi.fn(),
    dropRamp: vi.fn(),
    bowl: vi.fn(),
    yoinkCarAhead: vi.fn(() => true),
    freezeTraffic: vi.fn(() => 5),
    setSiren: vi.fn(),
    setSmoke: vi.fn(),
    spillOil: vi.fn(),
    throwDoughnuts: vi.fn(() => true),
    zapNearestCar: vi.fn(() => true),
    punchCarAhead: vi.fn(() => false),
    ramThrough: vi.fn(),
    wormhole: vi.fn(() => true),
    setMonster: vi.fn(),
    setRocket: vi.fn(),
    barrelRoll: vi.fn(),
    fireworks: vi.fn(),
    bombBlast: vi.fn(),
    wreckAround: vi.fn(() => 2),
    wreckCar: vi.fn(),
  };
  return {
    addTime: vi.fn((seconds: number) => seconds),
    subtractTime: vi.fn(),
    addCash: vi.fn(),
    lendCash: vi.fn(),
    takeCash: vi.fn((amount: number) => Math.round(amount)),
    repairCar: vi.fn(),
    damageCar: vi.fn(),
    addStyle: vi.fn(),
    addStyleRating: vi.fn(),
    activateStuntBoost: vi.fn(),
    showPopup: vi.fn(),
    pushTrafficAround: vi.fn(() => 3),
    setGhost: vi.fn(),
    setWorldPace: vi.fn(),
    slowWorld: vi.fn(),
    gain: vi.fn((number: string, amount: number) => void counters.set(number, (counters.get(number) ?? 0) + amount)),
    addCappedTime: vi.fn((_power: string, seconds: number) => seconds),
    curses: 0,
    curseBite: 1,
    setNitroActive: vi.fn(),
    playNitroGrunt: vi.fn(),
    hopCar: vi.fn(),
    surge: vi.fn(),
    bounceOff: vi.fn(),
    setClockStopped: vi.fn(),
    reduceActiveCooldowns: vi.fn(),
    rechargeAbilities: vi.fn(),
    addDraftRerolls: vi.fn(),
    grantRandomPowers: vi.fn(() => []),
    playSound: vi.fn(),
    counter: (key) => counters.get(key) ?? 0,
    setCounter: (key, value) => void counters.set(key, value),
    sense: { ...IDLE_SENSE, ...options.sense },
    world,
    rng: new Rng(options.seed ?? 99),
  };
}

export function delivered(changes: Partial<GameEvents['fare:delivered']> = {}): GameEvents['fare:delivered'] {
  return {
    fareId: 'f1',
    passengerType: 'regular',
    destinationName: 'Mall',
    routeLength: 800,
    grade: 'A',
    quality: 0.8,
    cash: 50,
    tip: 20,
    timeBonus: 15,
    parTime: 40,
    actualTime: 30,
    deliveryNumber: 1,
    perfectDrive: false,
    ...changes,
  };
}

export function pickedUp(changes: Partial<GameEvents['fare:pickup']> = {}): GameEvents['fare:pickup'] {
  return {
    fareId: 'f1',
    passengerType: 'regular',
    destinationName: 'Mall',
    routeLength: 800,
    pickupBonus: 10,
    ...changes,
  };
}
