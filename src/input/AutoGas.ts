import { BALANCE } from '../core/config/balance';

/**
 * Drives off by itself, for touch screens. Braking down to pick-up speed switches it off until the
 * next tap on the gas, so the taxi can wait for a passenger without a finger on the brake.
 */
export class AutoGas {
  enabled = false;
  private waiting = false;

  reset(): void {
    this.waiting = false;
  }

  /** Whether to press the gas now, given what the player presses. */
  update(throttle: number, brake: number, forwardSpeed: number): boolean {
    if (brake > 0.1) {
      if (forwardSpeed <= BALANCE.stopSpeedThreshold) this.waiting = true;
      return false;
    }
    if (throttle > 0.1) this.waiting = false;
    return this.enabled && !this.waiting;
  }
}
