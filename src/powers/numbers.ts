import { NumberId } from './builds';
import type { PowerManager } from './PowerManager';
import type { PowerSense } from './PowerTypes';

export interface NumberDef {
  id: NumberId;
  name: string;
  icon: string;
  color: string;
  /** What it does by itself, for the tooltip */
  text: string;
}

export const NUMBERS: readonly NumberDef[] = [
  { id: 'heat', name: 'Heat', icon: '🔥', color: '#ff7043', text: 'Drift to build it. +1% acceleration each.' },
  { id: 'miles', name: 'Miles', icon: '🪽', color: '#4fc3f7', text: 'Fly to build it. $1 each at the drop-off, up to $30.' },
  { id: 'nerve', name: 'Nerve', icon: '😬', color: '#ffd54f', text: 'Near misses build it, a crash clears it. +1% cash each.' },
  { id: 'scrap', name: 'Scrap', icon: '🔩', color: '#c8b89c', text: 'One for every wrecked car, and it never drops.' },
  { id: 'momentum', name: 'Momentum', icon: '💨', color: '#69f0ae', text: 'Stay above 80 km/h to build it. +1% top speed and acceleration each.' },
  { id: 'charge', name: 'Charge', icon: '🔘', color: '#ba9bff', text: 'One per ability used on this ride. +1% cash each, up to 20%.' },
  { id: 'wrap', name: 'Wrap', icon: '🫧', color: '#e1f5fe', text: 'Takes a crash for you. +2 s for each one left at the drop-off.' },
];

export const NUMBER_RULES = {
  max: 10,
  /** Hot Rims and Nerves of Steel */
  raisedMax: 15,
  heatCoolPerSec: 1 / 4,
  heatCrashLoss: 2,
  rainbowHeat: 0.25,
  momentumUpKmh: 80,
  momentumDownKmh: 40,
  momentumLossPerSec: 2,
  momentumCrashLoss: 5,
  momentumPerCorner: 2,
  /** Disco Ball: Heat and Momentum fade this much slower */
  discoFade: 3,
  milesCashMax: 30,
  chargeCashMax: 20,
  cashPerPoint: 0.01,
  wrapSeconds: 2,
  wrapSecondsMax: 10,
};

/** Is there a power on the taxi that names this number? Until then nobody sees it and it does nothing. */
export function numberShows(powers: PowerManager, id: NumberId): boolean {
  return powers.getOwnedList().some(({ def }) => def.keywords?.includes(id));
}

export function numberMax(powers: PowerManager, id: NumberId): number {
  const { max, raisedMax } = NUMBER_RULES;
  if (id === 'heat') return powers.has('hot_rims') ? raisedMax : max;
  if (id === 'nerve') return powers.has('nerves_of_steel') ? raisedMax : max;
  return id === 'momentum' ? max : Infinity;
}

/** These help the taxi along. All the others are worth money or time, and only grow while it is at work. */
const ALSO_ON_BREAK: readonly NumberId[] = ['heat', 'momentum'];

/** Raises or lowers a number within its limits. */
export function changeNumber(powers: PowerManager, id: NumberId, amount: number): void {
  if (powers.onBreak && amount > 0 && !ALSO_ON_BREAK.includes(id)) return;
  // Scrap also counts before the first card asks for it, so that a late card still finds some
  if (id !== 'scrap' && !numberShows(powers, id)) return;
  powers.setCounter(id, Math.max(0, Math.min(numberMax(powers, id), powers.getCounter(id) + amount)));
}

/** The numbers that rise and fall by themselves while you drive. */
export function tickNumbers(powers: PowerManager, sense: PowerSense, dt: number): void {
  const R = NUMBER_RULES;
  const fade = powers.has('disco_ball') ? 1 / R.discoFade : 1;
  if (sense.drifting) {
    changeNumber(powers, 'heat', dt * (1 + R.rainbowHeat * powers.getStacks('rainbow_tires')));
  } else if (!(powers.has('hot_rims') && sense.fares > 0)) {
    changeNumber(powers, 'heat', -dt * R.heatCoolPerSec * fade);
  }
  if (sense.speedKmh > R.momentumUpKmh) changeNumber(powers, 'momentum', dt);
  else if (sense.speedKmh < R.momentumDownKmh) changeNumber(powers, 'momentum', -dt * R.momentumLossPerSec * fade);
  if (sense.airborne) changeNumber(powers, 'miles', dt * (powers.has('stunt_show') ? Math.min(2, sense.stunt) : 1));

  const heat = Math.floor(powers.getCounter('heat')) / 100;
  powers.setBonus('heat', heat > 0 && numberShows(powers, 'heat') ? [{ stat: 'car.accel', mul: heat }] : []);
  const momentum = Math.floor(powers.getCounter('momentum')) / 100;
  powers.setBonus(
    'momentum',
    momentum > 0
      ? [
          { stat: 'car.topSpeed', mul: momentum },
          { stat: 'car.accel', mul: momentum },
        ]
      : []
  );
}

/** What a crash that nothing absorbed does to the numbers. */
export function crashNumbers(powers: PowerManager): void {
  const nerve = powers.getCounter('nerve');
  powers.setCounter('nerve', powers.has('nerves_of_steel') ? Math.floor(nerve / 2) : 0);
  changeNumber(powers, 'heat', -NUMBER_RULES.heatCrashLoss);
  changeNumber(powers, 'momentum', -NUMBER_RULES.momentumCrashLoss);
}
