/**
 * Engine speed, load and gear of the taxi, worked out from how the car moves. Only the sound uses them:
 * the physics pushes the car with one force curve and has no gears.
 *
 * Modelled on the 2020 Mazda 6 the taxi is shaped like: a 2.5 l four-cylinder with a torque converter and
 * six gears. The game's top speed is reached in fourth, and boosts have the other two.
 */

export const IDLE_RPM = 760;
export const LIMITER_RPM = 6750;

const FORWARD_RATIOS = [3.552, 2.022, 1.452, 1.0, 0.708, 0.599];
const REVERSE_RATIO = 3.893;
const FINAL_DRIVE = 3.8;
const WHEEL_RADIUS = 0.36; // m, as in the vehicle config
const RPM_PER_MS = 60 / (2 * Math.PI * WHEEL_RADIUS);

/** At full throttle the box changes up here, with a light foot much earlier. */
const UPSHIFT_RPM = 6300;
const EASY_UPSHIFT_RPM = 2400;
const COAST_DOWNSHIFT_RPM = 1350;
const BRAKE_DOWNSHIFT_RPM = 2300;
/** Kickdown picks the lowest gear that keeps the engine below this, so it never has to shift straight back. */
const KICKDOWN_MAX_RPM = 4900;
/** Engine speed the torque converter allows at full throttle while the car stands. */
const STALL_RPM = 2450;

const UPSHIFT_SECONDS = 0.17;
const DOWNSHIFT_SECONDS = 0.22;
const MIN_SECONDS_IN_GEAR = 0.4;
const LIMITER_CUT_SECONDS = 0.055;

/** Seconds from turning the key until the engine runs by itself, as long as the starter motor recording. */
const CRANK_SECONDS = 0.85;
const START_FLARE_RPM = 1750;

export interface DrivetrainInput {
  /** m/s, in either direction */
  speed: number;
  /** Whatever drives the car, 0..1: the accelerator, or the brake key when it reverses */
  throttle: number;
  brake: number;
  reversing: boolean;
  /** Nothing to push against: wheels off the ground, or waiting for the start */
  neutral: boolean;
  drifting: boolean;
}

export class Drivetrain {
  /** Engine speed in turns per minute; 0 while the starter motor turns it over */
  public rpm = IDLE_RPM;
  /** How hard the engine works, from 0 (dragged along by the car) to 1 (full throttle) */
  public load = 0;
  /** 1..6 forwards, -1 in reverse */
  public gear = 1;

  private cranking = 0;
  private flare = 0;
  private shiftLeft = 0;
  private shiftSeconds = 1;
  private shiftFromRpm = IDLE_RPM;
  private shiftingUp = false;
  private secondsInGear = 1;
  private limiterCut = 0;
  private clock = 0;

  get shifting(): boolean {
    return this.shiftLeft > 0;
  }

  /** Turns the key: the engine is cranked, catches, flares up and settles to idle. */
  startEngine(): void {
    this.rpm = 0;
    this.load = 0;
    this.gear = 1;
    this.cranking = CRANK_SECONDS;
    this.flare = 0;
    this.shiftLeft = 0;
    this.limiterCut = 0;
  }

  update(input: DrivetrainInput, dt: number): void {
    // Frames can be long, but shifts and the limiter need short steps
    const steps = Math.max(1, Math.ceil(dt / 0.01));
    for (let i = 0; i < steps; i++) this.step(input, dt / steps);
  }

