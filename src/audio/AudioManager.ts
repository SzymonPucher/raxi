import type { PowerSound } from '../powers/PowerTypes';
import { EngineSound, type EngineSoundParams } from './EngineSound';
import { ImpactSounds } from './ImpactSounds';
import { POWER_SOUNDS, type SoundTools } from './powerSounds';
import { Sirens } from './Sirens';
import accident1Url from '../../audio/accident_1.mp3';
import accident2Url from '../../audio/accident_2.mp3';
import clientExitUrl from '../../audio/client_exit.mp3';
import pigUrl from '../../audio/pig.m4a';

type SpecialClipKey = 'accident1' | 'accident2' | 'clientExit';

export const PIG_GRUNT_URL = pigUrl;

const SPECIAL_CLIP_URLS: Record<SpecialClipKey, string> = {
  accident1: accident1Url,
  accident2: accident2Url,
  clientExit: clientExitUrl,
};

/**
 * Web Audio API sound manager (§12). Effects are generated, a few sounds are files.
 */
export class AudioManager {
  private ctx: AudioContext | null = null;
  private masterGain: GainNode | null = null;
  private sfxGain: GainNode | null = null;

  public readonly engine = new EngineSound();
  /** People against the taxi and the road. */
  public readonly bodies = new ImpactSounds();
  /** Police cars on a chase */
  public readonly sirens = new Sirens();

  private masterVol = 0.8;
  private sfxVol = 0.85;

  private hornCooldown = 0;
  private lastPowerSound: PowerSound | null = null;
  private lastPowerSoundAt = 0;
  private powerSoundStreak = 0;
  private noiseBuffer: AudioBuffer | null = null;

  private specialSoundsEnabled = false;
  private specialBuffers: Record<SpecialClipKey, AudioBuffer | null> = {
    accident1: null,
    accident2: null,
    clientExit: null,
  };
  private specialLoadPromise: Promise<void> | null = null;
  private specialVoiceSource: AudioBufferSourceNode | null = null;
  private specialAccidentCooldown = 0;
  private specialRequestSeq = 0;

  private gruntBuffer: AudioBuffer | null = null;
  private gruntLoadPromise: Promise<void> | null = null;
  private gruntSource: AudioBufferSourceNode | null = null;
  private gruntRequestSeq = 0;

  unlock(): void {
    if (typeof window === 'undefined') return;
    if (!this.ctx) {
      const AC = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AC) return;
      this.ctx = new AC();
      this.masterGain = this.ctx.createGain();
      this.sfxGain = this.ctx.createGain();

      // Pre-generate 1 second of white noise for crisp percussion & SFX
      const noiseLen = Math.max(1, this.ctx.sampleRate);
      this.noiseBuffer = this.ctx.createBuffer(1, noiseLen, this.ctx.sampleRate);
      const ch = this.noiseBuffer.getChannelData(0);
      for (let i = 0; i < noiseLen; i++) ch[i] = Math.random() * 2 - 1;

      this.sfxGain.connect(this.masterGain);
      this.masterGain.connect(this.ctx.destination);
      this.applyVolumes();
      this.engine.start(this.ctx, this.sfxGain);
      this.bodies.start(this.ctx, this.sfxGain);
      this.sirens.start(this.ctx, this.sfxGain);

      // The frame loop stops in a hidden tab, and the engine would drone on at its last speed
      document.addEventListener('visibilitychange', () => {
        const done = document.hidden ? this.ctx?.suspend() : this.ctx?.resume();
        done?.catch(() => {});
      });
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    void this.preloadGruntSound();
    if (this.specialSoundsEnabled) {
      void this.preloadSpecialSounds();
    }
  }

  setSpecialSoundsEnabled(enabled: boolean): void {
    this.specialSoundsEnabled = enabled;
    if (enabled) {
      if (this.ctx) {
        void this.preloadSpecialSounds();
      }
    } else {
      this.stopSpecialSounds();
    }
  }

  stopSpecialSounds(): void {
    this.specialRequestSeq += 1;
    this.specialAccidentCooldown = 0;
    if (this.specialVoiceSource) {
      try {
        this.specialVoiceSource.stop();
      } catch {
        // Ignore if already stopped
      }
      this.specialVoiceSource = null;
    }
  }

