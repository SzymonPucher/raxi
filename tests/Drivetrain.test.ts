import { describe, expect, it } from 'vitest';
import { Drivetrain, IDLE_RPM, LIMITER_RPM, type DrivetrainInput } from '../src/audio/Drivetrain';

const DT = 1 / 60;
const STANDING: DrivetrainInput = {
  speed: 0,
  throttle: 0,
  brake: 0,
  reversing: false,
  neutral: false,
  drifting: false,
};

/** Runs for some seconds; `input` may depend on the time. Returns what each frame looked like. */
function run(drivetrain: Drivetrain, seconds: number, input: (t: number) => Partial<DrivetrainInput>, dt = DT) {
  const frames: { t: number; rpm: number; load: number; gear: number }[] = [];
  for (let t = 0; t < seconds; t += dt) {
    drivetrain.update({ ...STANDING, ...input(t) }, dt);
    frames.push({ t, rpm: drivetrain.rpm, load: drivetrain.load, gear: drivetrain.gear });
  }
  return frames;
}

/** About how the taxi accelerates: 0-100 km/h in five seconds, 200 km/h in fifteen. */
const fullThrottle = (t: number) => ({ speed: 63 * (1 - Math.exp(-t / 8.6)), throttle: 1 });

describe('Drivetrain', () => {
  it('cranks, catches, flares up and settles to idle', () => {
    const drivetrain = new Drivetrain();
    drivetrain.startEngine();
    const frames = run(drivetrain, 3, () => ({}));
    const caught = frames.findIndex((f) => f.rpm > 0);
    expect(frames[caught].t).toBeGreaterThan(0.6);
    expect(frames[caught].t).toBeLessThan(1.1);
    expect(Math.max(...frames.map((f) => f.rpm))).toBeGreaterThan(1400);
    expect(frames.at(-1)!.rpm).toBeGreaterThan(IDLE_RPM - 30);
    expect(frames.at(-1)!.rpm).toBeLessThan(IDLE_RPM + 30);
    expect(frames.at(-1)!.load).toBeLessThan(0.05);
  });

  it('goes up through the gears at full throttle, and the revs drop with every change', () => {
    const frames = run(new Drivetrain(), 15, fullThrottle);
    const gears = [...new Set(frames.map((f) => f.gear))];
    expect(gears).toEqual([1, 2, 3, 4]);
    for (const gear of [2, 3, 4]) {
      const change = frames.findIndex((f) => f.gear === gear);
      expect(frames[change - 1].rpm).toBeGreaterThan(5500);
      const after = frames.slice(change, change + 20);
      expect(after.at(-1)!.rpm).toBeLessThan(frames[change - 1].rpm - 1000);
      // The pull stops for a moment
      expect(Math.min(...after.map((f) => f.load))).toBeLessThan(0.3);
    }
    expect(Math.max(...frames.map((f) => f.rpm))).toBeLessThanOrEqual(LIMITER_RPM);
  });

  it('changes up early with a light foot', () => {
    const frames = run(new Drivetrain(), 10, (t) => ({ speed: 1.5 * t, throttle: 0.2 }));
    const change = frames.findIndex((f) => f.gear === 2);
    expect(change).toBeGreaterThan(0);
    expect(Math.max(...frames.slice(0, change).map((f) => f.rpm))).toBeLessThan(3600);
  });

  it('holds the gear when lifting off, and works down through the gears when braking to a stop', () => {
    const drivetrain = new Drivetrain();
    run(drivetrain, 6, fullThrottle);
    const gear = drivetrain.gear;
    const lift = run(drivetrain, 1, () => ({ speed: fullThrottle(6).speed }));
    expect(lift.at(-1)!.gear).toBe(gear);
    expect(lift.at(-1)!.load).toBeLessThan(0.05);

    const stop = run(drivetrain, 3, (t) => ({ speed: Math.max(0, 37 - 18 * t), brake: 1 }));
    expect(stop.at(-1)!.gear).toBe(1);
    expect(stop.at(-1)!.rpm).toBeLessThan(IDLE_RPM + 40);
  });

  it('kicks down without shifting straight back up', () => {
    const drivetrain = new Drivetrain();
    run(drivetrain, 12, (t) => ({ speed: Math.min(22, 3 * t), throttle: 0.2 }));
    const cruising = drivetrain.gear;
    expect(cruising).toBeGreaterThan(3);
    const frames = run(drivetrain, 1, (t) => ({ speed: 22 + 5 * t, throttle: 1 }));
    expect(frames.at(-1)!.gear).toBeLessThan(cruising);
    expect(new Set(frames.map((f) => f.gear)).size).toBe(1);
    expect(frames.at(-1)!.rpm).toBeGreaterThan(3500);
  });

  it('pulls evenly at the speed of a rocket, instead of stuttering at the limiter in top gear', () => {
    const drivetrain = new Drivetrain();
    run(drivetrain, 8, (t) => ({ speed: 14 * t, throttle: 1 }));
    const frames = run(drivetrain, 2, () => ({ speed: 150, throttle: 1 }));
    expect(frames.at(-1)!.gear).toBe(6);
    for (const f of frames) {
      expect(f.rpm).toBeLessThan(LIMITER_RPM);
      expect(f.load).toBeGreaterThan(0.95);
    }
  });

  it('revs into the limiter with nothing to push against, and falls back to idle', () => {
    const drivetrain = new Drivetrain();
    const frames = run(drivetrain, 2, () => ({ throttle: 1, neutral: true }));
    const settled = frames.filter((f) => f.t > 1);
    expect(Math.max(...settled.map((f) => f.rpm))).toBeGreaterThan(LIMITER_RPM - 100);
    expect(Math.min(...settled.map((f) => f.rpm))).toBeLessThan(LIMITER_RPM - 150);
    expect(Math.min(...settled.map((f) => f.load))).toBeLessThan(0.5);
    expect(run(drivetrain, 2, () => ({ neutral: true })).at(-1)!.rpm).toBeLessThan(IDLE_RPM + 40);
  });

  it('has one reverse gear', () => {
    const drivetrain = new Drivetrain();
    const frames = run(drivetrain, 3, (t) => ({ speed: Math.min(9, 5 * t), throttle: 1, reversing: true }));
    expect(new Set(frames.map((f) => f.gear))).toEqual(new Set([-1]));
    expect(frames.at(-1)!.rpm).toBeGreaterThan(3000);
    expect(frames.at(-1)!.rpm).toBeLessThan(LIMITER_RPM);
    drivetrain.update({ ...STANDING, throttle: 1 }, DT);
    expect(drivetrain.gear).toBe(1);
  });

  it('sounds the same at any frame rate', () => {
    const smooth = run(new Drivetrain(), 5, fullThrottle, 1 / 144).at(-1)!;
    const choppy = run(new Drivetrain(), 5, fullThrottle, 1 / 15).at(-1)!;
    expect(choppy.gear).toBe(smooth.gear);
    expect(Math.abs(choppy.rpm - smooth.rpm)).toBeLessThan(150);
  });
});
