import { Painter } from './Painter';

export interface Step {
  seconds: number;
  /** What the picture shows during this step, in English */
  text: string;
  tone: 'plain' | 'good' | 'bad';
}

/** A moving picture: a few steps in a row that start over at the end. */
export interface Scene {
  steps: readonly Step[];
  /** Draws a moment: `k` runs from 0 to 1 within the step, `time` counts the seconds since the start. */
  draw(p: Painter, step: number, k: number, time: number): void;
}

export const step = (seconds: number, text: string, tone: Step['tone'] = 'plain'): Step => ({
  seconds,
  text,
  tone,
});

export const sceneLength = (scene: Scene): number =>
  scene.steps.reduce((sum, s) => sum + s.seconds, 0);

/** Where in a scene a moment falls. */
export function momentOf(scene: Scene, time: number): { step: number; k: number; time: number } {
  const within = time % sceneLength(scene);
  let start = 0;
  let index = 0;
  while (index < scene.steps.length - 1 && within >= start + scene.steps[index].seconds) {
    start += scene.steps[index++].seconds;
  }
  return {
    step: index,
    k: Math.min(1, (within - start) / scene.steps[index].seconds),
    time: within,
  };
}

/** Metres (or anything else) covered so far at a different speed in every step. */
export function covered(scene: Scene, speeds: readonly number[], index: number, k: number): number {
  const before = scene.steps.slice(0, index).reduce((sum, s, i) => sum + s.seconds * speeds[i], 0);
  return before + scene.steps[index].seconds * k * speeds[index];
}
