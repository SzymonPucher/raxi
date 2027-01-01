import { describe, expect, it } from 'vitest';
import { SIREN_KINDS, Sirens, sirenWave, type HeardSiren } from '../src/audio/Sirens';

/** An audio parameter which is at once where it is told to go */
class Param {
  value = 0;
  setTargetAtTime(value: number): void {
    this.value = value;
  }
}

class Node {
  readonly gain = new Param();
  readonly frequency = new Param();
  readonly delayTime = new Param();
  readonly playbackRate = new Param();
  readonly pan = new Param();
  buffer: { duration: number } | null = null;
  loop = false;
  started = false;
  stopped = false;
  next: Node | null = null;
  connect(next: Node): Node {
    return (this.next = next);
  }
  start(): void {
    this.started = true;
  }
  stop(): void {
    this.stopped = true;
  }
}

function listen() {
  const sources: Node[] = [];
  const node = () => new Node();
  const ctx = {
    currentTime: 0,
    createGain: node,
    createDelay: node,
    createBiquadFilter: node,
    createStereoPanner: node,
    createBufferSource: () => {
      const source = new Node();
      sources.push(source);
      return source;
    },
    createBuffer: (_channels: number, length: number, rate: number) => {
      const data = new Float32Array(length);
      return { duration: length / rate, getChannelData: () => data };
    },
  } as unknown as AudioContext;
  const sirens = new Sirens();
  sirens.start(ctx, new Node() as unknown as AudioNode);
  return {
    sirens,
    sources,
    playing: () => sources.filter(({ stopped }) => !stopped),
    /** Source, tone, then the volume */
    volume: (source: Node) => source.next!.next!.gain.value,
  };
}

const siren = (id: number, distance: number, more: Partial<HeardSiren> = {}): HeardSiren => ({
  id,
  kind: 'hilo',
  distance,
  side: 0,
  approach: 0,
  ...more,
});

describe('Sirens', () => {
  it.each(SIREN_KINDS)('%s goes round and round without a click', (kind) => {
    const wave = sirenWave(kind);
    let steepest = 0;
    let loudest = 0;
    for (let i = 1; i < wave.length; i++) {
      steepest = Math.max(steepest, Math.abs(wave[i] - wave[i - 1]));
      loudest = Math.max(loudest, Math.abs(wave[i]));
    }
    expect(Math.abs(wave[0] - wave[wave.length - 1])).toBeLessThanOrEqual(steepest);
    expect(loudest).toBeGreaterThan(0.5);
    expect(loudest).toBeLessThanOrEqual(1);
  });

  it('plays the nearest three, the closest one loudest', () => {
    const { sirens, playing, volume } = listen();
    sirens.update([siren(1, 120), siren(2, 15), siren(3, 60), siren(4, 30)]);
    expect(playing()).toHaveLength(3);
    const volumes = playing().map(volume);
    // In order of distance
    expect(volumes).toEqual([...volumes].sort((a, b) => b - a));
    expect(volumes[2]).toBeGreaterThan(0);
  });

  it('goes quiet when they turn them off, and changes its tune', () => {
    const { sirens, sources, playing, volume } = listen();
    sirens.update([siren(1, 20)]);
    sirens.update([siren(1, 10)]);
    expect(sources).toHaveLength(1);
    sirens.update([siren(1, 10, { kind: 'yelp' })]);
    expect(sources).toHaveLength(2);
    expect(playing()).toHaveLength(1);
    sirens.update([]);
    expect(playing()).toHaveLength(0);
    for (const source of sources) expect(volume(source)).toBe(0);
  });

  it('sounds higher when it comes closer and lower when it drives away', () => {
    const { sirens, sources } = listen();
    sirens.update([siren(1, 40, { approach: 25 }), siren(2, 40, { approach: -25 })]);
    expect(sources[0].playbackRate.value).toBeGreaterThan(1.03);
    expect(sources[1].playbackRate.value).toBeLessThan(0.97);
  });
});
