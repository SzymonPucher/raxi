"""Turns the simulated flows and pressures into the sound heard a few metres behind the car.

A loop is one period of a signal that repeats for ever: all filters are circular, so loops join without a seam.
"""

import numpy as np
from scipy.signal import fftconvolve

from engine import DT, FIRING_OFFSETS, OVERSAMPLE, SAMPLE_RATE
from gas import INTAKE, RHO0, TAILPIPE

THIRD_OCTAVES = 1000 * 2.0 ** (np.arange(-16, 14) / 3)  # 25 Hz .. 16 kHz


# -- circular filters ----------------------------------------------------------------------------


def to_sample_rate(x):
    spectrum = np.fft.rfft(x)
    n = len(x) // OVERSAMPLE
    kept = spectrum[: n // 2 + 1].copy()
    if n % 2 == 0:
        kept[-1] = 0
    return np.fft.irfft(kept, n) / OVERSAMPLE


def far_field(flow):
    """Sound pressure 1 m from an opening: it follows how fast the flow out of it changes."""
    frequency = np.fft.rfftfreq(len(flow), DT)
    return to_sample_rate(np.fft.irfft(np.fft.rfft(flow) * 2j * np.pi * frequency, len(flow))) * RHO0 / (4 * np.pi)


def shape(x, frequencies, decibels):
    spectrum = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SAMPLE_RATE)
    gain = np.interp(np.log(np.maximum(f, 1)), np.log(frequencies), decibels)
    spectrum *= 10 ** (gain / 20)
    spectrum[0] = 0
    return np.fft.irfft(spectrum, len(x))


def convolve(x, response):
    n = len(x)
    wrapped = np.pad(response, (0, -len(response) % n)).reshape(-1, n).sum(0)
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(wrapped), n)


