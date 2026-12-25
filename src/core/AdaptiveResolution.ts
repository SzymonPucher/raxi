/** Shares of the full resolution, from sharp to soft */
const STEPS = [1, 0.9, 0.8, 0.7, 0.6] as const;
/** Seconds of driving that are looked at before a change */
const WINDOW = 1.5;
/** A typical frame that takes longer than this is slow: 50 a second */
const SLOW = 1 / 50;
/** Quick enough to try a sharper picture. Just under 60 a second, which is all that many screens show */
const QUICK = 1 / 57;
/** The softest picture has to be at least this much faster than the sharp one, or it isn't the graphics chip that is slow */
const WORTH_IT = 0.92;
/** Seconds of quick frames before a sharper picture is tried, and seconds of rest when softer ones did not help */
const FIRST_WAIT = 12;
const FIRST_REST = 60;
/** Both waits double after each failure, up to this */
const LONGEST_WAIT = 600;

/**
 * Makes the picture softer while the frames are slow, and sharp again when there is time to spare. Only the
 * number of pixels changes; what is drawn stays the same.
 */
export class AdaptiveResolution {
  private step = 0;
  private frames: number[] = [];
  private seconds = 0;
  private quickFor = 0;
  private wait = FIRST_WAIT;
  private rest = 0;
  private nextRest = FIRST_REST;
  /** What a typical frame took at full resolution */
  private sharpFrame = 0;
  /** The last change was towards a sharper picture */
  private trying = false;

  get scale(): number {
    return STEPS[this.step];
  }

  reset(): void {
    Object.assign(this, new AdaptiveResolution());
  }

  /** Call with every frame of driving. True when the scale has changed. */
  update(dt: number): boolean {
    if (this.rest > 0) {
      this.rest -= dt;
      return false;
    }
    this.frames.push(dt);
    this.seconds += dt;
    if (this.seconds < WINDOW) return false;

    // Single hitches, such as a new street being loaded, say nothing about the number of pixels
    const sorted = this.frames.sort((a, b) => a - b);
    const kept = sorted.slice(0, Math.max(1, Math.floor(sorted.length * 0.9)));
    const typical = kept.reduce((sum, frame) => sum + frame, 0) / kept.length;
    const seconds = this.seconds;
    this.frames = [];
    this.seconds = 0;
    return typical > SLOW ? this.soften(typical) : this.sharpen(typical, seconds);
  }

  private soften(typical: number): boolean {
    this.quickFor = 0;
    if (this.trying) this.wait = Math.min(LONGEST_WAIT, this.wait * 2);
    this.trying = false;
    if (this.step === 0) this.sharpFrame = typical;
    if (this.step < STEPS.length - 1) {
      this.step++;
      return true;
    }
    if (typical < this.sharpFrame * WORTH_IT) return false;
    this.step = 0;
    this.rest = this.nextRest;
    this.nextRest = Math.min(LONGEST_WAIT, this.nextRest * 2);
    return true;
  }

  private sharpen(typical: number, seconds: number): boolean {
    this.trying = false;
    this.quickFor = typical < QUICK ? this.quickFor + seconds : 0;
    if (this.step === 0 || this.quickFor < this.wait) return false;
    this.quickFor = 0;
    this.trying = true;
    this.step--;
    return true;
  }
}
