/** The round buttons under the right thumb. */
export type PadZone = 'gas' | 'brake' | 'drift' | 'horn' | 'power1' | 'power2' | 'power3';

export interface PadCircle {
  zone: PadZone;
  x: number;
  y: number;
  radius: number;
}

/** Longest step between two looks at what lies under a moving thumb, so a fast swipe skips no button (px) */
const SWIPE_STEP = 8;
/** A thumb that slides onto the horn has to rest there first, so overshooting the drift does not honk (s) */
const HORN_REST = 0.12;

/** The button at a point, or the nearest one whose edge is at most `margin` pixels away. */
export function padZoneAt(x: number, y: number, circles: readonly PadCircle[], margin = 0): PadZone | null {
  let best: PadZone | null = null;
  let bestGap = margin;
  for (const c of circles) {
    const gap = Math.hypot(x - c.x, y - c.y) - c.radius;
    if (gap <= bestGap) {
      best = c.zone;
      bestGap = gap;
    }
  }
  return best;
}

/**
 * One thumb on the pad, from touching the screen to letting go. It slides between the buttons:
 * - gas and brake replace each other,
 * - drift reached from the gas keeps the gas down,
 * - the horn sounds while the thumb is on it, and whatever was held stays held,
 * - a power fires as the thumb gets onto it, and whatever was held stays held.
 * Between two buttons the last one stays pressed.
 */
export class ThumbPress {
  pedal: 'gas' | 'brake' | null = null;
  drift = false;
  private zone: PadZone | null = null;
  private hornRest = 0;

  constructor(
    private x: number,
    private y: number,
    zone: PadZone,
    private readonly fire: (slot: 0 | 1 | 2) => void
  ) {
    this.enter(zone);
    if (zone === 'horn') this.hornRest = HORN_REST;
  }

  get horn(): boolean {
    return this.zone === 'horn' && this.hornRest >= HORN_REST;
  }

  tick(dt: number): void {
    if (this.zone === 'horn') this.hornRest += dt;
  }

  moveTo(x: number, y: number, circles: readonly PadCircle[]): void {
    const steps = Math.max(1, Math.ceil(Math.hypot(x - this.x, y - this.y) / SWIPE_STEP));
    for (let i = 1; i <= steps; i++) {
      const t = i / steps;
      this.enter(padZoneAt(this.x + (x - this.x) * t, this.y + (y - this.y) * t, circles));
    }
    this.x = x;
    this.y = y;
  }

  private enter(zone: PadZone | null): void {
    if (zone === this.zone) return;
    this.zone = zone;
    this.hornRest = 0;
    if (zone === 'gas' || zone === 'brake') {
      this.pedal = zone;
      this.drift = false;
    } else if (zone === 'drift') {
      if (this.pedal === 'brake') this.pedal = null;
      this.drift = true;
    } else if (zone === 'power1') {
      this.fire(0);
    } else if (zone === 'power2') {
      this.fire(1);
    } else if (zone === 'power3') {
      this.fire(2);
    }
  }
}
