export type GameState =
  | 'Boot'
  | 'MainMenu'
  | 'ShiftIntro'
  | 'Driving'
  | 'Paused'
  /** The countdown after a pause: everything still stands */
  | 'Resuming'
  | 'Draft'
  | 'Break'
  | 'Shop'
  | 'BreakEnding'
  /** Stopped by the police, who write a ticket */
  | 'Busted'
  | 'ShiftEnding'
  | 'ShiftOver';

export type Grade = 'S' | 'A' | 'B' | 'C' | 'D';

export interface GameEvents {
  'state:change': { from: GameState; to: GameState };
  'shift:start': { seed: number };
  'shift:end': { score: number; deliveries: number; seed: number };
  'timer:bonus': { seconds: number; reason: string };
  'timer:zero': { prevented: boolean };

  'fare:pickup': {
    fareId: string;
    passengerType: string;
    destinationName: string;
    routeLength: number;
    pickupBonus: number;
  };
  'fare:delivered': {
    fareId: string;
    passengerType: string;
    destinationName: string;
    routeLength: number;
    grade: Grade;
    quality: number;
    cash: number;
    tip: number;
    timeBonus: number;
    parTime: number;
    actualTime: number;
    deliveryNumber: number;
    perfectDrive: boolean;
  };
  'fare:expired': { fareId: string; passengerType: string };
  'fare:speech': { text: string; mood: 'happy' | 'angry' | 'panic' | 'neutral' };

  'style:event': { kind: string; points: number; combo: number; label: string };
  'style:driftTick': { dt: number; speed: number; slipDeg: number };
  'style:airTick': { dt: number; height: number };
  'style:jumpLand': { airtime: number; clean: boolean; dropHeight: number };
  'style:nearMiss': { relSpeed: number; distance: number; carId?: number };
  /** A bend taken near the limit of grip */
  'style:corner': { speedKmh: number };
  'style:propSmash': { x: number; y: number; z: number };
  'style:comboBreak': { lostCombo: number };

  'safety:collision': {
    kind: 'traffic' | 'wall' | 'prop' | 'landing' | 'flip';
    /** By how many m/s it changed the speed of the taxi */
    jolt: number;
    penalty: number;
  };
  /** The taxi or one of its powers threw, crushed or smashed a car. Every car counts once. */
  'car:wrecked': { x: number; y: number; z: number };
  /** A layer of Wrap took a crash */
  'wrap:pop': { left: number };
  'safety:pedScare': { distance: number };
  /** The taxi hit someone; `speed` in m/s */
  'ped:hit': { x: number; y: number; z: number; speed: number; wasPassenger: boolean };

  'rule:violation': {
    kind: 'redLight' | 'noBlinker' | 'oncoming' | 'speeding';
    penalty: number;
    label: string;
  };
  'vehicle:blinker': { side: 'left' | 'right' | 'off' };
  'vehicle:horn': { loud: boolean };
  'vehicle:boost': { active: boolean };
  'vehicle:reset': { manual: boolean };

  'car:damaged': { amount: number; source: string; condition: number };
  'car:repaired': { amount: number; condition: number };

  'wallet:change': { wallet: number; score: number; delta: number };

  'draft:open': { tier: number; deliveryNumber: number };
  'draft:pick': { powerId: string; stacks: number };
  'draft:skip': { timeBonus: number };

  'break:start': Record<string, never>;
  'break:end': Record<string, never>;
  'shop:open': { garageName: string };
  'shop:close': Record<string, never>;
  'shop:purchase': { kind: 'power' | 'repair' | 'cleanse' | 'reroll'; cost: number; label: string };

  /** The police have seen something, and come after the taxi */
  'police:chase': { crime: string };
  /** They have given up, after so many `seconds` */
  'police:escaped': { seconds: number };
  /** The taxi was stopped. If it was not `paid`, the shift is over */
  'police:busted': { fine: number; paid: boolean };

  'power:activated': { powerId: string; slot: number; duration: number };
  'power:ended': { powerId: string; slot: number };

  'event:start': { kind: 'rushHour' | 'rain' | 'roadWorks'; duration: number };
  'event:end': { kind: 'rushHour' | 'rain' | 'roadWorks' };

  'ui:popup': { text: string; color?: string; big?: boolean };
  'camera:shake': { intensity: number; duration: number };
}

type Handler<T> = (payload: T) => void;

export class EventBus {
  private listeners = new Map<keyof GameEvents, Set<Handler<any>>>();

  on<K extends keyof GameEvents>(event: K, handler: Handler<GameEvents[K]>): () => void {
    let set = this.listeners.get(event);
    if (!set) {
      set = new Set();
      this.listeners.set(event, set);
    }
    set.add(handler);
    return () => {
      set?.delete(handler);
    };
  }

  off<K extends keyof GameEvents>(event: K, handler: Handler<GameEvents[K]>): void {
    this.listeners.get(event)?.delete(handler);
  }

  emit<K extends keyof GameEvents>(event: K, payload: GameEvents[K]): void {
    const set = this.listeners.get(event);
    if (!set) return;
    for (const handler of Array.from(set)) {
      handler(payload);
    }
  }

  clear(): void {
    this.listeners.clear();
  }
}
