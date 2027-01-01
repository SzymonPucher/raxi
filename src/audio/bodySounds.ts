import { Rng } from '../core/Rng';

export const SOUND_RATE = 44100;

/**
 * What a run-over is made of, each in a few variants so that no two sound the same:
 * - panel: bonnet and bumper that were struck by something soft and heavy
 * - thud: a body on asphalt
 * - crunch: bones and plastic clips
 * - squelch: a tyre on something wet
 * - scrape: clothes over asphalt, as a loop
 *
 * And what two cars are made of:
 * - smash: bodywork that folds up, and what is loose in it
 * - glass: a windscreen or a lamp that rains on the road
 * - grind: metal along metal or a wall, as a loop
 */
export type BodySound = 'panel' | 'thud' | 'crunch' | 'squelch' | 'scrape' | 'smash' | 'glass' | 'grind';
/** They go round and round; everything else fades out. */
export const LOOPS: readonly BodySound[] = ['scrape', 'grind'];

type Sound = Float32Array<ArrayBuffer>;

const silence = (seconds: number): Sound => new Float32Array(Math.round(seconds * SOUND_RATE));

/** Adds something that was struck: a tone that dies away to a third every `decay` seconds. */
function ring(out: Sound, at: number, pitch: number, decay: number, gain: number): void {
  const w = (2 * Math.PI * pitch) / SOUND_RATE;
  const r = Math.exp(-1 / (decay * SOUND_RATE));
  const a = 2 * r * Math.cos(w);
  const b = r * r;
  const start = Math.round(at * SOUND_RATE);
  const end = Math.min(out.length, start + Math.round(decay * 7 * SOUND_RATE));
  let now = 0;
  let next = gain * r * Math.sin(w);
  for (let i = start; i < end; i++) {
    out[i] += now;
    [now, next] = [next, a * next - b * now];
  }
}

/** Adds noise between two pitches that swells for `attack` seconds and then dies away. */
function rush(out: Sound, rng: Rng, at: number, attack: number, decay: number, low: number, high: number, gain: number): void {
  const lowPass = 1 - Math.exp((-2 * Math.PI * high) / SOUND_RATE);
  const highPass = 1 - Math.exp((-2 * Math.PI * low) / SOUND_RATE);
  const start = Math.round(at * SOUND_RATE);
  const end = Math.min(out.length, start + Math.round((attack + decay * 7) * SOUND_RATE));
  let soft = 0;
  let softer = 0;
  let deep = 0;
  for (let i = start; i < end; i++) {
    const t = (i - start) / SOUND_RATE;
    soft += (rng.range(-1, 1) - soft) * lowPass;
    softer += (soft - softer) * lowPass;
    deep += (softer - deep) * highPass;
    out[i] += (softer - deep) * gain * (t < attack ? t / attack : Math.exp((attack - t) / decay));
  }
}

/** Adds what `blow` wakes in something with a tone of its own. */
function resonate(out: Sound, blow: Sound, pitch: number, decay: number, gain: number): void {
  const r = Math.exp(-1 / (decay * SOUND_RATE));
  const a = 2 * r * Math.cos((2 * Math.PI * pitch) / SOUND_RATE);
  const b = r * r;
  const level = gain * (1 - r) * 2;
  let last = 0;
  let before = 0;
  for (let i = 0; i < out.length; i++) {
    const now = blow[i] + a * last - b * before;
    before = last;
    last = now;
    out[i] += now * level;
  }
}

function makePanel(rng: Rng): Sound {
  const out = silence(0.5);
  const blow = silence(0.5);
  // The blow lasts as long as something soft needs to flatten; the metal gives way and springs back
  const back = rng.range(0.04, 0.07);
  rush(blow, rng, 0, 0.002, 0.006, 40, 2400, 1);
  rush(blow, rng, 0.012, 0.004, 0.012, 60, 1500, 0.45);
  rush(blow, rng, back, 0.002, 0.006, 150, 3000, 0.4);
  // Thin sheet rings in many tones that do not fit together, and only briefly with all that is bolted to it
  for (let k = 0; k < 64; k++) {
    const pitch = 72 * 48 ** ((k + rng.next()) / 64);
    resonate(out, blow, pitch, rng.range(0.016, 0.04) * (72 / pitch) ** 0.22, rng.range(0.4, 1) / (1 + (pitch / 700) ** 1.1));
  }
  for (let i = 0; i < out.length; i++) out[i] = out[i] * 3 + blow[i] * 0.5;
  return finish(out, 1.8);
}

