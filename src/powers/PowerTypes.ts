import { GameEvents } from '../core/EventBus';
import { Rng } from '../core/Rng';
import { DifficultyEventKind } from '../gameplay/Difficulty';
import { BuildId, NumberId, PowerRole } from './builds';
import { StatMod } from './StatSystem';

export type Rarity = 'common' | 'uncommon' | 'rare' | 'legendary' | 'cursed';
export type Tag = 'speed' | 'style' | 'safety' | 'time' | 'cash' | 'chaos' | 'handling';

/** What powers can see of the shift, refreshed on every step. */
export interface PowerSense {
  speedKmh: number;
  throttle: number;
  braking: boolean;
  drifting: boolean;
  airborne: boolean;
  /** Driving in the oncoming lane, or the wrong way along a one-way street */
  oncoming: boolean;
  timeLeft: number;
  wallet: number;
  /** Car condition in percent */
  condition: number;
  /** Passengers on board */
  fares: number;
  /** How much of its par time the slowest ride has used up: 1 = exactly par */
  parUsed: number;
  event: DifficultyEventKind | null;
  /** Style multiplier of the jumps of a Stunt Show, 1 without */
  stunt: number;
  /** The police are after the taxi, whether they see it or still look for it */
  wanted: boolean;
  /** They have it in sight right now */
  hunted: boolean;
  /** The clock stands still, and there is nothing to earn */
  onBreak: boolean;
}

export const IDLE_SENSE: PowerSense = {
  speedKmh: 0,
  throttle: 0,
  braking: false,
  drifting: false,
  airborne: false,
  oncoming: false,
  timeLeft: 90,
  wallet: 0,
  condition: 100,
  fares: 0,
  parUsed: 0,
  event: null,
  stunt: 1,
  wanted: false,
  hunted: false,
  onBreak: false,
};

/** Things powers do to the town around the taxi. */
export interface PowerWorldActions {
  /** Distance to a car the taxi is tucked in behind, or null */
  slipstreamGap(): number | null;
  /** Lay coins along the way to the stop */
  layCoins(count: number): void;
  /** Put up gates along the way to the stop */
  layGates(count: number): void;
  dropRamp(): void;
  bowl(): void;
  /** Fling the car ahead over the roof. False if there is none. */
  yoinkCarAhead(): boolean;
  /** Returns how many vehicles froze */
  freezeTraffic(radius: number, seconds: number): number;
  setSiren(on: boolean): void;
  /** Throw the nearest car within reach out of the way. False if there is none. */
  zapNearestCar(radius: number): boolean;
  /** Punch a car the taxi is about to hit. False if there is none. */
  punchCarAhead(): boolean;
  /** Toss the cars the taxi has just run into, and drive on underneath */
  ramThrough(): void;
  /** Smoke pours out of the tail. The police cannot look through it */
  setSmoke(on: boolean): void;
  /** Leaves a puddle behind the taxi that nobody can drive straight across */
  spillOil(): void;
  /** Takes the nearest police car off the taxi's tail for a while. False if there is none. */
  throwDoughnuts(): boolean;
  /** Jump ahead along the route. False if there is no room. */
  wormhole(distance: number): boolean;
  setMonster(on: boolean): void;
  setRocket(on: boolean): void;
  barrelRoll(): void;
  fireworks(rockets: number): void;
  bombBlast(): void;
  /** Wrecks everything within the radius. Returns how many cars that were. */
  wreckAround(radius: number): number;
  /** Sends one car off the road. False if it is a bicycle or already a wreck. */
  wreckCar(carId: number): boolean;
}

export interface PowerCtx {
  /** Returns the seconds that were really added: powers give a little less time with every tier */
  addTime(seconds: number, reason?: string): number;
  /** Like addTime, for powers that could go on for ever: one power gives at most 30 s between two drop-offs */
  addCappedTime(powerId: string, seconds: number, reason?: string): number;
  subtractTime(seconds: number): void;
  addCash(amount: number): void;
  /** Cash that has to be paid back: spendable, but not part of the score */
  lendCash(amount: number): void;
  /** Returns what was really taken: the wallet never goes below zero */
  takeCash(amount: number): number;
  repairCar(pct: number): void;
  damageCar(pct: number): void;
  addStyle(points: number, label?: string): void;
  addStyleRating(ratingFraction: number, label?: string): void;
  activateStuntBoost(): void;
  showPopup(text: string, color?: string, big?: boolean): void;
  pushTrafficAround(radius: number, force: number): number;
  setGhost(enabled: boolean): void;
  /** How fast the town and the clock run while the taxi keeps its pace; 1 is normal */
  setWorldPace(pace: number): void;
  /** Slows the town and the clock for a moment, within what one power may save per ride */
  slowWorld(powerId: string, seconds: number): void;
  setNitroActive(enabled: boolean): void;
  playNitroGrunt?(): void;
  hopCar(heightMeters: number): void;
  /** A short push from behind, much weaker than nitro */
  surge(seconds: number): void;
  /** Throw the car back the way it came from after a crash */
  bounceOff(): void;
  setClockStopped(stopped: boolean): void;
  reduceActiveCooldowns(seconds: number): void;
  /** Make every ability ready again */
  rechargeAbilities(): void;
  addDraftRerolls(count: number): void;
  /** Returns the powers that came out of the crate */
  grantRandomPowers(count: number): PowerDef[];
  playSound(sound: PowerSound): void;

