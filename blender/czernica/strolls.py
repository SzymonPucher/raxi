"""Stretches beside the streets where people can walk up and down without meeting a fence, a pole, a parked car or the traffic."""
import math

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

REACH, STEP = 24, 0.5       # how far from the passenger spot people go, and how closely the way is checked
ROOM = 0.45                 # free width needed on each side
SHORTEST = 7
PARKED = {'van': (1.0, 2.6)}        # half width and half length of a parked car
CAR = 0.9, 2.2


def slab(x, z, across, along, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return Polygon([(x + a * c + b * s, z - a * s + b * c) for a, b in ((-across, -along), (across, -along), (across, along), (-across, along))])


class Strolls:
    def __init__(self, streets, boxes, parked, trees):
        things = [slab(x, z, across, along, yaw) for x, _, z, across, _, along, yaw in boxes]
        things += [slab(x, z, *PARKED.get(model, CAR), yaw) for x, _, z, yaw, model, _ in parked]
        things += [Point(x, z).buffer(0.5 * scale, 4) for _, x, z, scale, _ in trees]
        self.things = shapely.STRtree([*things, *shapely.get_parts(streets.built)])
        self.road, self.beside_road, self.sidewalk = streets.driven.buffer(ROOM - 0.1), streets.driven.buffer(5), streets.walk
        for area in (self.road, self.beside_road, self.sidewalk):
            shapely.prepare(area)

    def near(self, x, z, ux, uz):
        """Both ends of the best way past (x, z), along a street that runs in direction (ux, uz). None where there is no room."""
        t = np.arange(-REACH, REACH + STEP, STEP)
        best, ends = 0, None
        for off in np.arange(-2.1, 2.2, 0.3):
            px, pz = x + ux * t - uz * off, z + uz * t + ux * off
            free = shapely.contains_xy(self.beside_road, px, pz) & ~shapely.contains_xy(self.road, px, pz)
            free[self.things.query(shapely.points(px, pz), predicate='dwithin', distance=ROOM)[0]] = False
            edges = np.flatnonzero(np.diff(free.astype(int), prepend=0, append=0))
            for i, j in zip(edges[::2], edges[1::2] - 1):
                length = t[j] - t[i]
                if length < SHORTEST or t[i] > 5 or t[j] < -5:
                    continue
                paved = shapely.contains_xy(self.sidewalk, px[i:j + 1], pz[i:j + 1]).mean()
                score = length * (0.5 + 0.5 * paved) - abs(off)
                if score > best:
                    best, ends = score, [round(float(v), 1) for v in (px[i], pz[i], px[j], pz[j])]
        return ends
