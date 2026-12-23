"""Simulates the taxi's engine and writes the sounds the game loads.

    pip install numpy scipy numba soundfile
    python audio/engine/build_engine_sounds.py

Writes audio/taxi_engine.flac (all loops and the starter motor in one recording) and
src/audio/engineLoops.json (where each one is). Takes about 90 seconds on four cores.
"""

import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile

from engine import FULL_THROTTLE_AREA, run
from sound import line_up, loudness, render, resample, starter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECORDING = os.path.join(ROOT, 'audio', 'taxi_engine.flac')
INDEX = os.path.join(ROOT, 'src', 'audio', 'engineLoops.json')

FILE_RATE = 32000
# Every position in the file is a multiple of 10 ms: a whole number of samples at 32, 44.1 and 48 kHz alike,
# so loops stay in step after the browser has converted the recording to its own rate
GRID = 0.01
# Each loop carries a bit of its own other end on both sides, for the browser's sample rate converter
GUARD = 0.01

# Engine cycles and seconds of each loop. 120 * cycles / seconds is its speed in turns per minute.
PULLING = [(13, 1.68), (13, 1.36), (16, 1.32), (18, 1.20), (22, 1.18), (27, 1.16), (34, 1.17), (42, 1.16), (52, 1.15),
           (64, 1.14)]
COASTING = [(25, 3.95), (13, 1.63), (13, 1.32), (16, 1.29), (19, 1.22), (24, 1.24), (29, 1.20), (36, 1.19), (45, 1.19),
            (56, 1.18), (66, 1.17)]
MISFIRING = [(25, 3.95), (13, 1.36), (18, 1.20), (27, 1.16), (42, 1.16), (64, 1.14)]

CRANK_SECONDS = 0.85  # as in src/audio/Drivetrain.ts


def rpm_of(loop):
    return 120 * loop[0] / loop[1]


def is_pulling(kind, loop):
    """Loops are at full throttle or with the throttle shut. Below 900 rpm the engine only ever idles."""
    return kind == 'pulling' or (kind == 'misfiring' and rpm_of(loop) > 900)


def simulate(kind, loop):
    rpm, misfiring = rpm_of(loop), kind == 'misfiring'
    if is_pulling(kind, loop):
        conditions = dict(throttle_area=FULL_THROTTLE_AREA, burn=(2.05e6, -12, 58), variation=(0.02, 1.5, 0.04))
    else:
        conditions = dict(throttle_area=5.25e-8 * rpm * (1.15 if misfiring else 1), burn=(1.9e6, -16, 75),
                          variation=(0.08, 4, 0.10))
    return run(rpm, cycles=loop[0], seed=int(rpm), dead=(2,) if misfiring else (), **conditions)


def make_loop(job):
    kind, loop = job
    return render(simulate(kind, loop), rpm_of(loop), loop[0], is_pulling(kind, loop))


def wanted_level(kind, loop):
    """dB(A), relative to full throttle at the red line. A real engine idles far more quietly, but in the game it
    has to be heard next to the music."""
    rpm = rpm_of(loop)
    level = 3 * np.log2(rpm / 6500)
    if not is_pulling(kind, loop):
        level += -5.5 + 3 * np.clip((1300 - rpm) / 540, 0, 1)
    return level


def line_up_all(loops, sounds):
    """Neighbours in speed play together, and so do pulling, coasting and misfiring at the same speed."""

    def match(kind, i, other_kind, j):
        sounds[kind][i] = line_up(sounds[kind][i], loops[kind][i][0], sounds[other_kind][j], loops[other_kind][j][0],
                                  rpm_of(loops[kind][i]))

    for i in range(1, len(loops['pulling'])):
        match('pulling', i, 'pulling', i - 1)
    for kind in ('coasting', 'misfiring'):
        speeds = [rpm_of(loop) for loop in loops[kind]]
        first = int(np.argmin(np.abs(np.array(speeds) - 1450)))
        nearest = int(np.argmin([abs(rpm_of(loop) - speeds[first]) for loop in loops['pulling']]))
        match(kind, first, 'pulling', nearest)
        for i in range(first + 1, len(speeds)):
            match(kind, i, kind, i - 1)
        for i in range(first - 1, -1, -1):
            match(kind, i, kind, i + 1)


def main():
    loops = {'pulling': PULLING, 'coasting': COASTING, 'misfiring': MISFIRING}
    jobs = [(kind, loop) for kind, group in loops.items() for loop in group]
    # The longest first keeps all cores busy to the end
    order = sorted(range(len(jobs)), key=lambda j: -(jobs[j][1][1] * (1 + 8 / jobs[j][1][0])))
    with ProcessPoolExecutor() as pool:
        done = dict(zip(order, pool.map(make_loop, [jobs[j] for j in order])))
    sounds = {kind: [done[jobs.index((kind, loop))] for loop in group] for kind, group in loops.items()}
    line_up_all(loops, sounds)

    clips, index = [], {}
    position = 0

    def add(clip, guard):
        nonlocal position
        clips.append(clip)
        start = position + guard
        position = round(position + len(clip) / FILE_RATE, 6)
        return round(start, 6)

    for kind, group in loops.items():
        index[kind] = []
        for loop, sound in zip(group, sounds[kind]):
            sound = resample(sound, FILE_RATE)
            sound *= 10 ** ((wanted_level(kind, loop) - loudness(sound, FILE_RATE)) / 20)
            guard = int(GUARD * FILE_RATE)
            clip = np.concatenate([sound[-guard:], sound, sound[:guard]])
            index[kind].append({'rpm': round(rpm_of(loop), 3), 'start': add(clip, GUARD), 'seconds': loop[1]})
    seconds = CRANK_SECONDS + 0.3
    sound = resample(starter(CRANK_SECONDS, seconds), FILE_RATE)
    sound *= 10 ** ((-12 - loudness(sound[: int(CRANK_SECONDS * FILE_RATE)], FILE_RATE)) / 20)
    index['starter'] = {'start': add(sound, 0), 'seconds': seconds}

    recording = np.concatenate(clips)
    recording *= 0.95 / np.abs(recording).max()
    # 13 bits are plenty under an engine, and FLAC stores the three empty ones for free
    soundfile.write(RECORDING, np.round(recording * 4096) / 4096, FILE_RATE, format='FLAC', subtype='PCM_16')
    with open(INDEX, 'w') as f:
        json.dump(index, f, indent=1)
        f.write('\n')
    print(f'{position:.1f} s, {os.path.getsize(RECORDING) / 1e6:.2f} MB')


if __name__ == '__main__':
    main()
