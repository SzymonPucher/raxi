"""The taxi's engine in numbers: a 2.5 l four-cylinder like the one in the 2020 Mazda 6 the taxi is shaped like.

89 x 100 mm, 13:1, firing order 1-3-4-2, a 4-2-1 exhaust header with one catalyst, a resonator and a silencer.
Pipe lengths and boxes are estimates, chosen so the tone matches recordings of comparable engines.
"""

import numpy as np

from gas import INTAKE, P0, TAILPIPE, simulate

SAMPLE_RATE = 44100
OVERSAMPLE = 3
DT = 1.0 / (SAMPLE_RATE * OVERSAMPLE)
CELL = 0.0125  # m of pipe per cell

GAMMA_EXHAUST, GAMMA_AIR = 1.34, 1.40
FULL_THROTTLE_AREA = 3.2e-3  # m2

# What a pipe end is joined to
VOLUME, OPEN_AIR, PIPE = 0, 1, 2
PLENUM, THROTTLE_BODY, AIRBOX = 8, 9, 10  # volumes; 0..3 are the exhaust ports, 4..7 the intake ports

# Crank angle at which each cylinder starts its power stroke
FIRING_OFFSETS = np.array([0.0, 3 * np.pi, 1 * np.pi, 2 * np.pi])


def disc(diameter_mm):
    return np.pi / 4 * (diameter_mm * 1e-3) ** 2


class Pipe:
    """Built from sections: length (m), area at the start and end (m2), wall temperature (K), damping (1/s),
    and optionally friction and heat transfer factors."""

    def __init__(self, sections, gamma, left, right):
        self.gamma, self.left, self.right = gamma, left, right
        sections = [s + (0.006, 2.0)[len(s) - 5 :] for s in sections]
        length = np.array([s[0] for s in sections])
        ends = np.cumsum(length)
        total = ends[-1]
        self.n = max(6, int(round(total / CELL)))
        self.dx = total / self.n
        edges = np.linspace(0, total, self.n + 1)
        middle = 0.5 * (edges[1:] + edges[:-1])

        def section_at(x):
            return min(int(np.searchsorted(ends, x, 'right')), len(sections) - 1)

        def area_at(x):
            k = section_at(x)
            f = (x - ends[k] + length[k]) / length[k]
            return sections[k][1] * (1 - f) + sections[k][2] * f

        def constant(column):
            return np.array([sections[section_at(x)][column] for x in middle])

        self.face = np.array([area_at(min(max(x, 1e-9), total - 1e-9)) for x in edges])
        self.area = np.array([area_at(x) for x in middle])
        self.wall_temperature = constant(3)
        self.damping = constant(4)
        diameter = np.sqrt(4 * self.area / np.pi)
        self.friction = 2 * constant(5) / diameter
        self.heat_transfer = constant(6) * constant(5) / 2 * 4 / diameter


def build_pipes():
    d = disc
    pipes = []
    # 4-2-1 header: cylinders 1 and 4 meet, 2 and 3 meet, then both pairs
    for cylinder, length in enumerate((0.38, 0.43, 0.42, 0.36)):
        pair = 4 if cylinder in (0, 3) else 5
        pipes.append(Pipe([(0.07, d(34), d(37), 620, 0), (length - 0.07, d(37), d(39), 850, 0)],
                          GAMMA_EXHAUST, (VOLUME, cylinder), (PIPE, pair)))
    for length in (0.42, 0.46):
        pipes.append(Pipe([(length, d(46), d(46), 820, 0)], GAMMA_EXHAUST, (PIPE, 0), (PIPE, 6)))
    pipes.append(Pipe([
        (0.30, d(58), d(58), 780, 0),
        (0.05, d(58), d(98), 780, 30),
        (0.13, d(84), d(84), 800, 720, 0.02, 6.0),   # catalyst
        (0.05, d(98), d(55), 760, 30),
        (0.85, d(55), d(55), 620, 0),
        (0.02, d(55), d(88), 560, 100),
        (0.32, d(88), d(88), 540, 700),              # resonator
        (0.02, d(88), d(55), 540, 100),
        (1.25, d(55), d(55), 500, 0),
        (0.02, d(55), d(200), 450, 100),
        (0.50, d(200), d(200), 440, 2000),           # silencer
        (0.02, d(200), d(54), 440, 100),
        (0.32, d(54), d(54), 420, 0),
    ], GAMMA_EXHAUST, (PIPE, 0), (OPEN_AIR, TAILPIPE)))
    # Intake: airbox, throttle body, plenum and four runners
    for cylinder in range(4):
        pipes.append(Pipe([(0.36, d(46), d(42), 320, 0, 0.006, 1.0)], GAMMA_AIR,
                          (VOLUME, PLENUM), (VOLUME, 4 + cylinder)))
    pipes.append(Pipe([(0.40, d(66), d(66), 300, 5, 0.006, 1.0)], GAMMA_AIR,
                      (VOLUME, AIRBOX), (VOLUME, THROTTLE_BODY)))
    pipes.append(Pipe([(0.32, d(62), d(68), 298, 5, 0.006, 1.0)], GAMMA_AIR, (VOLUME, AIRBOX), (OPEN_AIR, INTAKE)))
    # Volume (m3), pressure, temperature, gamma
    volumes = np.array([[7e-5, P0, 900, GAMMA_EXHAUST]] * 4 + [[6e-5, P0, 320, GAMMA_AIR]] * 4 +
                       [[3.2e-3, P0, 310, GAMMA_AIR], [5e-4, P0, 300, GAMMA_AIR], [6e-3, P0, 298, GAMMA_AIR]])
    return pipes, volumes


