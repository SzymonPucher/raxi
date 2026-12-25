import { afterEach, describe, expect, it } from 'vitest';
import { setLanguage } from '../src/i18n';
import { Painter } from '../src/ui/howto/Painter';
import { Scene, covered, momentOf, sceneLength, step } from '../src/ui/howto/Scene';
import { TOPICS } from '../src/ui/howto/topics';

/** Takes every drawing command, and keeps the texts. */
function sketchbook(): { painter: Painter; written: string[] } {
  const written: string[] = [];
  const context = new Proxy({} as Record<string, unknown>, {
    get: (target, name: string) => {
      if (name in target) return target[name];
      if (name === 'measureText') return () => ({ width: 50 });
      return (...args: unknown[]) => {
        if (name === 'fillText') written.push(String(args[0]));
        for (const arg of args)
          if (typeof arg === 'number') expect(Number.isFinite(arg), name).toBe(true);
      };
    },
  });
  return { painter: new Painter(context as unknown as CanvasRenderingContext2D), written };
}

describe('How to play', () => {
  afterEach(() => setLanguage('en'));

  const scenes = TOPICS.flatMap(({ id, variants }) =>
    variants.map((v) => ({ name: `${id} ${v.id}`, scene: v.scene }))
  );

  it('finds the step a moment falls into, and starts over at the end', () => {
    const scene: Scene = { steps: [step(2, 'a'), step(3, 'b')], draw: () => {} };
    expect(sceneLength(scene)).toBe(5);
    expect(momentOf(scene, 1)).toMatchObject({ step: 0, k: 0.5 });
    expect(momentOf(scene, 2)).toMatchObject({ step: 1, k: 0 });
    expect(momentOf(scene, 6)).toMatchObject({ step: 0, k: 0.5 });
    expect(covered(scene, [10, 100], 1, 0.5)).toBe(20 + 150);
  });

  it('draws every picture from start to end', () => {
    for (const { name, scene } of scenes) {
      const { painter } = sketchbook();
      for (let time = 0; time < sceneLength(scene); time += 0.1) {
        const moment = momentOf(scene, time);
        expect(
          () => scene.draw(painter, moment.step, moment.k, moment.time),
          `${name} at ${time}`
        ).not.toThrow();
      }
    }
  });

  it('gives every topic something to remember, with all values filled in', () => {
    for (const language of ['en', 'pl'] as const) {
      setLanguage(language);
      for (const { id, points, variants } of TOPICS) {
        for (const variant of variants) {
          const all = [...points(), ...(variant.points?.() ?? [])];
          expect(all.length, id).toBeGreaterThan(2);
          for (const point of all) expect(point).not.toMatch(/\{|undefined|NaN/);
        }
      }
    }
  });
});