function makeThud(rng: Rng): Sound {
  const out = silence(0.45);
  ring(out, 0, rng.range(58, 76), 0.055, 0.8);
  ring(out, 0.002, rng.range(96, 128), 0.034, 0.5);
  rush(out, rng, 0, 0.005, 0.04, 50, 230, 3.4);
  rush(out, rng, 0.002, 0.002, 0.012, 350, 1500, 0.7);
  // An arm or a leg follows
  const after = rng.range(0.07, 0.13);
  rush(out, rng, after, 0.004, 0.022, 90, 420, 0.9);
  return finish(out, 1.4);
}

function makeCrunch(rng: Rng): Sound {
  const out = silence(0.22);
  let at = 0;
  // Many small breaks in a row, each with a pitch of its own, thick at first and then only a few more
  for (let k = 0; k < 44; k++) {
    at += -Math.log(1 - rng.next()) * (0.0006 + k * 0.00011);
    const loud = rng.next() ** 3 + 0.12;
    const pitch = 500 * 9 ** rng.next();
    rush(out, rng, at, 0.0002, rng.range(0.0005, 0.002), pitch * 0.6, pitch * 1.7, loud * 1.6);
    ring(out, at, pitch, rng.range(0.0006, 0.002), loud * 0.5);
  }
  return finish(out, 1.6);
}

function makeSquelch(rng: Rng): Sound {
  const out = silence(0.45);
  const wet = silence(0.45);
  for (let k = 0; k < 16; k++) {
    rush(wet, rng, rng.range(0, 0.19), rng.range(0.002, 0.008), rng.range(0.006, 0.02), 150, rng.range(900, 2600), rng.range(0.3, 1));
  }
  // Hollows that open and close: tones that slide upwards
  let phase = 0;
  let last = 0;
  let before = 0;
  for (let i = 0; i < out.length; i++) {
    const t = i / SOUND_RATE;
    phase += rng.range(0, 46 / SOUND_RATE);
    const pitch = 320 + 520 * (phase % 1) + t * 500;
    const r = 0.986;
    const now = wet[i] + 2 * r * Math.cos((2 * Math.PI * pitch) / SOUND_RATE) * last - r * r * before;
    before = last;
    last = now;
    out[i] = now * 0.06 + wet[i] * 0.4;
  }
  return finish(out, 1.3);
}

function makeScrape(rng: Rng): Sound {
  const seconds = 1.6;
  const fade = 0.2;
  const long = silence(seconds + fade);
  // Cloth catches on every grain of the asphalt, and now and then on a coarser one
  let grip = 1;
  let gripNext = 1;
  let grain = 0;
  let soft = 0;
  let deep = 0;
  for (let i = 0; i < long.length; i++) {
    if (i % 2600 === 0) gripNext = rng.range(0.45, 1);
    grip += (gripNext - grip) * 0.0006;
    if (rng.next() < 1100 / SOUND_RATE) grain = Math.max(grain, 0.25 + rng.next() ** 3 * 1.6);
    grain *= 0.985;
    soft += (rng.range(-1, 1) - soft) * 0.42;
    deep += (soft - deep) * 0.06;
    long[i] = (soft - deep) * (0.22 + grain) * grip;
  }
  return finish(goRound(long, fade), 1);
}

/** The last `fade` seconds run over into the beginning, so that it goes round without a click. */
function goRound(long: Sound, fade: number): Sound {
  const over = Math.round(fade * SOUND_RATE);
  const out = long.slice(0, long.length - over);
  for (let i = 0; i < over; i++) {
    const t = i / over;
    out[i] = long[i] * Math.sqrt(t) + long[i + out.length] * Math.sqrt(1 - t);
  }
  return out;
}

