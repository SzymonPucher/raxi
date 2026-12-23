import type { Blow } from '../traffic/Casualties';
import { BODY_SOUNDS, SOUND_RATE, BodySound, bodySound, variantsOf } from './bodySounds';

/** Two of the same sound closer together than this, in seconds, are heard as one. */
const APART = 0.045;
/** A body that slides slower than this many m/s makes no noise. */
const SILENT_PACE = 0.8;

/** How a person sounds against the taxi, the road and a wheel. */
export class ImpactSounds {
  private ctx: AudioContext | null = null;
  private out: GainNode | null = null;
  private readonly buffers = new Map<BodySound, AudioBuffer[]>();
  private readonly last = new Map<BodySound, { at: number; gain: number }>();
  private scrape: { source: AudioBufferSourceNode; gain: GainNode } | null = null;

  start(ctx: AudioContext, destination: AudioNode): void {
    if (this.ctx) return;
    this.ctx = ctx;
    this.out = ctx.createGain();
    this.out.connect(destination);
  }

  /** Makes the sounds, which takes a moment. Later calls are free. */
  prepare(): void {
    if (!this.ctx || this.buffers.size > 0) return;
    for (const kind of BODY_SOUNDS) {
      const variants = Array.from({ length: variantsOf(kind) }, (_, i) => {
        const wave = bodySound(kind, i);
        const buffer = this.ctx!.createBuffer(1, wave.length, SOUND_RATE);
        buffer.getChannelData(0).set(wave);
        return buffer;
      });
      this.buffers.set(kind, variants);
    }
  }

  /**
   * A part of someone's body hits something.
   * @param distance from the listener in metres
   * @param side -1 = left of the listener, 1 = right
   */
  strike({ by, force, tore }: Pick<Blow, 'by' | 'force' | 'tore'>, distance = 0, side = 0): void {
    const near = 1 / (1 + distance / 8);
    const hard = Math.min(1.2, Math.max(0.05, (force - 2) / 21));
    const play = (kind: BodySound, gain: number, pitch = 1, delay = 0) => this.play(kind, gain * near, pitch, delay, side);
    switch (by) {
      case 'taxi':
      case 'traffic':
        play('panel', 0.16 + hard * 0.66, 1.08 - hard * 0.16);
        play('thud', 0.12 + hard * 0.42);
        if (force > 7) play('crunch', Math.min(0.3, (force - 7) * 0.018), 1, 0.004);
        if (tore) play('squelch', 0.34, 1.15, 0.01);
        break;
      case 'wheel':
        play('thud', 0.34 + hard * 0.3, 0.74);
        play('squelch', 0.16 + hard * 0.2, 1, 0.012);
        play('crunch', 0.1 + hard * 0.18, 0.8, 0.02);
        break;
      default:
        play('thud', 0.06 + hard * 0.46);
        if (force > 9) play('crunch', Math.min(0.18, (force - 9) * 0.014), 0.92, 0.004);
    }
  }

  private play(kind: BodySound, gain: number, pitch: number, delay: number, side: number): void {
    const { ctx, out } = this;
    if (!ctx || !out || gain < 0.01) return;
    this.prepare();
    const last = this.last.get(kind);
    if (last && ctx.currentTime - last.at < APART && gain < last.gain * 1.6) return;
    this.last.set(kind, { at: ctx.currentTime, gain });
    const variants = this.buffers.get(kind)!;
    const source = ctx.createBufferSource();
    source.buffer = variants[Math.floor(Math.random() * variants.length)];
    source.playbackRate.value = pitch * (0.94 + Math.random() * 0.12);
    const volume = ctx.createGain();
    volume.gain.value = gain;
    source.connect(volume);
    if (Math.abs(side) > 0.05 && typeof ctx.createStereoPanner === 'function') {
      const pan = ctx.createStereoPanner();
      pan.pan.value = side * 0.7;
      volume.connect(pan).connect(out);
    } else volume.connect(out);
    source.start(ctx.currentTime + delay);
  }

  /** Call every step with how fast the loudest body slides over the road, in m/s; 0 = none does. */
  slide(pace: number, distance = 0): void {
    const { ctx, out } = this;
    if (!ctx || !out) return;
    const volume = pace < SILENT_PACE ? 0 : Math.min(0.24, (pace - SILENT_PACE) * 0.03) / (1 + distance / 8);
    if (!this.scrape) {
      if (volume < 0.01) return;
      this.prepare();
      const source = ctx.createBufferSource();
      source.buffer = this.buffers.get('scrape')![0];
      source.loop = true;
      const gain = ctx.createGain();
      gain.gain.value = 0;
      source.connect(gain).connect(out);
      source.start();
      this.scrape = { source, gain };
    }
    const { source, gain } = this.scrape;
    gain.gain.setTargetAtTime(volume, ctx.currentTime, 0.04);
    source.playbackRate.setTargetAtTime(0.7 + Math.min(0.7, pace * 0.05), ctx.currentTime, 0.08);
    if (volume === 0) {
      source.stop(ctx.currentTime + 0.3);
      this.scrape = null;
    }
  }
}
