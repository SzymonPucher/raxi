import { describe, expect, it, vi } from 'vitest';
import { AutoGas } from '../src/input/AutoGas';
import { PadCircle, ThumbPress, padZoneAt } from '../src/input/ThumbPad';
import { shapeTouchSteer } from '../src/input/TouchDevice';

// The layout of .touch-pad in styles.css
const circles: PadCircle[] = [
  { zone: 'gas', x: 140, y: 150, radius: 44 },
  { zone: 'brake', x: 52, y: 158, radius: 36 },
  { zone: 'drift', x: 152, y: 66, radius: 32 },
  { zone: 'horn', x: 154, y: 6, radius: 24 },
  { zone: 'power1', x: 32, y: 76, radius: 30 },
  { zone: 'power2', x: 84, y: 30, radius: 30 },
];
const at = (zone: string) => circles.find((c) => c.zone === zone)!;

function press(zone: 'gas' | 'brake' | 'drift' | 'horn') {
  const fire = vi.fn();
  const thumb = new ThumbPress(at(zone).x, at(zone).y, zone, fire);
  const slide = (to: string) => thumb.moveTo(at(to).x, at(to).y, circles);
  return { thumb, slide, fire };
}

describe('padZoneAt', () => {
  it('takes the nearest button within the margin', () => {
    expect(padZoneAt(140, 150, circles)).toBe('gas');
    expect(padZoneAt(184, 194, circles)).toBeNull();
    expect(padZoneAt(184, 194, circles, 20)).toBe('gas');
    expect(padZoneAt(-60, 0, circles, 20)).toBeNull();
  });
});

describe('ThumbPress', () => {
  it('swaps gas and brake', () => {
    const { thumb, slide } = press('gas');
    slide('brake');
    expect(thumb.pedal).toBe('brake');
    slide('gas');
    expect(thumb.pedal).toBe('gas');
  });

  it('keeps the gas down in a drift that starts from the gas, and ends the drift on the way back', () => {
    const { thumb, slide } = press('gas');
    slide('drift');
    expect([thumb.pedal, thumb.drift]).toEqual(['gas', true]);
    slide('gas');
    expect([thumb.pedal, thumb.drift]).toEqual(['gas', false]);
  });

  it('drifts without gas when pressed directly', () => {
    const { thumb } = press('drift');
    expect([thumb.pedal, thumb.drift]).toEqual([null, true]);
  });

  it.each([
    ['power1', 0],
    ['power2', 1],
  ])('fires only %s once in one fast swipe from the gas, which stays down', (zone, slot) => {
    const { thumb, slide, fire } = press('gas');
    slide(zone);
    expect(fire.mock.calls).toEqual([[slot]]);
    expect([thumb.pedal, thumb.drift]).toEqual(['gas', false]);
  });

  it('sounds the horn at once when pressed, and only after a rest when slid onto from the gas', () => {
    expect(press('horn').thumb.horn).toBe(true);
    const { thumb, slide } = press('gas');
    slide('horn');
    thumb.tick(0.05);
    expect([thumb.horn, thumb.pedal]).toEqual([false, 'gas']);
    thumb.tick(0.1);
    expect([thumb.horn, thumb.pedal]).toEqual([true, 'gas']);
    slide('power1');
    expect([thumb.horn, thumb.pedal]).toEqual([false, 'gas']);
  });

  it('keeps the horn clear of every way between the gas, the brake and the powers', () => {
    const horn = at('horn');
    const stops = ['gas', 'brake', 'power1', 'power2'].map(at);
    for (const a of stops) {
      for (const b of stops) {
        for (let t = 0; t <= 1; t += 0.05) {
          const gap = Math.hypot(a.x + (b.x - a.x) * t - horn.x, a.y + (b.y - a.y) * t - horn.y) - horn.radius;
          expect(gap).toBeGreaterThan(20);
        }
      }
    }
  });

  it('holds the last button between two buttons', () => {
    const { thumb } = press('gas');
    thumb.moveTo(140, 101, circles);
    expect([thumb.pedal, thumb.drift]).toEqual(['gas', false]);
  });
});

describe('shapeTouchSteer', () => {
  it('softens small corrections, keeps full lock and the direction', () => {
    for (const sensitivity of [0.5, 1, 1.5]) {
      expect(shapeTouchSteer(1, sensitivity)).toBe(1);
      expect(shapeTouchSteer(-1, sensitivity)).toBe(-1);
      expect(shapeTouchSteer(0, sensitivity)).toBe(0);
    }
    expect(shapeTouchSteer(0.3, 1)).toBeLessThan(0.3);
    expect(shapeTouchSteer(0.3, 0.5)).toBeLessThan(shapeTouchSteer(0.3, 1));
    expect(shapeTouchSteer(-0.3, 1.5)).toBeCloseTo(-0.3);
  });
});

describe('AutoGas', () => {
  it('does nothing unless it is switched on', () => {
    expect(new AutoGas().update(0, 0, 10)).toBe(false);
  });

  it('gives way to the brake and drives on after slowing down', () => {
    const auto = new AutoGas();
    auto.enabled = true;
    expect(auto.update(0, 0, 0)).toBe(true);
    expect(auto.update(0, 1, 15)).toBe(false);
    expect(auto.update(0, 0, 12)).toBe(true);
  });

  it('waits after a stop until the gas is tapped', () => {
    const auto = new AutoGas();
    auto.enabled = true;
    auto.update(0, 1, 2);
    expect(auto.update(0, 0, 0)).toBe(false);
    auto.update(1, 0, 0);
    expect(auto.update(0, 0, 1)).toBe(true);
  });
});