function makeSmash(rng: Rng): Sound {
  const seconds = 1.1;
  const out = silence(seconds);
  const blow = silence(seconds);
  // The metal does not give way at once but fold by fold, each one weaker and later than the last
  let at = 0;
  for (let k = 0; k < 9; k++) {
    rush(blow, rng, at, 0.0015, rng.range(0.008, 0.02), 50, rng.range(1800, 4200), 0.82 ** k);
    at += rng.range(0.008, 0.03);
  }
  // What is loose goes on rattling
  for (let k = 0; k < 7; k++) {
    rush(blow, rng, rng.range(0.16, 0.5), 0.001, 0.005, 400, 3600, rng.range(0.06, 0.2));
  }
  for (let k = 0; k < 34; k++) {
    const pitch = 62 * 62 ** ((k + rng.next()) / 34);
    resonate(out, blow, pitch, rng.range(0.03, 0.075) * (62 / pitch) ** 0.2, rng.range(0.4, 1) / (1 + (pitch / 900) ** 0.9));
  }
  for (let i = 0; i < out.length; i++) out[i] = out[i] * 2.6 + blow[i] * 0.55;
  ring(out, 0, rng.range(44, 54), 0.085, 1.3);
  ring(out, 0.004, rng.range(70, 88), 0.05, 0.8);
  return finish(out, 2.2);
}

function makeGlass(rng: Rng): Sound {
  const out = silence(1);
  rush(out, rng, 0, 0.0006, 0.018, 2600, 9000, 1.6);
  for (let k = 0; k < 75; k++) {
    // Most of it at once, and the last pieces bounce on the road
    const at = 0.72 * rng.next() ** 2.4;
    const pitch = 2300 * 4 ** rng.next();
    ring(out, at, pitch, rng.range(0.003, 0.016), (0.1 + 0.5 * rng.next() ** 3) * (1 - at));
  }
  return finish(out, 1.2);
}

function makeGrind(rng: Rng): Sound {
  const seconds = 1.4;
  const fade = 0.2;
  const long = silence(seconds + fade);
  const rub = silence(seconds + fade);
  let grip = 1;
  let gripNext = 1;
  let bite = 0;
  let soft = 0;
  for (let i = 0; i < rub.length; i++) {
    if (i % 1500 === 0) gripNext = rng.range(0.3, 1);
    grip += (gripNext - grip) * 0.0012;
    if (rng.next() < 260 / SOUND_RATE) bite = 0.5 + rng.next() * 1.4;
    bite *= 0.992;
    soft += (rng.range(-1, 1) - soft) * 0.5;
    rub[i] = soft * (0.25 + bite) * grip;
  }
  for (const pitch of [310, 540, 890, 1370, 2150, 3100, 4300]) {
    resonate(long, rub, pitch * rng.range(0.95, 1.05), 0.006, 1 / (1 + pitch / 2400));
  }
  for (let i = 0; i < long.length; i++) long[i] = long[i] * 3 + rub[i] * 0.3;
  return finish(goRound(long, fade), 1.2);
}

/** Presses the peaks together by `drive`, brings the loudest one to 1 and lets the end fade out. */
function finish(out: Sound, drive: number): Sound {
  let peak = 1e-9;
  for (const x of out) peak = Math.max(peak, Math.abs(x));
  const top = Math.tanh(drive);
  for (let i = 0; i < out.length; i++) out[i] = Math.tanh((out[i] / peak) * drive) / top;
  return out;
}

const MAKERS: Record<BodySound, { make: (rng: Rng) => Sound; variants: number }> = {
  panel: { make: makePanel, variants: 3 },
  thud: { make: makeThud, variants: 4 },
  crunch: { make: makeCrunch, variants: 3 },
  squelch: { make: makeSquelch, variants: 3 },
  scrape: { make: makeScrape, variants: 1 },
  smash: { make: makeSmash, variants: 2 },
  glass: { make: makeGlass, variants: 2 },
  grind: { make: makeGrind, variants: 1 },
};
export const BODY_SOUNDS = Object.keys(MAKERS) as BodySound[];

/** One variant of a sound, from -1 to 1. The same one every time. */
export function bodySound(kind: BodySound, variant: number): Sound {
  return MAKERS[kind].make(new Rng(`${kind} ${variant}`));
}
export const variantsOf = (kind: BodySound) => MAKERS[kind].variants;