  private step(input: DrivetrainInput, dt: number): void {
    this.clock += dt;
    if (this.cranking > 0) {
      this.cranking -= dt;
      if (this.cranking > 0) return;
      this.rpm = IDLE_RPM * 1.1;
      this.flare = 1;
    }
    this.changeGear(input, dt);

    // No engine idles perfectly evenly
    const idle = IDLE_RPM + 9 * Math.sin(this.clock * 1.7) + 6 * Math.sin(this.clock * 4.3);
    // Faster than top gear can go only happens on a rocket, and that should not sound like a stuttering limiter
    const topGear = this.gear === FORWARD_RATIOS.length && !input.neutral;
    const geared = Math.min(this.rpmInGear(this.gear, input.speed), topGear ? LIMITER_RPM - 150 : Infinity);
    const wheelRpm = geared * (input.drifting ? 1.1 + 0.08 * input.throttle : 1);
    let target: number;
    let rise = 15000; // rpm per second
    let fall = 13000;
    if (input.neutral) {
      target = Math.max(idle + (LIMITER_RPM + 400 - idle) * input.throttle, wheelRpm * 0.6);
      rise = 9000;
      fall = 4000;
    } else {
      // The torque converter lets the engine run ahead of the wheels when pulling away
      const stall = idle + (STALL_RPM - idle) * Math.sqrt(input.throttle);
      target = roundedMax(wheelRpm, stall, 260);
    }
    let load = input.throttle;
    if (this.flare > 0) {
      this.flare = Math.max(0, this.flare - dt / 1.3);
      target = Math.max(target, idle + (START_FLARE_RPM - idle) * 1.4 * this.flare ** 2);
      rise = 7000;
      fall = 2600;
      if (this.flare > 0.35) load = Math.max(load, 0.55);
    }

    if (this.limiterCut > 0) {
      this.limiterCut -= dt;
      this.rpm -= 4200 * dt;
      load = 0;
    } else if (this.shiftLeft > 0) {
      this.shiftLeft = Math.max(0, this.shiftLeft - dt);
      const t = 1 - this.shiftLeft / this.shiftSeconds;
      this.rpm = this.shiftFromRpm + (target - this.shiftFromRpm) * t * t * (3 - 2 * t);
      if (this.shiftingUp) {
        load = 0.05; // the ignition cuts out for a moment
      } else {
        // a blip of the throttle brings the engine up to the lower gear
        const blip = Math.min(0.6, Math.max(0, target - this.shiftFromRpm) / 1500);
        load = Math.max(load, blip * Math.sin(Math.PI * t));
      }
    } else {
      const change = (target - this.rpm) * (1 - Math.exp(-dt / 0.045));
      this.rpm += Math.max(-fall * dt, Math.min(rise * dt, change));
    }

    if (this.rpm > LIMITER_RPM) {
      this.rpm = LIMITER_RPM;
      this.limiterCut = LIMITER_CUT_SECONDS;
    }
    this.load += (load - this.load) * (1 - Math.exp(-dt / (load > this.load ? 0.045 : 0.06)));
  }

  private changeGear(input: DrivetrainInput, dt: number): void {
    this.secondsInGear += dt;
    if (input.reversing !== this.gear < 0) {
      this.gear = input.reversing ? -1 : 1;
      this.shiftLeft = 0;
      this.secondsInGear = 0;
      return;
    }
    if (this.gear < 0 || input.neutral || this.shifting || this.secondsInGear < MIN_SECONDS_IN_GEAR) return;

    const { throttle } = input;
    const rpm = this.rpmInGear(this.gear, input.speed);
    const changeUpAt = EASY_UPSHIFT_RPM + (UPSHIFT_RPM - EASY_UPSHIFT_RPM) * throttle;
    if (throttle > 0.05 && rpm > changeUpAt && this.gear < FORWARD_RATIOS.length) {
      this.shiftTo(this.gear + 1);
    } else if (throttle > 0.8) {
      let gear = this.gear;
      while (gear > 1 && this.rpmInGear(gear - 1, input.speed) < KICKDOWN_MAX_RPM) gear--;
      if (gear < this.gear) this.shiftTo(gear);
    } else if (this.gear > 1 && rpm < (input.brake > 0.1 ? BRAKE_DOWNSHIFT_RPM : COAST_DOWNSHIFT_RPM)) {
      this.shiftTo(this.gear - 1);
    }
  }

  private shiftTo(gear: number): void {
    this.shiftingUp = gear > this.gear;
    this.shiftSeconds = this.shiftingUp ? UPSHIFT_SECONDS : DOWNSHIFT_SECONDS;
    this.shiftLeft = this.shiftSeconds;
    this.shiftFromRpm = this.rpm;
    this.gear = gear;
    this.secondsInGear = 0;
  }

  private rpmInGear(gear: number, speed: number): number {
    const ratio = gear < 0 ? REVERSE_RATIO : FORWARD_RATIOS[gear - 1];
    return Math.abs(speed) * RPM_PER_MS * ratio * FINAL_DRIVE;
  }
}

/** The larger of two numbers, with the corner where they meet rounded off. */
function roundedMax(a: number, b: number, width: number): number {
  const apart = Math.min(1, Math.abs(a - b) / width);
  return Math.max(a, b) + width * 0.25 * (1 - apart) ** 2;
}