def valve_area(opens, closes, lift_mm, diameter_mm, flow, steps=1440):
    """Effective flow area of a cylinder's two valves over the 720 degrees of a cycle."""
    x = (np.arange(steps) * 720.0 / steps - opens) / (closes - opens)
    lift = np.where((x >= 0) & (x <= 1), np.sin(np.pi * np.clip(x, 0, 1)) ** 1.5, 0) * lift_mm * 1e-3
    d = diameter_mm * 1e-3
    curtain = 2 * np.pi * d * lift
    throat = 2 * np.pi / 4 * (0.82 * d) ** 2
    return flow * curtain * throat / np.sqrt(curtain**2 + throat**2 + 1e-20)


VALVES = np.stack([valve_area(132, 372, 8.6, 30, 0.70), valve_area(346, 588, 9.6, 36, 0.68)])


def run(rpm, throttle_area, cycles, seed, burn, variation, speed_drift=0.0015, dead=(), warm_up=12):
    """Runs the engine at a steady speed and returns the flows and pressures of `cycles` engine cycles as one
    period of a loop: one more cycle is simulated, and fades into the first one.

    burn: heat per kg of charge (J), start and length of the burn (degrees of crank).
    variation: how much heat, start and length differ from one cycle to the next (standard deviations).
    dead: cylinders that do not fire.
    """
    pipes, volumes = build_pipes()
    rng = np.random.default_rng(seed)
    recorded = int(round(120.0 / rpm * SAMPLE_RATE * cycles)) * OVERSAMPLE
    warm_steps = int(round(recorded * warm_up / cycles))

    # The speed wanders a little, and the wandering repeats with the loop
    t = np.arange(recorded) / recorded
    wander = np.ones(recorded)
    for h in range(1, max(2, cycles // 3)):
        wander += speed_drift / np.sqrt(h) * np.sin(2 * np.pi * (h * t + rng.random())) * rng.normal()
    wander /= wander.mean()
    lead_in = np.tile(wander, warm_up // cycles + 2)[-warm_steps:]
    overlap = recorded // cycles
    omega = np.concatenate([lead_in, wander, wander[:overlap]]) * cycles * 4 * np.pi / (recorded * DT)

    luck = rng.normal(size=(4, cycles, 3))
    luck[:, :, 0] = np.clip(1 + variation[0] * luck[:, :, 0], 0.05, 1.5)
    luck[:, :, 0] *= (1 + 0.012 * np.array([0.6, -1.0, 0.8, -0.4]))[:, None]  # no two cylinders are the same
    luck[:, :, 1] *= variation[1]
    luck[:, :, 2] = np.clip(1 + variation[2] * luck[:, :, 2], 0.6, 1.6)
    for cylinder in dead:
        luck[cylinder, :, 0] = 0
    luck = np.roll(luck, warm_up % cycles, axis=1)

    def joined(name):
        return np.concatenate([getattr(p, name) for p in pipes])

    lengths = np.array([p.n for p in pipes], np.int64)
    dimensions = np.array([0.089, 0.100, 0.155, 13.0, 1.33, 450.0, 130.0, 0, *FIRING_OFFSETS])
    out = np.zeros((6, len(omega)))
    simulate(len(omega), DT, 0.0, omega, dimensions, VALVES, np.array(burn, float), luck,
             np.cumsum(lengths) - lengths, lengths, np.array([p.dx for p in pipes]),
             joined('area'), joined('face'), joined('friction'), joined('damping'), joined('wall_temperature'),
             joined('heat_transfer'), np.array([p.gamma for p in pipes]),
             np.array([p.left[0] for p in pipes], np.int64), np.array([p.left[1] for p in pipes], np.int64),
             np.array([p.right[0] for p in pipes], np.int64), np.array([p.right[1] for p in pipes], np.int64),
             volumes, np.array([[THROTTLE_BODY, PLENUM, throttle_area]]),
             np.array([[0, 1, 2, 3], [4, 5, 6, 7]]), out)
    out = out[:, warm_steps:]
    fade = np.linspace(0, 1, overlap)
    out[:, :overlap] = out[:, :overlap] * fade + out[:, recorded:] * (1 - fade)
    return out[:, :recorded]
