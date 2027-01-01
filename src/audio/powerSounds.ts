import { PowerSound } from '../powers/PowerTypes';

export interface SoundTools {
  tone(from: number, to: number, seconds: number, type?: OscillatorType, gain?: number, delay?: number): void;
  noise(seconds: number, frequency: number, gain: number, type?: BiquadFilterType, delay?: number, q?: number): void;
  /** How many of the same sound were played in quick succession before this one */
  streak: number;
}

const SEMITONE = 2 ** (1 / 12);

/** Two-tone horn of a Polish patrol car, for as long as Borrowed Siren lasts. */
function siren({ tone }: SoundTools): void {
  for (let i = 0; i < 12; i++) {
    const f = i % 2 ? 588 : 441;
    tone(f, f, 0.5, 'square', 0.075, i * 0.5);
    tone(f * 1.005, f * 1.005, 0.5, 'sawtooth', 0.05, i * 0.5);
  }
}

/** Every sound is put together from tones and filtered noise when it is needed. */
export const POWER_SOUNDS: Record<PowerSound, (tools: SoundTools) => void> = {
  coin: ({ tone, streak }) => {
    const f = 988 * SEMITONE ** Math.min(12, streak);
    tone(f, f, 0.06, 'square', 0.07);
    tone(f * 1.335, f * 1.335, 0.24, 'square', 0.07, 0.055);
  },
  cash: ({ tone, noise }) => {
    noise(0.05, 2600, 0.12);
    tone(1046, 1046, 0.09, 'square', 0.1, 0.05);
    tone(1568, 1568, 0.26, 'triangle', 0.2, 0.12);
  },
  pop: ({ tone, noise }) => {
    for (let i = 0; i < 5; i++) {
      const delay = i * 0.045 + Math.random() * 0.02;
      tone(320 + Math.random() * 260, 1200, 0.05, 'sine', 0.2, delay);
      noise(0.03, 3200, 0.14, 'highpass', delay);
    }
  },
  quack: ({ tone, noise }) => {
    for (const [delay, f] of [
      [0, 430],
      [0.15, 385],
    ]) {
      tone(f, f * 0.68, 0.12, 'sawtooth', 0.15, delay);
      tone(f * 2.6, f * 1.9, 0.1, 'square', 0.05, delay);
      noise(0.08, 1100, 0.08, 'bandpass', delay, 5);
    }
  },
  bell: ({ tone }) => {
    for (const delay of [0, 0.32, 0.64]) {
      tone(932, 930, 0.9, 'sine', 0.14, delay);
      tone(932 * 2.41, 932 * 2.4, 0.5, 'sine', 0.065, delay);
      tone(932 * 3.9, 932 * 3.88, 0.22, 'triangle', 0.035, delay);
    }
  },
  lever: ({ tone, noise }) => {
    noise(0.09, 420, 0.3);
    tone(190, 90, 0.12, 'square', 0.12);
    // The reels tick, slower and slower
    let at = 0.12;
    for (let i = 0; i < 16; i++) {
      tone(1300 + (i % 3) * 180, 900, 0.022, 'square', 0.045, at);
      at += 0.05 + i * 0.005;
    }
  },
  jackpot: ({ tone }) => {
    [0, 4, 7, 12, 7, 12, 16, 19].forEach((step, i) => {
      const f = 523 * SEMITONE ** step;
      tone(f, f, 0.16, 'square', 0.1, i * 0.09);
      tone(f * 2, f * 2, 0.2, 'triangle', 0.1, i * 0.09);
    });
    for (let i = 0; i < 14; i++) tone(2000 + Math.random() * 1600, 2600, 0.05, 'triangle', 0.07, 0.6 + i * 0.05);
  },
  camera: ({ tone, noise }) => {
    noise(0.03, 4200, 0.2, 'highpass');
    noise(0.05, 2400, 0.16, 'bandpass', 0.07, 2);
    tone(2600, 7200, 0.5, 'sine', 0.03, 0.12);
  },
  clank: ({ tone, noise }) => {
    noise(0.04, 1800, 0.22, 'bandpass', 0, 3);
    tone(523, 518, 0.32, 'triangle', 0.13);
    tone(523 * 2.76, 523 * 2.74, 0.2, 'sine', 0.07);
    tone(523 * 5.4, 523 * 5.3, 0.09, 'sine', 0.04);
  },
  swish: ({ noise }) => {
    noise(0.22, 1500, 0.2, 'bandpass', 0, 1.5);
    noise(0.16, 3600, 0.12, 'bandpass', 0.06, 2);
  },
  sizzle: ({ noise, tone }) => {
    noise(0.9, 5200, 0.13, 'highpass');
    for (let i = 0; i < 9; i++) noise(0.03, 2600 + Math.random() * 2600, 0.16, 'bandpass', Math.random() * 0.8, 6);
    tone(90, 220, 0.5, 'sawtooth', 0.07);
  },
  boing: ({ tone }) => {
    for (let i = 0; i < 4; i++) tone(170 + i * 34, 330 + i * 44, 0.1, 'triangle', 0.2 - i * 0.04, i * 0.09);
  },
  meow: ({ tone }) => {
    tone(520, 880, 0.16, 'sawtooth', 0.08);
    tone(880, 470, 0.34, 'sawtooth', 0.08, 0.15);
    tone(1040, 1760, 0.16, 'sine', 0.05);
    tone(1760, 940, 0.34, 'sine', 0.05, 0.15);
  },
  page: ({ noise, tone }) => {
    noise(0.2, 2800, 0.16, 'bandpass', 0, 1);
    [0, 4, 7, 12].forEach((step, i) => tone(659 * SEMITONE ** step, 659 * SEMITONE ** step, 0.3, 'triangle', 0.12, 0.14 + i * 0.09));
  },
  hiss: ({ noise }) => {
    noise(0.14, 800, 0.34, 'bandpass', 0, 1.2);
    for (let i = 0; i < 6; i++) noise(0.75, 2900 - i * 260, 0.17 - i * 0.016, 'bandpass', 0.04 + i * 0.45, 0.7);
  },
  splat: ({ tone, noise }) => {
    // Glug, glug, and a wet slap on the asphalt
    [150, 185, 225].forEach((f, i) => tone(f, f * 2.4, 0.09, 'sine', 0.24, i * 0.1));
    noise(0.26, 520, 0.34, 'lowpass', 0.28);
    noise(0.14, 1500, 0.16, 'bandpass', 0.3, 2);
  },
  zap: ({ tone, noise }) => {
    noise(0.22, 3800, 0.26, 'highpass');
    noise(0.12, 900, 0.3);
    tone(1900, 90, 0.2, 'sawtooth', 0.16);
    tone(1300, 60, 0.26, 'square', 0.08, 0.05);
  },
  spring: ({ tone }) => {
    for (let i = 0; i < 7; i++) {
      const f = 210 + i * 34;
      tone(i % 2 ? f * 1.7 : f, i % 2 ? f : f * 1.7, 0.055, 'triangle', 0.24 - i * 0.026, i * 0.05);
    }
  },
  ding: ({ tone }) => {
    tone(1568, 1566, 0.55, 'sine', 0.2);
    tone(3136, 3130, 0.3, 'sine', 0.08);
    tone(4180, 4170, 0.12, 'triangle', 0.05);
  },
  whoosh: ({ noise }) => {
    [500, 900, 1500, 2300, 1400].forEach((f, i) => noise(0.2, f, 0.42, 'bandpass', i * 0.055, 1.4));
  },
  tape: ({ noise }) => {
    for (let i = 0; i < 6; i++) noise(0.07, 1700 + i * 330, 0.16, 'highpass', i * 0.045);
  },
  crunch: ({ tone, noise }) => {
    tone(150, 38, 0.22, 'sawtooth', 0.26);
    noise(0.2, 700, 0.34);
    noise(0.12, 2600, 0.16, 'highpass', 0.04);
  },
  chomp: ({ tone, noise }) => {
    for (const delay of [0, 0.16]) {
      noise(0.05, 1500, 0.3, 'bandpass', delay);
      tone(210, 80, 0.07, 'square', 0.16, delay);
    }
  },
  boom: ({ tone, noise }) => {
    tone(135, 26, 0.7, 'sine', 0.34);
    tone(90, 30, 0.4, 'sawtooth', 0.13);
    noise(0.55, 260, 0.3, 'lowpass');
    noise(0.16, 1800, 0.14);
  },
  freeze: ({ tone, noise }) => {
    noise(0.5, 5200, 0.12, 'highpass');
    for (let i = 0; i < 8; i++) tone(3400 - i * 250 + Math.random() * 200, 2600 - i * 230, 0.12, 'sine', 0.08, i * 0.035);
    noise(0.07, 2400, 0.22, 'bandpass', 0.02);
  },
  alarm: ({ tone }) => {
    for (const delay of [0, 0.09, 0.18, 0.42, 0.51, 0.6]) tone(1960, 1960, 0.055, 'square', 0.16, delay);
  },
  hydraulics: ({ tone, noise }) => {
    noise(0.3, 4200, 0.2, 'highpass');
    noise(0.16, 700, 0.22);
    tone(85, 300, 0.2, 'sawtooth', 0.11);
    tone(120, 40, 0.18, 'sine', 0.34);
  },
  siren,
  rocket: ({ tone, noise }) => {
    tone(60, 180, 0.9, 'sawtooth', 0.16);
    for (let i = 0; i < 8; i++) {
      noise(0.75, 380 + i * 35, 0.34, 'lowpass', i * 0.3);
      noise(0.5, 1900, 0.1, 'bandpass', i * 0.3);
    }
  },
  roll: ({ tone, noise }) => {
    tone(70, 48, 0.4, 'sine', 0.36);
    for (let i = 0; i < 9; i++) noise(0.45, 170 + (i % 2) * 40, 0.3, 'lowpass', i * 0.26);
  },
};
