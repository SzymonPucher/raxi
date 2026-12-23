import recordingUrl from '../../audio/taxi_engine.flac';
import { Drivetrain, IDLE_RPM, LIMITER_RPM } from './Drivetrain';
import { EngineLoops } from './EngineLoops';

export const ENGINE_RECORDING_URL = recordingUrl;

const ENGINE_VOLUME = 0.165;
const STREET_ECHO_SECONDS = 0.3;
/** Below this condition the engine starts to miss (§8.6), at the lower one it runs on three cylinders for good. */
const MISFIRE_FROM_CONDITION = 45;
const MISFIRE_ALWAYS_CONDITION = 15;

export interface EngineSoundParams {
  /** m/s */
  speed: number;
  /** Whatever drives the car, 0..1: the accelerator, or the brake key when it reverses */
  throttle: number;
  brake?: number;
  reversing?: boolean;
  /** Nothing to push against: wheels off the ground, or waiting for the start */
  neutral?: boolean;
  slip: number;
  boosting: boolean;
  drifting?: boolean;
  condition: number;
  /** False silences everything, as in menus */
  active: boolean;
}

interface Nodes {
  engineBus: GainNode;
  boostOsc: OscillatorNode;
  boostSubOsc: OscillatorNode;
  boostFilter: BiquadFilterNode;
  boostGain: GainNode;
  boostNoiseFilter: BiquadFilterNode;
  boostNoiseGain: GainNode;
  screechFilter: BiquadFilterNode;
  screechGain: GainNode;
}

/** Everything heard from the taxi while driving: engine, big-exhaust nitro rumble and tire screech (§12). */
export class EngineSound {
  private readonly drivetrain = new Drivetrain();
  private nodes: Nodes | null = null;
  /** Null until the recording has loaded */
  private loops: EngineLoops | null = null;

  private misfireClock = 0;
  private boostBurblePhase = 0;
  private boostPunch = 0;
  private wasBoosting = false;

  start(ctx: AudioContext, destination: AudioNode): void {
    if (this.nodes) return;

    const engineBus = ctx.createGain();
    engineBus.gain.value = 0;
    engineBus.connect(destination);
    const echo = ctx.createConvolver();
    echo.normalize = false;
    echo.buffer = createStreetEcho(ctx);
    engineBus.connect(echo);
    echo.connect(destination);

    // Shared 1-second looping noise buffer for tire screech & big-exhaust rumble
    const bufferSize = Math.max(1, Math.floor(ctx.sampleRate * 1));
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      data[i] = Math.random() * 2 - 1;
    }

    // Deep big-exhaust nitro roar/rumble layer (low sawtooth + sub triangle through warm lowpass)
    const boostOsc = ctx.createOscillator();
    boostOsc.type = 'sawtooth';
    boostOsc.frequency.value = 72;

    const boostSubOsc = ctx.createOscillator();
    boostSubOsc.type = 'triangle';
    boostSubOsc.frequency.value = 36;

    const boostFilter = ctx.createBiquadFilter();
    boostFilter.type = 'lowpass';
    boostFilter.frequency.value = 185;
    boostFilter.Q.value = 2.4;

    const boostGain = ctx.createGain();
    boostGain.gain.value = 0;

    boostOsc.connect(boostFilter);
    boostSubOsc.connect(boostFilter);
    boostFilter.connect(boostGain);
    boostGain.connect(destination);

    boostOsc.start();
    boostSubOsc.start();

    // Lowpass-filtered exhaust rumble noise layer
    const boostNoise = ctx.createBufferSource();
    boostNoise.buffer = buffer;
    boostNoise.loop = true;

    const boostNoiseFilter = ctx.createBiquadFilter();
    boostNoiseFilter.type = 'lowpass';
    boostNoiseFilter.frequency.value = 175;
    boostNoiseFilter.Q.value = 1.6;

    const boostNoiseGain = ctx.createGain();
    boostNoiseGain.gain.value = 0;

