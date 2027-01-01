import { ActiveDifficultyEvent } from '../gameplay/Difficulty';
import { ActiveFare } from '../gameplay/Fare';
import { PASSENGER_TYPES, PassengerTypeId } from '../gameplay/Passenger';
import { Shift } from '../gameplay/Shift';
import { WantedSave } from '../police/Wanted';
import { PowersSave } from '../powers/PowerManager';
import { ShopSave } from '../shop/Shop';
import { MapId, isMapId } from '../world/MapRegistry';

const STORAGE_KEY = 'raxi.shift.v1';

export type Scalars = Record<string, number | string | boolean>;

/** All numbers, texts and switches an object keeps, the private ones included. */
export function scalarsOf(from: object): Scalars {
  return Object.fromEntries(
    Object.entries(from).filter(([, value]) =>
      typeof value === 'number' ? Number.isFinite(value) : typeof value === 'string' || typeof value === 'boolean'
    )
  );
}

/** Puts them back. What the object does not know, or knows as something else, is left out. */
export function restoreScalars(into: object, saved: Scalars | undefined): void {
  const target = into as Record<string, unknown>;
  for (const [key, value] of Object.entries(saved ?? {})) {
    if (Object.hasOwn(target, key) && typeof target[key] === typeof value) target[key] = value;
  }
}

/** The parts of a shift that consist of such values only */
const SHIFT_PARTS = ['timer', 'wallet', 'condition', 'style', 'safety', 'rules', 'difficulty', 'specialFare'] as const;

type FareSave = Omit<ActiveFare, 'passenger'> & { passenger: PassengerTypeId };

export interface ShiftProgress {
  own: Scalars;
  parts: Partial<Record<(typeof SHIFT_PARTS)[number], Scalars>>;
  grades: Scalars;
  event: ActiveDifficultyEvent | null;
  fares: FareSave[];
}

export function saveProgress(shift: Shift): ShiftProgress {
  return {
    own: scalarsOf(shift),
    parts: Object.fromEntries(SHIFT_PARTS.map((part) => [part, scalarsOf(shift[part])])),
    grades: scalarsOf(shift.grades),
    event: shift.difficulty.activeEvent,
    fares: shift.activeFares.map((fare) => ({ ...fare, passenger: fare.passenger.id })),
  };
}

/** Expects a shift that has just been reset. */
export function restoreProgress(shift: Shift, saved: ShiftProgress): void {
  restoreScalars(shift, saved.own);
  for (const part of SHIFT_PARTS) restoreScalars(shift[part], saved.parts[part]);
  restoreScalars(shift.grades, saved.grades);
  shift.difficulty.activeEvent = saved.event;
  shift.activeFares = saved.fares
    .filter((fare) => fare.passenger in PASSENGER_TYPES)
    .map((fare) => ({ ...fare, passenger: PASSENGER_TYPES[fare.passenger] }));
}

/** Everything it takes to go on with a shift after the page was closed */
export interface ShiftSave {
  version: 1;
  mapId: MapId;
  seed: number;
  /** For the menu */
  score: number;
  progress: ShiftProgress;
  powers: PowersSave;
  shop: ShopSave;
  /** States of the random numbers, so that a reload does not deal other cards */
  rng: Scalars;
  specialFareRng: Scalars;
  spawner: Scalars;
  taxi: { x: number; y: number; z: number; yaw: number; distanceDriven: number; longestDrift: number; maxAirtime: number };
  secondsBought: number;
  draftCount: number;
  draftRerolls: number;
  pairsFound: string[];
  onBreak: boolean;
  /** The shift was left at a drop-off that deals cards, and none has been picked yet */
  draftWaits: boolean;
  /** The police were after the taxi. Missing in shifts from before there were any chases */
  wanted?: WantedSave | null;
}

export function storeShift(save: ShiftSave): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(save));
  } catch {
    // Without storage the shift ends with the page, as it always did
  }
}

export function loadShift(): ShiftSave | null {
  try {
    const save = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null') as ShiftSave | null;
    return save?.version === 1 && isMapId(save.mapId) && Number.isFinite(save.seed) ? save : null;
  } catch {
    return null;
  }
}

export function clearShift(): void {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Nothing was stored then either
  }
}
