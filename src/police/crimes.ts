import { POLICE } from '../core/config/police';
import { msg } from '../i18n';

/** What ends up on a ticket, in the order in which it is listed there */
export const CRIMES = ['speeding', 'car', 'police', 'person', 'vandalism', 'fleeing'] as const;
export type Crime = (typeof CRIMES)[number];

/** What the police shout when a chase begins, and what the ticket says */
export const CRIME_NAMES: Record<Crime, string> = {
  speeding: msg('SPEEDING'),
  car: msg('HIT A CAR'),
  police: msg('HIT A POLICE CAR'),
  person: msg('RAN SOMEONE OVER'),
  vandalism: msg('VANDALISM'),
  fleeing: msg('FLEEING'),
};

export interface TicketLine {
  crime: Crime;
  /** How often, or for how many seconds */
  count: number;
  dollars: number;
}

const PRICE: Record<Exclude<Crime, 'speeding' | 'fleeing'>, number> = {
  car: POLICE.fineHitCar,
  police: POLICE.fineHitPolice,
  person: POLICE.fineHitPerson,
  vandalism: POLICE.fineVandalism,
};

/** What driving this many times the limit costs. */
export function speedingPrice(times: number): number {
  const over = (times - POLICE.speedingMult) / POLICE.speedingMult;
  return POLICE.fineSpeeding + (POLICE.fineSpeedingMax - POLICE.fineSpeeding) * Math.max(0, Math.min(1, over));
}

export type TicketSave = Partial<Record<Crime, [count: number, dollars: number]>>;

/** The crimes the police have seen in one chase, and what they cost. */
export class Ticket {
  private readonly lines = new Map<Crime, TicketLine>();
  /** The one that started it */
  public first: Crime | null = null;

  /** @param amount of `speeding` how many times the limit, of `fleeing` the seconds */
  add(crime: Crime, amount = 1): void {
    this.first ??= crime;
    const line = this.lines.get(crime) ?? { crime, count: 0, dollars: 0 };
    this.lines.set(crime, line);
    if (crime === 'speeding') {
      // One offence that gets worse
      line.count = 1;
      line.dollars = Math.max(line.dollars, speedingPrice(amount));
    } else if (crime === 'fleeing') {
      line.count += amount;
      line.dollars += amount * POLICE.fineFleeingPerSecond;
    } else {
      line.dollars += PRICE[crime] * Math.max(POLICE.fineRepeatLeast, POLICE.fineRepeat ** line.count);
      line.count += amount;
    }
  }

  has(crime: Crime): boolean {
    return this.lines.has(crime);
  }

  get total(): number {
    let sum = 0;
    for (const { dollars } of this.lines.values()) sum += dollars;
    return sum;
  }

  /** @param mult what the powers on the taxi make of it */
  fine(mult = 1): number {
    return Math.round(Math.max(POLICE.fineMin, Math.min(POLICE.fineMax, this.total * mult)));
  }

  /** For the ticket: whole dollars that add up to the fine. */
  list(mult = 1): TicketLine[] {
    const fine = this.fine(mult);
    const total = this.total || 1;
    const lines = CRIMES.flatMap((crime) => this.lines.get(crime) ?? []).map((line) => ({
      ...line,
      count: Math.floor(line.count),
      dollars: Math.round((line.dollars / total) * fine),
    }));
    if (lines.length === 0) return [];
    const biggest = lines.reduce((a, b) => (b.dollars > a.dollars ? b : a));
    biggest.dollars += fine - lines.reduce((sum, { dollars }) => sum + dollars, 0);
    return lines.filter(({ dollars }) => dollars > 0);
  }

  clear(): void {
    this.lines.clear();
    this.first = null;
  }

  save(): TicketSave {
    return Object.fromEntries([...this.lines].map(([crime, { count, dollars }]) => [crime, [count, dollars]]));
  }

  restore(saved: TicketSave): void {
    this.clear();
    for (const crime of CRIMES) {
      const line = saved[crime];
      if (!line || !line.every((n) => Number.isFinite(n) && n >= 0)) continue;
      this.first ??= crime;
      this.lines.set(crime, { crime, count: line[0], dollars: line[1] });
    }
  }
}