  /** A number the power remembers for the rest of the shift; the one under its own id shows on the HUD */
  counter(key: string): number;
  setCounter(key: string, value: number): void;
  /** Raise the number of a build, within its limits */
  gain(number: NumberId, amount: number): void;
  /** How hard curses bite: 1, or less with the Fine Print */
  readonly curseBite: number;
  /** How many curses are on the taxi */
  readonly curses: number;

  readonly sense: PowerSense;
  readonly world: PowerWorldActions;
  rng: Rng;
}

export type PowerSound =
  | 'coin'
  | 'cash'
  | 'pop'
  | 'quack'
  | 'bell'
  | 'lever'
  | 'jackpot'
  | 'zap'
  | 'spring'
  | 'ding'
  | 'whoosh'
  | 'tape'
  | 'crunch'
  | 'chomp'
  | 'boom'
  | 'freeze'
  | 'alarm'
  | 'hydraulics'
  | 'siren'
  | 'rocket'
  | 'roll'
  | 'camera'
  | 'clank'
  | 'swish'
  | 'sizzle'
  | 'boing'
  | 'meow'
  | 'page'
  | 'hiss'
  | 'splat';

export type PowerHooks = Partial<{
  [E in keyof GameEvents]: (ctx: PowerCtx, ev: GameEvents[E], stacks: number) => void;
}>;

export interface PowerActiveDef {
  cooldown: number;
  duration: number;
  getDuration?(ctx: PowerCtx): number;
  /** Return false when there was nothing to use it on: the ability stays ready */
  onActivate(ctx: PowerCtx): void | boolean;
  onTick?(ctx: PowerCtx, dt: number): void;
  onEnd?(ctx: PowerCtx): void;
}

export interface PowerCurseDef {
  description: string;
  statMods?: StatMod[];
  hooks?: PowerHooks;
  onTick?(ctx: PowerCtx, dt: number): void;
}

export interface Crash {
  kind: 'traffic' | 'wall' | 'landing';
  speedKmh: number;
}

/** What is left of a crash once a power has dealt with it: factors of the usual damage and penalty. */
export interface CrashRelief {
  damage: number;
  penalty: number;
  /** The crash does not count at all: the style combo goes on and nothing reacts to it */
  shrugOff?: boolean;
}

/** What a payoff can look at when a fare is paid. It must not change anything: the HUD asks on every frame. */
export interface DropoffView {
  counter(key: string): number;
  sense: PowerSense;
  /** Passengers who stay on board */
  others: number;
  /** Curses on the taxi */
  curses: number;
  /** Powers of the build that has most of them */
  biggestBuild: number;
}

export interface PowerDef {
  id: string;
  name: string;
  description: string;
  rarity: Rarity;
  tags: Tag[];
  maxStacks: number;
  icon: string;
  minTier?: number;
  /** The builds it belongs to, the most typical first. None: it goes with everything */
  builds?: BuildId[];
  role?: PowerRole;
  /** Shown in the first draft: works from the first minute and points at its build */
  starter?: boolean;
  /** Numbers that appear on the HUD with this power */
  keywords?: NumberId[];
  /** Factor on the cash of a delivery */
  atDropoff?: (view: DropoffView, stacks: number) => number;
  statMods?: StatMod[];
  /** Bonuses that come and go with the situation, checked on every step */
  liveMods?: (sense: PowerSense, stacks: number, counter: number) => StatMod[] | null;
  /** Text of the counter on the HUD; null hides it */
  badge?: (counter: number) => string | null;
  onAcquire?: (ctx: PowerCtx, newStacks: number) => void;
  onTick?: (ctx: PowerCtx, dt: number, stacks: number) => void;
  softenCrash?: (ctx: PowerCtx, crash: Crash, stacks: number) => CrashRelief | null;
  curse?: PowerCurseDef;
  hooks?: PowerHooks;
  active?: PowerActiveDef;
}