    boostNoise.connect(boostNoiseFilter);
    boostNoiseFilter.connect(boostNoiseGain);
    boostNoiseGain.connect(destination);
    boostNoise.start();

    // Tire screech noise loop
    const noise = ctx.createBufferSource();
    noise.buffer = buffer;
    noise.loop = true;

    const screechFilter = ctx.createBiquadFilter();
    screechFilter.type = 'bandpass';
    screechFilter.frequency.value = 1450;
    screechFilter.Q.value = 5.5;

    const screechGain = ctx.createGain();
    screechGain.gain.value = 0;

    noise.connect(screechFilter);
    screechFilter.connect(screechGain);
    screechGain.connect(destination);
    noise.start();

    this.nodes = {
      engineBus,
      boostOsc,
      boostSubOsc,
      boostFilter,
      boostGain,
      boostNoiseFilter,
      boostNoiseGain,
      screechFilter,
      screechGain,
    };
    void this.loadRecording(ctx, engineBus);
  }

  /** Turns the key: the starter motor cranks the engine until it catches. */
  startEngine(): void {
    this.drivetrain.startEngine();
    this.loops?.crank();
  }

  private async loadRecording(ctx: AudioContext, engineBus: AudioNode): Promise<void> {
    if (typeof fetch === 'undefined') return;
    try {
      const res = await fetch(recordingUrl);
      if (!res.ok) return;
      const recording = await ctx.decodeAudioData(await res.arrayBuffer());
      this.loops = new EngineLoops(ctx, recording, engineBus);
    } catch {
      // Without its recording the engine stays silent, the rest of the game plays on
    }
  }

  update(params: EngineSoundParams & { ctx: AudioContext | null; dt: number }): void {
    if (!params.ctx || !this.nodes) return;
    const nodes = this.nodes;
    const now = params.ctx.currentTime;
    if (!params.active) {
      this.wasBoosting = false;
      this.boostPunch = 0;
      nodes.engineBus.gain.setTargetAtTime(0, now, 0.08);
      this.loops?.stop();
      nodes.boostGain.gain.setTargetAtTime(0, now, 0.05);
      nodes.boostNoiseGain.gain.setTargetAtTime(0, now, 0.05);
      nodes.screechGain.gain.setTargetAtTime(0, now, 0.05);
      return;
    }

    this.drivetrain.update(
      {
        speed: params.speed,
        throttle: params.boosting ? 1 : params.throttle,
        brake: params.brake ?? 0,
        reversing: params.reversing ?? false,
        neutral: params.neutral ?? false,
        drifting: params.drifting ?? false,
      },
      params.dt
    );
    this.updateEngine(nodes, params.condition, params.dt, now);
    this.updateNitro(nodes, params.boosting, params.dt, now);

    // Tire screech proportional to slip amount, with sporty speed/slip pitch modulation during drift
    const targetScreechFreq = params.drifting
      ? 1180 + Math.min(1, params.speed / 36) * 440 + Math.min(1, params.slip) * 180
      : 1450;
    nodes.screechFilter.frequency.setTargetAtTime(targetScreechFreq, now, 0.06);
    const screechVol = params.slip > 0.35 && params.speed > 5 ? Math.min(0.11, (params.slip - 0.3) * 0.16) : 0;
    nodes.screechGain.gain.setTargetAtTime(screechVol, now, 0.04);
  }

  private updateEngine(nodes: Nodes, condition: number, dt: number, now: number): void {
    const { rpm, load } = this.drivetrain;
    nodes.engineBus.gain.setTargetAtTime(ENGINE_VOLUME, now, 0.05);
    if (rpm > 0) this.loops?.update(rpm, load, this.misfire(condition, dt), dt);
  }

  /** Comes and goes at first, and stays on a wreck. */
  private misfire(condition: number, dt: number): number {
    const wear = clamp01((MISFIRE_FROM_CONDITION - condition) / (MISFIRE_FROM_CONDITION - MISFIRE_ALWAYS_CONDITION));
    if (wear === 0) return 0;
    this.misfireClock += dt;
    return Math.sin(this.misfireClock * 1.9) + Math.sin(this.misfireClock * 5.3) > 2 - 4 * wear ? 1 : 0;
  }

  /** Deep big-exhaust nitro roar & rumble, an octave below the engine's firing (warm lowpass, burble & bass punch). */
  private updateNitro(nodes: Nodes, boosting: boolean, dt: number, now: number): void {
    const { rpm } = this.drivetrain;
    const rpmNorm = clamp01(0.22 + (0.78 * (rpm - IDLE_RPM)) / (LIMITER_RPM - IDLE_RPM));
    if (boosting && !this.wasBoosting) {
      this.boostPunch = 1.0;
    }
    this.wasBoosting = boosting;

    if (boosting) {
      this.boostPunch = Math.max(0, this.boostPunch - dt * 4.2);
      this.boostBurblePhase += dt * (24 + rpmNorm * 14);
    } else {
      this.boostPunch = Math.max(0, this.boostPunch - dt * 8.0);
    }

    const burbleWave = Math.sin(this.boostBurblePhase) * Math.cos(this.boostBurblePhase * 0.47);
    const burbleGain = boosting ? 0.87 + 0.13 * burbleWave : 1.0;
    const burbleCutoff = boosting ? burbleWave * 28 : 0;

    const boostMainFreq = Math.max(60, rpm / 60); // deep exhaust growl, up to 113 Hz
    const boostSubFreq = boostMainFreq * 0.5; // sub-bass chest rumble
    nodes.boostOsc.frequency.setTargetAtTime(boostMainFreq, now, 0.03);
    nodes.boostSubOsc.frequency.setTargetAtTime(boostSubFreq, now, 0.03);

    const boostFilterCutoff = Math.max(120, 165 + rpmNorm * 145 + this.boostPunch * 75 + burbleCutoff);
    const boostNoiseCutoff = Math.max(110, 145 + rpmNorm * 115 + this.boostPunch * 60 + burbleCutoff * 0.6);
    nodes.boostFilter.frequency.setTargetAtTime(boostFilterCutoff, now, 0.05);
    nodes.boostNoiseFilter.frequency.setTargetAtTime(boostNoiseCutoff, now, 0.05);

    const boostTimeConst = boosting ? 0.06 : 0.08;
    const boostToneVol = boosting ? (0.145 + this.boostPunch * 0.045) * burbleGain : 0;
    const boostRumbleVol = boosting ? (0.095 + this.boostPunch * 0.035) * burbleGain : 0;
    nodes.boostGain.gain.setTargetAtTime(boostToneVol, now, boostTimeConst);
    nodes.boostNoiseGain.gain.setTargetAtTime(boostRumbleVol, now, boostTimeConst);
  }
}

/** What the road and the house fronts send back: a few early echoes, different for each ear, and a short tail. */
function createStreetEcho(ctx: AudioContext): AudioBuffer {
  const length = Math.floor(ctx.sampleRate * STREET_ECHO_SECONDS);
  const buffer = ctx.createBuffer(2, length, ctx.sampleRate);
  const echoes = [
    [0.0009, 0.0067, 0.0118, 0.034],
    [0.0009, 0.0052, 0.0143, 0.029],
  ];
  const strengths = [0.2, 0.14, -0.12, 0.08];
  for (let ear = 0; ear < 2; ear++) {
    const data = buffer.getChannelData(ear);
    let dull = 0;
    for (let i = Math.floor(ctx.sampleRate * 0.012); i < length; i++) {
      dull += ((Math.random() * 2 - 1) - dull) * 0.25;
      data[i] = dull * 0.011 * Math.exp(-i / (ctx.sampleRate * 0.07));
    }
    echoes[ear].forEach((seconds, k) => {
      data[Math.floor(seconds * ctx.sampleRate)] += strengths[k];
    });
  }
  return buffer;
}

function clamp01(x: number): number {
  return Math.max(0, Math.min(1, x));
}