  private preloadSpecialSounds(): Promise<void> {
    if (!this.ctx || typeof fetch === 'undefined') {
      return Promise.resolve();
    }
    if (this.specialLoadPromise) {
      return this.specialLoadPromise;
    }
    const ctx = this.ctx;
    const keys: SpecialClipKey[] = ['accident1', 'accident2', 'clientExit'];
    this.specialLoadPromise = Promise.all(
      keys.map(async (key) => {
        try {
          const res = await fetch(SPECIAL_CLIP_URLS[key]);
          if (!res.ok) return;
          const arr = await res.arrayBuffer();
          this.specialBuffers[key] = await ctx.decodeAudioData(arr);
        } catch {
          // Ignore asset fetch/decode errors
        }
      })
    ).then(() => undefined);
    return this.specialLoadPromise;
  }

  private playSpecialClip(key: SpecialClipKey): void {
    if (!this.specialSoundsEnabled || !this.ctx || !this.sfxGain) return;
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    const reqSeq = ++this.specialRequestSeq;
    const startBuffer = (buffer: AudioBuffer) => {
      if (!this.specialSoundsEnabled || !this.ctx || !this.sfxGain || reqSeq !== this.specialRequestSeq) {
        return;
      }
      if (this.specialVoiceSource) {
        try {
          this.specialVoiceSource.stop();
        } catch {
          // Ignore if already stopped
        }
        this.specialVoiceSource = null;
      }
      const src = this.ctx.createBufferSource();
      src.buffer = buffer;
      src.connect(this.sfxGain);
      src.onended = () => {
        if (this.specialVoiceSource === src) {
          this.specialVoiceSource = null;
        }
      };
      this.specialVoiceSource = src;
      src.start();
    };

    const existing = this.specialBuffers[key];
    if (existing) {
      startBuffer(existing);
      return;
    }
    void this.preloadSpecialSounds().then(() => {
      const loaded = this.specialBuffers[key];
      if (loaded) startBuffer(loaded);
    });
  }

  playSpecialAccident(randomUnit?: () => number): void {
    if (!this.specialSoundsEnabled || this.specialAccidentCooldown > 0) return;
    this.specialAccidentCooldown = 0.45;
    const r = randomUnit ? randomUnit() : Math.random();
    this.playSpecialClip(r < 0.5 ? 'accident1' : 'accident2');
  }

  playSpecialClientExit(): void {
    if (!this.specialSoundsEnabled) return;
    this.playSpecialClip('clientExit');
  }

  setVolumes(master: number, sfx: number): void {
    this.masterVol = Math.max(0, Math.min(1, master));
    this.sfxVol = Math.max(0, Math.min(1, sfx));
    this.applyVolumes();
  }

  private applyVolumes(): void {
    if (!this.ctx || !this.masterGain || !this.sfxGain) return;
    const now = this.ctx.currentTime;
    this.masterGain.gain.setTargetAtTime(this.masterVol, now, 0.03);
    this.sfxGain.gain.setTargetAtTime(this.sfxVol, now, 0.03);
  }

  startEngine(): void {
    this.engine.startEngine();
  }

  update(dt: number, engineParams: EngineSoundParams): void {
    if (this.hornCooldown > 0) this.hornCooldown -= dt;
    if (this.specialAccidentCooldown > 0) {
      this.specialAccidentCooldown = Math.max(0, this.specialAccidentCooldown - dt);
    }
    this.engine.update({ ...engineParams, ctx: this.ctx, dt });
    // Nobody slides on while a menu is open
    if (!engineParams.active) {
      this.bodies.slide(0);
      this.bodies.grind(0);
      this.sirens.update([]);
    }
  }

