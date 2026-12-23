import { IDLE_RPM } from './Drivetrain';
import engineLoops from './engineLoops.json';

/** Changes are scheduled at least this far ahead, so that the audio thread never has passed them already. */
const LEAD_SECONDS = 0.02;
/** The engine glides to each new speed with this time constant. */
const GLIDE_SECONDS = 0.03;
/** Loops fade over to others with this time constant. */
const FADE_SECONDS = 0.015;
/** How many loops of each kind play at a time: those on either side of the engine speed and the next one. */
const LOOPS_AROUND = 3;
/** Browsers hold a playback rate for this many samples. */
const AUDIO_BLOCK = 128;

/** One seamless loop of the running engine: its speed, and where it is in the recording (s). */
interface Loop {
  rpm: number;
  start: number;
  seconds: number;
}

interface Voice {
  source: AudioBufferSourceNode;
  gain: GainNode;
  level: number;
}

/**
 * Plays the engine from loops made by audio/engine/build_engine_sounds.py at a row of engine speeds: pulling at full
 * throttle, coasting with the throttle shut, and running on three cylinders.
 *
 * Loops that are heard together have to turn in step, or their tones cancel each other. So only loops that started
 * together ever play together: when the engine needs another one, all of them are swapped for new ones. This class
 * also counts the turns of the crankshaft, so that the new loops go on where the old ones are.
 */
export class EngineLoops {
  private readonly voices = new Map<Loop, Voice>();
  private readonly levels = new Map<Loop, number>();
  private lead = 0.04;

  // The crankshaft as the audio thread turns it: at `time` it has done `cycles` engine cycles and glides on to `target`
  private time = 0;
  private cycles = 0;
  private rpm = IDLE_RPM;
  private target = IDLE_RPM;

  constructor(
    private readonly ctx: AudioContext,
    private readonly recording: AudioBuffer,
    private readonly destination: AudioNode
  ) {}

  /** Load and misfire go from 0 to 1. `dt` is the length of a frame (s). */
  update(rpm: number, load: number, misfire: number, dt: number): void {
    // Firefox stops its audio clock during a frame and passes changes on only at the end of it, so slow frames need
    // more lead. Other browsers fetch the sound in larger portions.
    this.lead += (LEAD_SECONDS + dt + (this.ctx.baseLatency || 0) - this.lead) * 0.1;
    const at = Math.max(this.time, this.ctx.currentTime + this.lead);
    this.turnCrankshaft(at, rpm);

    // A dead cylinder is heard when the others work: under load, or when idling
    const idling = clamp01((1300 - rpm) / 400);
    this.levels.clear();
    this.share(engineLoops.pulling, rpm, load * (1 - misfire));
    this.share(engineLoops.coasting, rpm, (1 - load) * (1 - misfire * idling));
    this.share(engineLoops.misfiring, rpm, misfire * Math.max(load, idling));

    if ([...this.levels.keys()].some((loop) => !this.voices.has(loop))) {
      this.release(at, FADE_SECONDS);
      this.playAround(engineLoops.pulling, rpm, at);
      this.playAround(engineLoops.coasting, rpm, at);
      if (misfire > 0) this.playAround(engineLoops.misfiring, rpm, at);
    }
    for (const [loop, voice] of this.voices) {
      const level = this.levels.get(loop) ?? 0;
      voice.source.playbackRate.setTargetAtTime(rpm / loop.rpm, at, GLIDE_SECONDS);
      if (level !== voice.level) voice.gain.gain.setTargetAtTime(level, at, FADE_SECONDS);
      voice.level = level;
    }
  }

  /** Falls silent within a fraction of a second. */
  stop(): void {
    this.release(this.ctx.currentTime + this.lead, 0.06);
  }

  private release(at: number, fadeSeconds: number): void {
    for (const { source, gain } of this.voices.values()) {
      gain.gain.setTargetAtTime(0, at, fadeSeconds);
      source.stop(at + 8 * fadeSeconds);
    }
    this.voices.clear();
  }

  /** The starter motor turning the engine over. */
  crank(): void {
    const { start, seconds } = engineLoops.starter;
    const source = this.ctx.createBufferSource();
    source.buffer = this.recording;
    source.connect(this.destination);
    source.start(this.ctx.currentTime, start, seconds);
  }

  private turnCrankshaft(at: number, target: number): void {
    const dt = Math.max(0, at - this.time);
    const left = Math.exp(-dt / GLIDE_SECONDS);
    const rpm = this.target + (this.rpm - this.target) * left;
    const turned = this.target * dt + (this.rpm - this.target) * GLIDE_SECONDS * (1 - left);
    // The glide reaches the loops in steps of one block, which makes them trail by half a step
    const trailing = ((rpm - this.rpm) * AUDIO_BLOCK) / 2 / this.ctx.sampleRate;
    this.cycles += (turned - trailing) / 120;
    this.time = at;
    this.rpm = rpm;
    this.target = target;
  }

  /** Splits a share of the sound between the two loops of a bank that lie on either side of the engine speed. */
  private share(bank: Loop[], rpm: number, share: number): void {
    if (share < 0.001) return;
    let lower = 0;
    while (lower < bank.length - 2 && rpm > bank[lower + 1].rpm) lower++;
    const [a, b] = [bank[lower], bank[lower + 1]];
    const between = clamp01(Math.log(rpm / a.rpm) / Math.log(b.rpm / a.rpm));
    // The tones of two loops add up and their hiss does not, so the best fade lies between linear and square root
    const level = share ** 0.7;
    if (between < 1) this.levels.set(a, level * (1 - between) ** 0.6);
    if (between > 0) this.levels.set(b, level * between ** 0.6);
  }

  private playAround(bank: Loop[], rpm: number, at: number): void {
    const distance = (loop: Loop) => Math.abs(Math.log(rpm / loop.rpm));
    const nearest = [...bank].sort((a, b) => distance(a) - distance(b)).slice(0, LOOPS_AROUND);
    for (const loop of nearest) this.voices.set(loop, this.play(loop, at));
  }

  private play(loop: Loop, at: number): Voice {
    const source = this.ctx.createBufferSource();
    source.buffer = this.recording;
    source.loop = true;
    source.loopStart = loop.start;
    source.loopEnd = loop.start + loop.seconds;
    source.playbackRate.value = this.rpm / loop.rpm;
    const gain = this.ctx.createGain();
    gain.gain.value = 0;
    source.connect(gain);
    gain.connect(this.destination);
    const cyclesInLoop = Math.round((loop.rpm * loop.seconds) / 120);
    source.start(at, loop.start + ((this.cycles / cyclesInLoop) % 1) * loop.seconds);
    return { source, gain, level: 0 };
  }
}

function clamp01(x: number): number {
  return Math.max(0, Math.min(1, x));
}
