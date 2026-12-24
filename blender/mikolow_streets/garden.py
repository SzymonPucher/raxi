"""Gardens that are modelled closely, in the measures of their photos.

Places are given as (e, f): metres along the front of the house from one of its corners, and metres in front of it.
"""
import math
import random

from shapely.geometry import LineString, Polygon

import kit
from houses import look


class Axes:
    """The grid of metres that belongs to one house. `along` and `out` are directions (x, z): along its front and to the street."""

    def __init__(self, corner, along, out):
        self.corner, self.along, self.out = corner, along, out
        self.facing = math.atan2(*out)          # the yaw of a thing that looks to the street
        self.turn = math.atan2(along[1], along[0])          # for pictures that lie along the house

    def world(self, e, f):
        return tuple(self.corner[k] + self.along[k] * e + self.out[k] * f for k in (0, 1))

    def way(self, e, f):
        """A direction of the grid as one of the map."""
        return tuple(self.along[k] * e + self.out[k] * f for k in (0, 1))

    def area(self, *points):
        return Polygon([self.world(e, f) for e, f in points])


class Garden:
    """What lies, stands and grows around one house."""

    def __init__(self, scene, name, axes, left):
        """`left` is the ground that may be paved. Every surface takes its share, so the first one that is laid wins."""
        self.scene, self.land, self.axes, self.left = scene, scene.land, axes, left
        self.m = scene.model(f'{name} garden')
        self.paving = scene.model(f'{name} paving', 'paint')
        self.earth = None          # ground that is heaped up here, see earthwork.py

    def lay(self, look_text, *points, fine=1.0, shade=None):
        """Covers what is still free of an outline."""
        shape = self.axes.area(*points)
        free, self.left = self.left.intersection(shape), self.left.difference(shape)
        if self.earth:
            self.earth.lay(free.intersection(self.earth.shape), look_text, 0.045, shade, self.axes.turn, fine)
            free = free.difference(self.earth.shape)
        self.scene.pave(self.paving, free, look_text, 0.075, shade and (lambda x, z: shade), self.axes.turn, fine, 0.005)

    def ground(self, e, f):
        return self.land.height(*self.axes.world(e, f))

    def at(self, e, f, up):
        x, z = self.axes.world(e, f)
        return x, self.land.height(x, z) + up, z

    def grow(self, name, e, f, size=1.0, tint='ffffff', tall=1.0, yaw=0.0):
        """A plant of the kit, built into this garden because it stands there only once."""
        x, y, z = self.at(e, f, 0.05)
        kit.build_in(self.m, name, x, y, z, yaw, size, tint, tall)

    # -- things with edges --------------------------------------------------------------------------

    def wall(self, text, a, b, thick, high, low=-0.3, shades=(0.82, 1.0)):
        """A straight wall from a to b, level on top. It stops the taxi. Its bricks have their real size."""
        m, (ax, az), (bx, bz) = self.m, self.axes.world(*a), self.axes.world(*b)
        long, yaw = math.dist((ax, az), (bx, bz)), -math.atan2(bz - az, bx - ax)
        foot = min(self.ground(*a), self.ground(*b))
        m.place(ax, foot, az, yaw)
        m.paint(*look(text))
        m.tile /= 1.5
        m.box(0, low, -thick / 2, long, high, thick / 2, 'd', shades)
        m.place()
        self.scene.fences.boxes.append((ax, az, bx, bz, high))

    def strip(self, points, thick, high):
        """A low edging that follows the ground."""
        line = LineString(points)
        parts = [line.interpolate(d).coords[0] for d in [k * line.length / max(1, round(line.length / 0.7)) for k in range(max(1, round(line.length / 0.7)) + 1)]]
        for p, q in zip(parts, parts[1:]):
            self.m.beam(self.at(*p, high / 2), self.at(*q, high / 2), thick, high)

    def box(self, text, e0, f0, e1, f1, low, high):
        x, y, z = self.at((e0 + e1) / 2, (f0 + f1) / 2, 0.0)
        self.m.place(x, y, z, self.axes.facing)
        self.m.paint(*look(text))
        self.m.box(-abs(e1 - e0) / 2, low, -abs(f1 - f0) / 2, abs(e1 - e0) / 2, high, abs(f1 - f0) / 2)
        self.m.place()

    def bin(self, e, f, size, colour, sticker=False, turn=0.0):
        """A wheeled bin with its front to the street."""
        m, (x, y, z), start = self.m, self.at(e, f, 0.075), len(self.m.faces)
        m.place(x, y, z, self.axes.facing + turn)
        m.paint('Plain', colour)
        foot, rim, ring = (0.2, 0.21), (0.25, 0.3), [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
            m.quad((ax * foot[0], 0.05, az * foot[1]), (bx * foot[0], 0.05, bz * foot[1]), (bx * rim[0], 0.9, bz * rim[1]), (ax * rim[0], 0.9, az * rim[1]), None, [0.7, 0.7, 1, 1])
        m.box(-0.265, 0.86, -0.32, 0.265, 0.93, 0.32, '', [0.8, 0.95])
        m.box(-0.285, 0.955, -0.34, 0.285, 0.99, 0.35, 't', [0.85, 1.05])          # the lid, which rises to the middle
        top = [(-0.285, 0.99, 0.35), (0.285, 0.99, 0.35), (0.25, 1.05, 0.2), (-0.25, 1.05, 0.2)], [(-0.25, 1.05, 0.2), (0.25, 1.05, 0.2), (0.25, 1.07, -0.22), (-0.25, 1.07, -0.22)]
        for face in top:
            m.towards(face, (0, 1, 0), None, [1.1] * 4)
        m.towards([(-0.25, 1.07, -0.22), (0.25, 1.07, -0.22), (0.285, 0.99, -0.34), (-0.285, 0.99, -0.34)], (0, 1, -1), None, [0.9] * 4)
        for k in (-1, 1):
            m.towards([(k * 0.285, 0.99, 0.35), (k * 0.25, 1.05, 0.2), (k * 0.25, 1.07, -0.22), (k * 0.285, 0.99, -0.34)], (k, 1, 0), None, [0.95] * 4)
        with m.seen('near'):
            m.beam((-0.25, 0.97, -0.41), (0.25, 0.97, -0.41), 0.035, 0.035)
            for k in (-1, 1):
                m.beam((k * 0.23, 0.93, -0.32), (k * 0.23, 0.97, -0.41), 0.04, 0.04)
                m.paint('Plain', colour)
                m.quad((k * 0.13 - 0.012, 0.16, 0.232), (k * 0.13 + 0.012, 0.16, 0.232), (k * 0.14 + 0.012, 0.8, 0.3), (k * 0.14 - 0.012, 0.8, 0.3), None, [0.62, 0.62, 0.8, 0.8])
                m.paint('Plain', '24282b')
                m.tube((k * 0.19, 0.03, -0.22), (k * 0.25, 0.03, -0.22), 0.1, 8, cap=True)
            if sticker:
                for (low, high), look_text in (((0.52, 0.74), 'e9eeee'), ((0.68, 0.74), 'c8463c')):
                    m.paint('Plain', look_text)
                    lie = 0.003 if high - low > 0.1 else 0.005
                    m.quad((-0.12, low, 0.206 + 0.106 * low + lie), (0.13, low, 0.206 + 0.106 * low + lie), (0.13, high, 0.206 + 0.106 * high + lie), (-0.12, high, 0.206 + 0.106 * high + lie))
        m.place()
        if size != 1.0:
            m.faces[start:] = [([(x + (p[0] - x) * size, y + (p[1] - y) * size, z + (p[2] - z) * size) for p in points], *rest) for points, *rest in m.faces[start:]]

    # -- plants -------------------------------------------------------------------------------------

    def leaves(self, places, colours, size, seed, out=(0.0, 1.0)):
        """Bunches of a creeper that hang at (e, f, height). `out` is the way they look, in the axes of the garden."""
        rng, m, (fx, fz) = random.Random(f'leaves{seed}'), self.m, self.axes.way(*out)
        n = math.hypot(fx, fz)
        for e, f, y in places:
            m.paint('VineLeaves', rng.choice(colours))
            swing = rng.uniform(-0.45, 0.45)
            right = (fz / n * math.cos(swing) + fx / n * math.sin(swing), -fx / n * math.cos(swing) + fz / n * math.sin(swing))
            m.tuft(self.at(e + rng.uniform(-0.04, 0.04), f + rng.uniform(-0.03, 0.03), y), right, size * rng.uniform(0.85, 1.2), -0.75 * math.pi + rng.uniform(-0.4, 0.4), rng.uniform(0.75, 1.1))

    def cushion(self, e, f, wide, high, deep, colour, shoots, count, seed, blade=0.12):
        """A low plant: a flat body with short shoots."""
        m, (x, y, z) = self.m, self.at(e, f, 0.03)
        m.place(x, y, z, self.axes.facing - math.pi)
        kit.body(m, (0, high * 0.35, 0), (wide, high * 0.6, deep), colour, seed, 8, 4, 0.18, 0.55, 1.05, far=None, foot=0.0)
        kit.feathers(m, kit.round_spots((0, high * 0.35, 0), (wide, high * 0.6, deep), count, seed, 0.0), blade, seed, shoots, 0.7, 0.7, 1.1)
        m.place()
