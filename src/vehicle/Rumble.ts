/** Speed in m/s from which the ground shakes the taxi as hard as it can. */
const FULL_SPEED = 13;
/** Main jolts per second: just off standing still, more for every m/s, and at most. Any faster would only flicker. */
const SLOWEST = 3;
const PER_SPEED = 0.35;
const FASTEST = 8;
/** How quickly the shaking comes and goes at the edge of the road, per second. */
const ONSET = 12;

/** Three waves whose rhythms never meet, so that no bump repeats. Stays within -1 and 1. */
function bumps(phase: number, offset: number): number {
  const wave = (rate: number, shift: number) => Math.sin(phase * rate * Math.PI * 2 + offset * shift);
  return wave(1, 1) * 0.5 + wave(0.618, 2.3) * 0.3 + wave(1.414, 3.7) * 0.2;
}

/**
 * How rough ground shakes the taxi and the camera. It is only for show and never moves the car
 * itself, so that driving off-road costs speed but not control.
 */
export class Rumble {
  /** 0 on the road or standing still, 1 at speed with all wheels off-road. */
  public strength = 0;
  /** Up and down, leaning to the sides and nodding, each between -1 and 1 and scaled by the strength. */
  public bounce = 0;
  public roll = 0;
  public pitch = 0;

  private phase = 0;

  /** @param offRoad share of the wheels that are off-road, 0 to 1 */
  update(dt: number, speed: number, offRoad: number): void {
    const wanted = offRoad * Math.min(1, speed / FULL_SPEED);
    this.strength += (wanted - this.strength) * (1 - Math.exp(-ONSET * dt));
    if (this.strength < 0.001) this.strength = 0;
    this.phase += dt * Math.min(FASTEST, SLOWEST + speed * PER_SPEED);
    this.bounce = bumps(this.phase, 0) * this.strength;
    this.roll = bumps(this.phase * 0.83, 1.7) * this.strength;
    this.pitch = bumps(this.phase * 0.91, 4.1) * this.strength;
  }
}
