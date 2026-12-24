import { describe, expect, it } from 'vitest';
import { computeTouchSteerFromSlider } from '../src/input/TouchDevice';

describe('computeTouchSteerFromSlider', () => {
  const trackLeft = 12;
  const trackWidth = 156;
  const thumbWidth = 36;
  const centerX = trackLeft + trackWidth / 2; // 90

  it('keeps wheels straight (0) in the center and within the small center deadzone', () => {
    expect(computeTouchSteerFromSlider(centerX, trackLeft, trackWidth, thumbWidth)).toBe(0);
    expect(computeTouchSteerFromSlider(centerX + 2, trackLeft, trackWidth, thumbWidth)).toBe(0);
    expect(computeTouchSteerFromSlider(centerX - 2, trackLeft, trackWidth, thumbWidth)).toBe(0);
  });

  it('goes straight up to 9 px from the center, then starts to steer gently', () => {
    for (const side of [-1, 1]) {
      expect(computeTouchSteerFromSlider(centerX + side * 9, trackLeft, trackWidth, thumbWidth)).toBe(0);
      const justOutside = computeTouchSteerFromSlider(centerX + side * 11, trackLeft, trackWidth, thumbWidth);
      expect(Math.sign(justOutside)).toBe(side);
      expect(Math.abs(justOutside)).toBeLessThan(0.05);
    }
  });

  it('steers left (negative) when sliding left and clamps at -1 at the left stop', () => {
    const midLeft = computeTouchSteerFromSlider(centerX - 30, trackLeft, trackWidth, thumbWidth);
    expect(midLeft).toBeLessThan(0);
    expect(midLeft).toBeGreaterThan(-1);

    // At left thumb stop (trackLeft + thumbWidth/2 = 30) and beyond
    expect(computeTouchSteerFromSlider(trackLeft + thumbWidth / 2, trackLeft, trackWidth, thumbWidth)).toBe(-1);
    expect(computeTouchSteerFromSlider(trackLeft - 20, trackLeft, trackWidth, thumbWidth)).toBe(-1);
  });

  it('steers right (positive) when sliding right and clamps at +1 at the right stop', () => {
    const midRight = computeTouchSteerFromSlider(centerX + 30, trackLeft, trackWidth, thumbWidth);
    expect(midRight).toBeGreaterThan(0);
    expect(midRight).toBeLessThan(1);

    // At right thumb stop (trackLeft + trackWidth - thumbWidth/2 = 150) and beyond
    expect(
      computeTouchSteerFromSlider(trackLeft + trackWidth - thumbWidth / 2, trackLeft, trackWidth, thumbWidth)
    ).toBe(1);
    expect(computeTouchSteerFromSlider(trackLeft + trackWidth + 40, trackLeft, trackWidth, thumbWidth)).toBe(1);
  });

  it('is symmetric for equal left and right displacements from center', () => {
    const left = computeTouchSteerFromSlider(centerX - 25, trackLeft, trackWidth, thumbWidth);
    const right = computeTouchSteerFromSlider(centerX + 25, trackLeft, trackWidth, thumbWidth);
    expect(left).toBeCloseTo(-right, 6);
  });
});
