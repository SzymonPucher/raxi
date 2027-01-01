import { POLICE } from '../core/config/police';
import { Crime, Ticket, TicketSave } from './crimes';

/** `chase`: they see the taxi. `search`: they have lost it, and look for it where they saw it last. */
export type WantedPhase = 'clear' | 'chase' | 'search';

/** What has changed in this step */
export type WantedNews = 'lostSight' | 'spotted' | 'escaped' | null;

export interface WantedSave {
  ticket: TicketSave;
  first: Crime | null;
  /** Share of the search that is left */
  search: number;
}

/** Seconds that the clock gives back after a chase of this length. */
export function escapeBonus(seconds: number): number {
  return Math.round(Math.max(POLICE.escapeTimeLeast, Math.min(POLICE.escapeTimeMost, seconds * POLICE.escapeTimeShare)));
}

/** What the police know about the taxi: what it has done, and whether they still have it in sight. */
export class Wanted {
  public readonly ticket = new Ticket();
  public phase: WantedPhase = 'clear';
  /** Nobody looks for the taxi for this long */
  public calm = 0;
  /** Seconds since anyone has seen it, or for how long they have seen it again */
  private unseen = 0;
  private seen = 0;
  /** From 1 down to 0 while they search */
  public searchLeft = 0;
  /** Seconds of the whole chase so far */
  public duration = 0;

  /**
   * Somebody in uniform saw it.
   * @returns whether this starts a chase
   */
  report(crime: Crime, amount = 1): boolean {
    const starts = this.phase === 'clear';
    if (starts) {
      this.ticket.clear();
      this.duration = 0;
      this.calm = 0;
      this.chase();
    }
    this.ticket.add(crime, amount);
    return starts;
  }

  private chase(): void {
    this.phase = 'chase';
    this.unseen = 0;
    this.seen = 0;
    this.searchLeft = 1;
  }

  /**
   * @param inSight whether any of them sees the taxi right now
   * @param patience 1, or less for plates that are hard to remember
   */
  update(dt: number, inSight: boolean, patience = 1): WantedNews {
    this.calm = Math.max(0, this.calm - dt);
    if (this.phase === 'clear') return null;
    this.duration += dt;
    if (this.phase === 'chase') {
      if (inSight) {
        this.unseen = 0;
        this.ticket.add('fleeing', dt);
        return null;
      }
      this.unseen += dt;
      if (this.unseen < POLICE.loseSight) return null;
      this.phase = 'search';
      this.seen = 0;
      this.searchLeft = 1;
      return 'lostSight';
    }
    if (inSight) {
      this.seen += dt;
      if (this.seen >= POLICE.spot) {
        this.chase();
        return 'spotted';
      }
      return null;
    }
    this.seen = Math.max(0, this.seen - dt * 2);
    this.searchLeft -= dt / (POLICE.searchSeconds * patience);
    if (this.searchLeft > 0) return null;
    this.end(POLICE.calmAfterEscape);
    return 'escaped';
  }

  /** The chase is over, one way or the other. The ticket stays readable until the next one. */
  end(calm: number): void {
    this.phase = 'clear';
    this.searchLeft = 0;
    this.calm = calm;
  }

  reset(): void {
    this.end(0);
    this.ticket.clear();
    this.duration = 0;
  }

  save(): WantedSave | null {
    if (this.phase === 'clear') return null;
    return { ticket: this.ticket.save(), first: this.ticket.first, search: this.phase === 'search' ? this.searchLeft : 1 };
  }

  /** Goes on with the search, as nobody is there yet who could see the taxi. */
  restore(saved: WantedSave | null | undefined): void {
    this.reset();
    if (!saved) return;
    this.ticket.restore(saved.ticket ?? {});
    if (this.ticket.total === 0) return;
    this.ticket.first = saved.first ?? this.ticket.first;
    this.phase = 'search';
    this.searchLeft = Math.max(0.3, Math.min(1, Number(saved.search) || 1));
  }
}
