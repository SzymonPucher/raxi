import { describe, expect, it } from 'vitest';
import { AdaptiveResolution } from '../src/core/AdaptiveResolution';

/** Drives for some seconds with frames that take as long as `frame` says for the current scale. */
function drive(adaptive: AdaptiveResolution, seconds: number, frame: (scale: number, n: number) => number): Set<number> {
  const seen = new Set([adaptive.scale]);
  let n = 0;
  for (let t = 0; t < seconds; ) {
    const dt = frame(adaptive.scale, n++);
    adaptive.update(dt);
    seen.add(adaptive.scale);
    t += dt;
  }
  return seen;
}

describe('Adaptive resolution', () => {
  it('leaves a quick game alone, single hitches included', () => {
    const adaptive = new AdaptiveResolution();
    expect([...drive(adaptive, 60, (_, n) => (n % 40 === 0 ? 0.1 : 1 / 60))]).toEqual([1]);
  });

  it('softens the picture only as far as it takes', () => {
    const adaptive = new AdaptiveResolution();
    // All of the time goes into pixels: 40 frames a second at full resolution, 50 and more from 0.8 on
    drive(adaptive, 10, (scale) => 0.025 * scale ** 2);
    expect(adaptive.scale).toBe(0.8);
  });

  it('gets sharp again once there is time to spare', () => {
    const adaptive = new AdaptiveResolution();
    drive(adaptive, 10, (scale) => 0.03 * scale);
    expect(adaptive.scale).toBeLessThan(1);
    drive(adaptive, 80, () => 1 / 60);
    expect(adaptive.scale).toBe(1);
  });

  it('gives the pixels back when they are not what is slow', () => {
    const adaptive = new AdaptiveResolution();
    drive(adaptive, 12, () => 1 / 30);
    expect(adaptive.scale).toBe(1);
    expect([...drive(adaptive, 45, () => 1 / 30)]).toEqual([1]);
  });

  it('tries a sharper picture less and less often when it is too slow', () => {
    const adaptive = new AdaptiveResolution();
    const slowWhenSharp = (scale: number): number => (scale > 0.85 ? 0.022 : 0.016);
    let changes = 0;
    let last = adaptive.scale;
    const count = (seconds: number): number => {
      changes = 0;
      drive(adaptive, seconds, (scale) => {
        if (scale !== last) changes++;
        last = scale;
        return slowWhenSharp(scale);
      });
      return changes;
    };
    const early = count(120);
    count(240);
    expect(count(120)).toBeLessThan(early);
  });
});
