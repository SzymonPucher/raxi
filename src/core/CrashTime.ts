/** Share of the normal pace while the crash is held, and for how many seconds of real time */
const SLOWEST = 0.3;
const HOLD = 0.11;
const RELEASE = 0.26;
/** Seconds before it may happen again: rare enough to stay special */
const REST = 5;

/** Holds the picture for the blink of an eye when the taxi crashes really hard. The clock of the shift slows with it. */
export class CrashTime {
  private since = Infinity;

  hold(): void {
    if (this.since > REST) this.since = 0;
  }

  reset(): void {
    this.since = Infinity;
  }

  /** Call every frame with the real time. Returns how fast the game runs now, 1 = as always. */
  update(realDt: number): number {
    this.since += realDt;
    const t = Math.min(1, Math.max(0, (this.since - HOLD) / RELEASE));
    return SLOWEST + (1 - SLOWEST) * t * t * (3 - 2 * t);
  }
}
