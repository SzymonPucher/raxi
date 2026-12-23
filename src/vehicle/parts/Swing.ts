/** A damped spring: what hangs or stands on it swings past its place and settles down again. */
export class Swing {
  public value = 0;
  private velocity = 0;
  private readonly stiffness: number;
  private readonly friction: number;

  /** `frequency` in swings per second; `damping` 0 = swings forever, 1 = does not swing at all */
  constructor(frequency: number, damping: number, start = 0) {
    const omega = 2 * Math.PI * frequency;
    this.stiffness = omega * omega;
    this.friction = 2 * damping * omega;
    this.value = start;
  }

  update(dt: number, target = 0): number {
    // Small steps keep stiff springs calm when a frame takes long
    const time = Math.min(dt, 0.1);
    const steps = Math.max(1, Math.ceil(time * 240));
    const h = time / steps;
    for (let i = 0; i < steps; i++) {
      this.velocity += (this.stiffness * (target - this.value) - this.friction * this.velocity) * h;
      this.value += this.velocity * h;
    }
    return this.value;
  }

  kick(speed: number): void {
    this.velocity += speed;
  }

  jump(value: number): void {
    this.value = value;
    this.velocity = 0;
  }
}