def resample(x, rate):
    """One period at another sample rate."""
    n = int(round(len(x) * rate / SAMPLE_RATE))
    spectrum = np.fft.rfft(x)
    out = np.zeros(n // 2 + 1, complex)
    k = min(len(spectrum), len(out) - 1)
    out[:k] = spectrum[:k]
    return np.fft.irfft(out, n) * n / len(x)


def casting(seed, lowest, highest, count, damping, seconds):
    """How a metal part rings when struck: many damped modes between two frequencies, unit energy."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    out = np.zeros(len(t))
    for f in np.exp(rng.uniform(np.log(lowest), np.log(highest), count)):
        z = damping * rng.uniform(0.6, 1.6)
        w = 2 * np.pi * f
        out += rng.normal() * np.exp(-z * w * t) * np.sin(w * t) * w * np.sqrt(z)
    return out / np.sqrt(np.sum(out**2))


# -- what makes the sound ------------------------------------------------------------------------


def jet_noise(speed, rng, reference, frequencies, decibels):
    """Hiss of a pulsing jet. It swells with the flow but never stops, because eddies outlive the pulses."""
    hiss = shape(rng.normal(size=len(speed)), frequencies, decibels)
    strength = (np.abs(speed) / reference) ** 2
    strength = 0.7 * np.sqrt(np.mean(strength**2)) + 0.3 * strength
    fade = np.exp(-np.arange(int(0.012 * SAMPLE_RATE)) / (0.0022 * SAMPLE_RATE))
    return hiss / hiss.std() * np.maximum(convolve(strength, fade / fade.sum()), 0)


# How much of the cylinder pressure gets through the engine block (a typical "structural attenuation" curve)
BLOCK_F = np.array([30, 50, 100, 200, 400, 800, 1000, 1600, 2500, 4000, 6300, 10000, 16000, 22050])
BLOCK_DB = -np.array([165, 150, 137, 122, 107, 94, 91, 88, 88, 92, 100, 112, 125, 135.0])


def combustion_knock(pressures, rpm, rng):
    out = 0
    for cylinder, pressure in enumerate(pressures):
        p = shape(to_sample_rate(pressure), BLOCK_F, BLOCK_DB + rng.normal(0, 1.5, len(BLOCK_F)))
        out = out + 0.5 * p + convolve(p, casting(100 + cylinder, 300, 9000, 90, 0.035, 0.03))
    return out * min(1.0, (1500 / rpm) ** 1.4)


def ticks(n, rpm, cycles, rng):
    """Valves landing, injectors snapping and pistons rocking, each at its own crank angle."""
    out = np.zeros(n)
    for cylinder in range(4):
        for angle, strength, lowest, highest, seed in (
            (372, 0.55, 1800, 9000, 1), (588, 0.65, 1500, 8000, 2),    # exhaust valves, intake valves
            (470, 0.40, 3000, 12000, 3), (520, 0.30, 3000, 12000, 3),  # two injections per cycle
            (14, 0.70, 700, 4500, 4),                                  # piston
        ):
            hits = np.zeros(n)
            strength *= 1 + 0.25 * rng.normal()  # no two valves sound the same, but each stays true to itself
            for cycle in range(cycles):
                place = (angle / 720 + FIRING_OFFSETS[cylinder] / (4 * np.pi) + cycle) / cycles % 1.0
                place = place * n + rng.normal(0, 0.0004 * n / cycles)
                i = int(np.floor(place))
                a = strength * (1 + 0.12 * rng.normal())
                hits[i % n] += a * (1 - place + i)
                hits[(i + 1) % n] += a * (place - i)
            out += convolve(hits, casting(seed * 10 + cylinder, lowest, highest, 40, 0.03, 0.02))
    return out * 0.1 * (rpm / 1000) ** 0.6


def engine_bay(n, rpm, cycles, rng):
    """Belts, pumps, chain and fan: a steady rustle with faint whines at fixed multiples of the crank speed."""
    out = shape(rng.normal(size=n), np.array([20, 80, 200, 400, 900, 2000, 4000, 8000, 16000, 22050.0]),
                np.array([-40, -14, -4, 0, -1, -5, -12, -20, -32, -40.0]))
    out /= out.std()
    t = np.arange(n) / n
    for order, strength in ((13, 0.10), (26, 0.07), (39, 0.05), (17.5, 0.05), (52, 0.04)):
        out += strength * np.sin(2 * np.pi * (round(order * 2 * cycles) * t + rng.random()))
    return out * 2e-5 * 10 ** ((48 + 26 * np.log10(rpm / 760)) / 20)


JET_F = np.array([20, 150, 500, 1000, 2000, 4000, 8000, 16000, 22050.0])
EXHAUST_JET_DB = np.array([-30, -10, -1, 0, -2, -6, -12, -20, -26.0])
INTAKE_JET_DB = np.array([-30, -14, 0, 0, -1, -5, -11, -21, -28.0])


def parts(flows, rpm, cycles, seed):
    """The separate sounds of one loop, in pascals at 1 m."""
    rng = np.random.default_rng(seed)
    n = flows.shape[1] // OVERSAMPLE
    tailpipe_speed = to_sample_rate(flows[TAILPIPE]) / (np.pi / 4 * 0.054**2)
    intake_speed = to_sample_rate(flows[INTAKE]) / (np.pi / 4 * 0.068**2)
    return {
        'exhaust': far_field(flows[TAILPIPE]),
        'intake': far_field(flows[INTAKE]),
        'exhaust_jet': 0.8 * jet_noise(tailpipe_speed, rng, 100.0, JET_F, EXHAUST_JET_DB),
        'intake_jet': 0.4 * jet_noise(intake_speed, rng, 50.0, JET_F, INTAKE_JET_DB),
        'knock': combustion_knock(flows[:4], rpm, rng),
        'ticks': ticks(n, rpm, cycles, rng),
        'bay': engine_bay(n, rpm, cycles, rng),
        # The pistons shake the car twice per turn, ever harder with speed
        'shake': 0.75 * (rpm / 6000) ** 2 * np.cos(2 * np.pi * 4 * np.arange(n) / n * cycles + 0.4),
    }


# -- mixing --------------------------------------------------------------------------------------

PULLING = dict(exhaust=1.0, intake=0.35, exhaust_jet=0.35, intake_jet=0.35, knock=0.45, ticks=0.8, bay=0.0, shake=1.0)
COASTING = dict(exhaust=1.0, intake=0.35, exhaust_jet=0.35, intake_jet=0.35, knock=0.45, ticks=1.3, bay=0.5, shake=0.7)
IDLING = dict(COASTING, knock=0.3, ticks=1.5, bay=0.7)

# Tone balance that recordings of real four-cylinder cars have in common: third octaves above the firing tone,
# in dB relative to the whole sound
BALANCE_F = np.array([200, 300, 500, 700, 1000, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000])
BALANCE_DB = np.array([-13.5, -13.5, -13.5, -14.5, -16.5, -18.7, -20, -22, -24, -26, -28, -30, -32.5, -36, -41, -48, -56.0])

# Hardly any loudspeaker plays what is below 50 Hz, it would only push the rest around
RUMBLE_F = np.array([12, 25, 35, 50, 70, 100, 20000])
RUMBLE_DB = np.array([-26, -14, -9, -4, -1.2, 0, 0.0])


def third_octaves(x):
    n = 16384
    x = np.tile(x, int(np.ceil(3 * n / len(x))))
    frames = np.lib.stride_tricks.sliding_window_view(x - x.mean(), n)[:: n // 4] * np.hanning(n)
    power = np.mean(np.abs(np.fft.rfft(frames)) ** 2, axis=0) * 2 / (n * np.sum(np.hanning(n) ** 2))
    f = np.fft.rfftfreq(n, 1 / SAMPLE_RATE)
    band = [power[(f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6))].sum() for c in THIRD_OCTAVES]
    return 10 * np.log10(np.array(band) + 1e-14)


def balance(x, rpm, low, tilt):
    """Brings the broad tone balance close to that of the recordings, and leaves the detail alone.

    low: share of the sound around the firing tone, in dB. tilt: extra treble in dB per octave.
    """
    have = third_octaves(x / x.std())
    edge = max(230, 1.4 * rpm / 30)
    above = THIRD_OCTAVES >= edge
    want = np.interp(np.log(THIRD_OCTAVES), np.log(BALANCE_F), BALANCE_DB)
    want += tilt * np.log2(np.maximum(THIRD_OCTAVES, 300) / 300)
    change = np.where(above, want - have, low - 10 * np.log10(np.sum(10 ** (have[~above] / 10))))
    change = np.clip(change, -15, 15) * 0.9
    smooth = np.array([0.25, 0.7, 1, 0.7, 0.25])
    change = np.convolve(np.pad(change, 2, mode='edge'), smooth / smooth.sum(), 'valid')
    return shape(x, THIRD_OCTAVES, change)


def saturate(x, drive=0.9):
    """The soft clipping that a loud exhaust gets from the air, the ear and every microphone.

    The hiss stays out of it, or every pulse would squeeze it and make the engine chatter."""
    bias = 0.12
    body = shape(x, np.array([20, 1200, 2400, 4800, 20000]), np.array([0, 0, -6, -24, -60.0]))
    y = np.tanh(body / body.std() * drive + bias)
    return (y - y.mean()) / y.std() * body.std() + x - body


def render(flows, rpm, cycles, pulling, seed=5):
    """One finished loop from the simulated flows."""
    speed = np.clip(np.log2(rpm / 1000) / np.log2(6.5), 0, 1)
    if pulling:
        weights, low, tilt = PULLING, -2.0, -1.0 + 1.3 * speed
    else:
        weights, low, tilt = dict(COASTING), -2.0, -1.4 + 0.9 * speed
        idling = np.clip((1300 - rpm) / 540, 0, 1)
        for name in weights:
            weights[name] += (IDLING[name] - weights[name]) * idling
        low += (-5.0 - low) * idling
        tilt += (-0.5 - tilt) * idling
    sound = sum(weights[name] * part for name, part in parts(flows, rpm, cycles, seed).items())
    return saturate(balance(shape(sound, RUMBLE_F, RUMBLE_DB), rpm, low, tilt))


# -- loudness and crank angle --------------------------------------------------------------------


def loudness(x, rate=SAMPLE_RATE):
    """A-weighted level in dB."""
    power = np.abs(np.fft.rfft(x)) ** 2 * 2 / len(x) ** 2
    f2 = np.fft.rfftfreq(len(x), 1 / rate) ** 2
    a = 12194**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2))
    return 10 * np.log10(np.sum(power * a**2) + 1e-20) + 2.0


def orders(x, cycles, count=60):
    """Strength and phase of the multiples of the engine cycle, the skeleton of the sound."""
    spectrum = np.fft.rfft(x) / len(x)
    k = np.arange(1, count + 1) * cycles
    return np.where(k < len(spectrum), spectrum[np.minimum(k, len(spectrum) - 1)], 0)


def advance(x, cycles, by):
    """Turns a loop forward by a part of an engine cycle."""
    return np.fft.irfft(np.fft.rfft(x) * np.exp(2j * np.pi * np.arange(len(x) // 2 + 1) * by / cycles), len(x))


def line_up(x, cycles, reference, reference_cycles, rpm):
    """Turns a loop until its pulses fall on those of another one. Without this, two loops that play at once
    cancel each other's tones, because at every speed the sound needs a different part of a turn to get out."""
    a, b = orders(reference, reference_cycles), orders(x, cycles)
    k = np.arange(1, len(a) + 1)
    f = k * rpm / 120
    weight = np.sqrt(f / 300) / (1 + (f / 900) ** 2)
    turns = np.arange(1440) / 1440
    match = [np.sum(weight * a * np.conj(b * np.exp(2j * np.pi * k * t))).real for t in turns]
    return advance(x, cycles, turns[int(np.argmax(match))])


# -- starting ------------------------------------------------------------------------------------


def starter(crank_seconds, seconds, seed=11):
    """The starter motor turning the engine over: pinion teeth hitting the ring gear, slowed by every compression."""
    rng = np.random.default_rng(seed)
    n = int(round(seconds * SAMPLE_RATE))
    t = np.arange(n) / SAMPLE_RATE
    turn = np.zeros(n)
    angle = 0.35
    for i in range(n):
        squeeze = max(0.0, np.sin(4 * np.pi * angle)) ** 1.4
        angle += 265 * (1 - np.exp(-t[i] / 0.03)) * (1.07 - 0.26 * squeeze) / 60 / SAMPLE_RATE
        turn[i] = angle
    effort = np.maximum(0, np.sin(4 * np.pi * turn + 0.35)) ** 1.2
    cranking = t < crank_seconds

    teeth = (turn - turn[0]) * 118
    times = np.interp(np.arange(1, int(teeth[-1])), teeth, t) * SAMPLE_RATE
    spacing = np.gradient(times)
    pinion = rng.normal(size=11)
    hits = np.zeros(n)
    for j, place in enumerate(times + spacing * 0.10 * rng.normal(size=len(times))):
        i = int(place)
        if 0 <= i < n - 1:
            a = max(0.1, 1 + 0.27 * pinion[j % 11] + 0.36 * rng.normal())
            hits[i] += a * (1 - place + i)
            hits[i + 1] += a * (place - i)
    grind = fftconvolve(hits, casting(4, 450, 6500, 90, 0.05, 0.02))[:n]
    brushes = shape(rng.normal(size=n), np.array([20, 200, 700, 1500, 3500, 7000, 14000, 22050.0]),
                    np.array([-40, -16, -4, 0, -3, -9, -20, -30.0]))
    motor = grind / grind.std() + 0.6 * brushes / brushes.std()
    motor *= (0.5 + 0.5 * effort) * np.where(cranking, 1, np.exp(-(t - crank_seconds) / 0.035))

    s = np.arange(int(0.15 * SAMPLE_RATE)) / SAMPLE_RATE
    rock = np.exp(-s / 0.02) * np.sin(2 * np.pi * 58 * s) + 0.5 * np.exp(-s / 0.012) * np.sin(2 * np.pi * 113 * s)
    body = fftconvolve((effort - effort.mean()) * cranking, rock)[:n]
    clack = np.zeros(n)
    clack[int(0.004 * SAMPLE_RATE)], clack[int(0.017 * SAMPLE_RATE)] = 1, 0.5
    clack = fftconvolve(clack, casting(9, 700, 7000, 50, 0.03, 0.025))[:n]
    out = 0.28 * motor + 0.9 * body / np.abs(body).max() + 0.9 * clack / np.abs(clack).max()
    return out * np.minimum(1, (seconds - t) / 0.08)
