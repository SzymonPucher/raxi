import { SOUND_RATE } from './bodySounds';

/** Two tones in turn, up and down, or up and down in a hurry */
export const SIREN_KINDS = ['hilo', 'wail', 'yelp'] as const;
export type SirenKind = (typeof SIREN_KINDS)[number];

export interface HeardSiren {
  /** Tells the cars apart */
  id: number;
  kind: SirenKind;
  /** Metres from the listener */
  distance: number;
  /** -1 = left of the listener, 1 = right */
  side: number;
  /** By how many m/s it comes closer */
  approach: number;
}

/** Nobody can tell more of them apart */
const VOICES = 3;
const LOUDEST = 0.125;
const SPEED_OF_SOUND = 343;
/** Seconds until the houses answer */
const ECHO = 0.17;

const TUNES: Record<SirenKind, { seconds: number; pitch: (share: number) => number }> = {
  hilo: { seconds: 1.1, pitch: (t) => (t < 0.5 ? 436 : 582) },
  wail: { seconds: 3.6, pitch: (t) => 620 + 820 * (0.5 - 0.5 * Math.cos(2 * Math.PI * t)) },
  yelp: { seconds: 0.34, pitch: (t) => 640 + 820 * (t < 0.72 ? t / 0.72 : (1 - t) / 0.28) },
};

/** One round of a siren, which goes on without a click when it is played in a loop. */
export function sirenWave(kind: SirenKind): Float32Array {
  const { seconds, pitch } = TUNES[kind];
  const n = Math.round(seconds * SOUND_RATE);
  const phase = new Float64Array(n + 1);
  for (let i = 0; i < n; i++) phase[i + 1] = phase[i] + pitch(i / n) / SOUND_RATE;
  // Ends where it began: after a whole number of waves
  const fit = (2 * Math.PI * Math.round(phase[n])) / phase[n];
  const wave = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const p = phase[i] * fit;
    // A horn loudspeaker
    const horn = Math.sin(p) + 0.6 * Math.sin(2 * p) + 0.42 * Math.sin(3 * p) + 0.2 * Math.sin(4 * p) + 0.14 * Math.sin(5 * p);
    wave[i] = Math.tanh(horn * 0.8);
  }
  return wave;
}

interface Voice {
  id: number;
  kind: SirenKind;
  source: AudioBufferSourceNode;
  tone: BiquadFilterNode;
  pan: StereoPannerNode | null;
  gain: GainNode;
}

/** The sirens of the police cars around, each from where it is. */
export class Sirens {
  private ctx: AudioContext | null = null;
  private out: GainNode | null = null;
  private readonly buffers = new Map<SirenKind, AudioBuffer>();
  private voices: Voice[] = [];

  start(ctx: AudioContext, destination: AudioNode): void {
    if (this.ctx) return;
    this.ctx = ctx;
    this.out = ctx.createGain();
    this.out.connect(destination);
    const echo = ctx.createDelay(1);
    echo.delayTime.value = ECHO;
    const quieter = ctx.createGain();
    quieter.gain.value = 0.28;
    this.out.connect(echo).connect(quieter).connect(destination);
  }

  /** Call every frame with all of them that are on. */
  update(heard: readonly HeardSiren[]): void {
    const { ctx } = this;
    if (!ctx) return;
    const now = ctx.currentTime;
    const nearest = [...heard].sort((a, b) => a.distance - b.distance).slice(0, VOICES);
    this.voices = this.voices.filter((voice) => {
      if (nearest.some(({ id, kind }) => id === voice.id && kind === voice.kind)) return true;
      voice.gain.gain.setTargetAtTime(0, now, 0.07);
      voice.source.stop(now + 0.5);
      return false;
    });
    nearest.forEach((siren, i) => {
      const voice = this.voices.find(({ id }) => id === siren.id) ?? this.begin(siren);
      // The one right behind is loud enough, the others are only heard in the background
      const volume = (LOUDEST / (1 + (siren.distance / 26) ** 1.5)) * (i === 0 ? 1 : 0.6);
      voice.gain.gain.setTargetAtTime(volume, now, 0.12);
      voice.tone.frequency.setTargetAtTime(700 + 4200 / (1 + siren.distance / 28), now, 0.12);
      voice.pan?.pan.setTargetAtTime(Math.max(-1, Math.min(1, siren.side)) * 0.65, now, 0.1);
      const doppler = Math.max(0.85, Math.min(1.18, 1 + siren.approach / SPEED_OF_SOUND));
      voice.source.playbackRate.setTargetAtTime(doppler, now, 0.15);
    });
  }

  private begin({ id, kind }: HeardSiren): Voice {
    const ctx = this.ctx!;
    let buffer = this.buffers.get(kind);
    if (!buffer) {
      const wave = sirenWave(kind);
      buffer = ctx.createBuffer(1, wave.length, SOUND_RATE);
      buffer.getChannelData(0).set(wave);
      this.buffers.set(kind, buffer);
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    const tone = ctx.createBiquadFilter();
    tone.type = 'lowpass';
    const gain = ctx.createGain();
    gain.gain.value = 0;
    const pan = typeof ctx.createStereoPanner === 'function' ? ctx.createStereoPanner() : null;
    source.connect(tone).connect(gain);
    if (pan) gain.connect(pan).connect(this.out!);
    else gain.connect(this.out!);
    // Not all of them in step
    source.start(ctx.currentTime, Math.random() * buffer.duration);
    const voice = { id, kind, source, tone, pan, gain };
    this.voices.push(voice);
    return voice;
  }
}