  private playTone(
    freqStart: number,
    freqEnd: number,
    duration: number,
    type: OscillatorType = 'triangle',
    gainPeak = 0.18,
    delay = 0
  ): void {
    if (!this.ctx || !this.sfxGain) return;
    const now = this.ctx.currentTime + delay;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(Math.max(20, freqStart), now);
    if (freqEnd !== freqStart) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(20, freqEnd), now + duration);
    }
    gain.gain.setValueAtTime(gainPeak, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
    osc.connect(gain);
    gain.connect(this.sfxGain);
    osc.start(now);
    osc.stop(now + duration + 0.01);
  }

  private playNoiseBurst(
    duration: number,
    filterFreq: number,
    gainPeak: number,
    dest?: AudioNode,
    filterType: BiquadFilterType = 'bandpass',
    delay = 0,
    q?: number
  ): void {
    if (!this.ctx) return;
    const target = dest ?? this.sfxGain;
    if (!target) return;
    let buf = this.noiseBuffer;
    if (!buf) {
      const len = Math.max(1, Math.floor(this.ctx.sampleRate * duration));
      buf = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
      const ch = buf.getChannelData(0);
      for (let i = 0; i < len; i++) ch[i] = Math.random() * 2 - 1;
    }
    const src = this.ctx.createBufferSource();
    src.buffer = buf;
    const filt = this.ctx.createBiquadFilter();
    filt.type = filterType;
    filt.frequency.value = filterFreq;
    if (q !== undefined) {
      filt.Q.value = q;
    }
    const g = this.ctx.createGain();
    const now = this.ctx.currentTime + delay;
    g.gain.setValueAtTime(gainPeak, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + duration);
    src.connect(filt);
    filt.connect(g);
    g.connect(target);
    src.start(now);
    src.stop(now + duration + 0.01);
  }

  private preloadGruntSound(): Promise<void> {
    if (!this.ctx || typeof fetch === 'undefined') {
      return Promise.resolve();
    }
    if (this.gruntBuffer) {
      return Promise.resolve();
    }
    if (this.gruntLoadPromise) {
      return this.gruntLoadPromise;
    }
    const ctx = this.ctx;
    this.gruntLoadPromise = (async () => {
      try {
        const res = await fetch(PIG_GRUNT_URL);
        if (!res.ok) return;
        const arr = await res.arrayBuffer();
        this.gruntBuffer = await ctx.decodeAudioData(arr);
      } catch {
        // Ignore asset fetch/decode errors
      } finally {
        if (!this.gruntBuffer) {
          this.gruntLoadPromise = null;
        }
      }
    })();
    return this.gruntLoadPromise;
  }

  /**
   * Plays the pig grunt ("chrumknięcie") clip (`audio/pig.m4a`) when nitro ends.
   * Safe no-op when audio context or SFX bus is unavailable.
   */
  playGrunt(): void {
    if (!this.ctx || !this.sfxGain) return;
    if (this.ctx.state === 'suspended') {
      this.ctx.resume?.().catch(() => {});
    }
    const reqSeq = ++this.gruntRequestSeq;
    const startBuffer = (buffer: AudioBuffer) => {
      if (!this.ctx || !this.sfxGain || reqSeq !== this.gruntRequestSeq) return;
      if (this.gruntSource) {
        try {
          this.gruntSource.stop();
        } catch {
          // Ignore if already stopped
        }
        this.gruntSource = null;
      }
      const src = this.ctx.createBufferSource();
      src.buffer = buffer;
      src.connect(this.sfxGain);
      src.onended = () => {
        if (this.gruntSource === src) {
          this.gruntSource = null;
        }
      };
      this.gruntSource = src;
      src.start();
    };

    if (this.gruntBuffer) {
      startBuffer(this.gruntBuffer);
      return;
    }
    void this.preloadGruntSound().then(() => {
      if (this.gruntBuffer) {
        startBuffer(this.gruntBuffer);
      }
    });
  }

  playClick(): void {
    this.playTone(720, 480, 0.05, 'triangle', 0.14);
  }

  playBlinkerTick(): void {
    this.playTone(950, 700, 0.025, 'square', 0.06);
  }

  playHorn(loud: boolean): void {
    if (this.hornCooldown > 0) return;
    this.hornCooldown = 0.32;
    const vol = loud ? 0.24 : 0.14;
    this.playTone(loud ? 280 : 380, loud ? 275 : 375, 0.28, 'sawtooth', vol);
    this.playTone(loud ? 350 : 475, loud ? 345 : 470, 0.28, 'sawtooth', vol * 0.85);
  }

  playImpact(intensity: 'light' | 'medium' | 'heavy'): void {
    const map = {
      light: { f: 140, d: 0.12, g: 0.14 },
      medium: { f: 110, d: 0.2, g: 0.24 },
      heavy: { f: 80, d: 0.32, g: 0.36 },
    }[intensity];
    this.playTone(map.f, 32, map.d, 'sawtooth', map.g);
    this.playNoiseBurst(map.d, 550, map.g * 0.8);
  }

  /** A police car next to the taxi turns on its siren: whoop, whoop. */
  playWhoop(): void {
    for (const delay of [0, 0.24]) {
      this.playTone(560, 1500, 0.2, 'sawtooth', 0.085, delay);
      this.playTone(563, 1510, 0.2, 'square', 0.06, delay);
    }
  }

  playLandingThump(): void {
    this.playTone(115, 42, 0.14, 'sine', 0.2);
  }

  playPower(sound: PowerSound): void {
    if (!this.ctx || !this.sfxGain) return;
    const now = this.ctx.currentTime;
    const again = sound === this.lastPowerSound && now - this.lastPowerSoundAt < 1.6;
    // Several at once would only be louder
    if (again && now - this.lastPowerSoundAt < 0.04) return;
    this.powerSoundStreak = again ? this.powerSoundStreak + 1 : 0;
    this.lastPowerSound = sound;
    this.lastPowerSoundAt = now;
    const tools: SoundTools = {
      tone: (from, to, seconds, type, gain, delay) => this.playTone(from, to, seconds, type, gain, delay),
      noise: (seconds, frequency, gain, type, delay, q) =>
        this.playNoiseBurst(seconds, frequency, gain, undefined, type, delay, q),
      streak: this.powerSoundStreak,
    };
    POWER_SOUNDS[sound](tools);
  }

  playNearMiss(): void {
    this.playNoiseBurst(0.18, 1200, 0.14);
    this.playTone(540, 260, 0.16, 'sine', 0.1);
  }

  playPickupChime(): void {
    this.playTone(523.3, 523.3, 0.1, 'triangle', 0.2, 0);
    this.playTone(659.3, 659.3, 0.1, 'triangle', 0.2, 0.08);
    this.playTone(784.0, 784.0, 0.16, 'triangle', 0.22, 0.16);
  }

  playDeliveryCashRegister(): void {
    this.playTone(880, 880, 0.08, 'square', 0.16, 0);
    this.playTone(1318.5, 1318.5, 0.22, 'triangle', 0.24, 0.07);
    this.playTone(1760, 1760, 0.18, 'sine', 0.18, 0.14);
  }

  playGradeStamp(grade: string): void {
    const base = grade === 'S' ? 880 : grade === 'A' ? 740 : grade === 'B' ? 587 : 330;
    this.playTone(base, base * 1.25, 0.18, 'sawtooth', 0.16);
  }

  playTimerTick(): void {
    this.playTone(1040, 880, 0.05, 'square', 0.14);
  }

  playDraftCardFlip(): void {
    this.playTone(440, 880, 0.12, 'triangle', 0.16);
  }

  playShopPurchase(): void {
    this.playTone(660, 990, 0.1, 'triangle', 0.2, 0);
    this.playTone(990, 1320, 0.14, 'triangle', 0.2, 0.08);
  }

  playRepairWrench(): void {
    for (let i = 0; i < 4; i++) {
      this.playTone(480 + i * 90, 620 + i * 80, 0.045, 'square', 0.12, i * 0.06);
    }
  }

  playSpeechBlip(mood: 'happy' | 'angry' | 'panic' | 'neutral'): void {
    const f = mood === 'happy' ? 560 : mood === 'angry' ? 230 : mood === 'panic' ? 680 : 410;
    this.playTone(f, f * 1.15, 0.05, 'triangle', 0.1, 0);
    this.playTone(f * 1.1, f * 0.9, 0.05, 'triangle', 0.1, 0.06);
  }
}
