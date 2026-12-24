"""Fences, garden walls, gates and hedges along a line on the ground.

A style is a line of words:

    'panel=Pickets:5a3a2c high=1.2 post=Brick:b5533c step=2.5 wide=0.38 base=Brick:b5533c low=0.4 hedge=5b7a34:1.6'

panel   what fills a bay: a cut-out from pictures.py or a filled picture (Boards, Slats, Panel ...)
high    height of the whole fence; low is that of the wall under it, `base` the look of that wall
post    look of the posts, `wide` across, every `step` metres, `tall` metres high, with a `cap` of another colour
hedge   colour and height of a hedge right behind the fence; `green` lets creepers cover part of it
foot    height at which the panel begins, for guard rails
"""
import math
import random

import shapely
from shapely.geometry import LineString
from shapely.ops import substring, unary_union

from houses import look
from mesh import mix, scale
from pictures import CUTOUTS

STRETCHED = {'Guardrail', 'Cushions'}          # pictures that always show their whole height


def parse(text):
    style = dict(word.split('=', 1) for word in text.split())
    for key in ('high', 'low', 'step', 'wide', 'tall', 'gate_high', 'foot', 'base_wide'):
        if key in style:
            style[key] = float(style[key])
    return style


def pieces(land, line, longest=60.0):
    """The line cut where the ground bends: (x0, z0, y0, x1, z1, y1, length, metres from the start)."""
    points = land.ground.along(list(line.coords), longest)
    out, at = [], 0.0
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        n = math.dist((ax, az), (bx, bz))
        if n > 0.02:
            out.append((ax, az, land.height(ax, az), bx, bz, land.height(bx, bz), n, at))
        at += n
    return out


def strip(m, piece, y0, y1, out=0.0, repeat=None, both=True, shades=None):
    """An upright band on a piece of line, `out` metres to its right, between two heights above the ground."""
    ax, az, ay, bx, bz, by, n, at = piece
    ox, oz = -(bz - az) / n * out, (bx - ax) / n * out
    a, b = (ax + ox, az + oz), (bx + ox, bz + oz)
    tile = m.tile
    u0, u1 = (at / tile, (at + n) / tile) if repeat is None else (at * repeat, (at + n) * repeat)
    shift = math.floor(u0)
    u0, u1 = u0 - shift, u1 - shift
    v = 1.0 if m.picture in CUTOUTS or m.picture in STRETCHED else (y1 - y0) / tile
    quad = [(a[0], ay + y0, a[1]), (b[0], by + y0, b[1]), (b[0], by + y1, b[1]), (a[0], ay + y1, a[1])]
    uv = [(u0, v), (u1, v), (u1, 0.0), (u0, 0.0)]
    m.face(quad, uv, shades)
    if both and m.picture not in CUTOUTS:
        m.face(quad[::-1], uv[::-1], shades[::-1] if shades else None)


def bar(m, piece, y0, y1, thick, out=0.0, top=True, shades=None, repeat=None):
    """A wall along a piece of line."""
    ax, az, ay, bx, bz, by, n, at = piece
    strip(m, piece, y0, y1, out + thick / 2, repeat, False, shades)
    back = (bx, bz, by, ax, az, ay, n, at)
    strip(m, back, y0, y1, thick / 2 - out, repeat, False, shades)
    if top:
        ox, oz = -(bz - az) / n, (bx - ax) / n
        p, q = out + thick / 2, out - thick / 2
        m.quad((ax + ox * p, ay + y1, az + oz * p), (bx + ox * p, by + y1, bz + oz * p),
               (bx + ox * q, by + y1, bz + oz * q), (ax + ox * q, ay + y1, az + oz * q))


def post(m, x, y, z, yaw, wide, y0, y1, cap=None, picture=None):
    m.place(x, y, z, yaw)
    h = wide / 2
    if wide < 0.09:          # a thin post is three-sided to save faces
        r = wide * 0.62
        pts = [(math.sin(k * 2.0944) * r, math.cos(k * 2.0944) * r) for k in range(3)]
        for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
            m.quad((ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az))
    else:
        m.box(-h, y0, -h, h, y1, h, 'd' if not cap else 'du')
        if cap:
            m.paint('Plain', cap)
            o = h + 0.045
            m.box(-o, y1, -o, o, y1 + 0.07, o, 'd')
    m.place()


def by_height(high):
    """How far away a fence is drawn (Model.seen): low ones cannot be made out from far."""
    return '' if high >= 2.2 else 'mid'


class Fence:
    """Draws fences into a model and collects what cars bump into."""

    def __init__(self, land, walls):
        self.land, self.walls = land, walls          # the ground and the houses that stand on it so far
        self.boxes = []          # x0, z0, x1, z1, height

    def outdoors(self, line):
        """What is left of a line outside of all houses."""
        indoors = [poly.buffer(-0.05) for poly in self.walls.near(line)]
        return shapely.get_parts(line.difference(unary_union(indoors))) if indoors else [line]

    def solid(self, line, height):
        for ax, az, ay, bx, bz, by, n, _ in pieces(self.land, line, 14.0):
            self.boxes.append((ax, az, bx, bz, height))

    def run(self, m, line, text, seed=0):
        """One fence from one end of the line to the other."""
        style = parse(text) if isinstance(text, str) else text
        if line.length < 0.5:
            return
        rng = random.Random(f'fence{seed}{line.coords[0]}')
        high = style.get('high', 1.25)
        with m.seen(by_height(high)):
            self._posts_and_panels(m, line, style)
        if 'green' in style:
            thin = 'panel' in style and look(style['panel'])[0] in CUTOUTS          # what grows on an open fence is seen from both sides
            self.creeper(m, line, style['green'], high, rng, (0.08,) if thin else (0.12, -0.12))
        if 'hedge' in style:
            colour, tall, loose = (style['hedge'].split(':') + ['1.5', '0'][len(style['hedge'].split(':')) - 1:])[:3]
            off = 0.55 if style.get('hedge_side', 'left') == 'left' else -0.55
            behind = line.simplify(0.2).parallel_offset(abs(off), 'left' if off > 0 else 'right', join_style='mitre', mitre_limit=2)
            for part in self.outdoors(behind) if behind.geom_type == 'LineString' else []:
                if part.length > 1:
                    self.hedge(m, part, colour, float(tall), 1.3 if float(loose) else 0.8, seed, float(loose))
        self.solid(line, max(1.0, high))

    def _posts_and_panels(self, m, line, style):
        high, low = style.get('high', 1.25), style.get('low', 0.0)
        parts = list(line.simplify(0.12).coords)
        if 'base' in style and low:
            m.paint(*look(style['base']))
            for piece in pieces(self.land, LineString(parts)):
                bar(m, piece, -0.35, low, style.get('base_wide', 0.24), shades=[0.8, 0.8, 1, 1])
        for a, b in zip(parts, parts[1:]):
            n = math.dist(a, b)
            if n < 0.3:
                continue
            step = style.get('step', 2.5)
            bays = max(1, round(n / step))
            segment = LineString([a, b])
            if 'panel' in style:
                picture, colour = look(style['panel'])
                m.paint(picture, colour)
                repeat = bays / n if picture in ('PicketsArch', 'BarsOrnate', 'Hoops') else None
                foot = low + (0.03 if picture in CUTOUTS else 0.0)
                for piece in pieces(self.land, segment):
                    if picture in CUTOUTS:
                        strip(m, piece, foot, high, 0, repeat)
                    else:
                        bar(m, piece, style.get('foot', foot - (0.25 if not low else 0)), high, 0.06, shades=[0.86, 0.86, 1, 1])
            if 'post' in style:
                wide, tall = style.get('wide', 0.06), style.get('tall', high + 0.04)
                yaw = -math.atan2(b[1] - a[1], b[0] - a[0])
                for k in range(bays + (1 if b == parts[-1] else 0)):
                    x, z = a[0] + (b[0] - a[0]) * k / bays, a[1] + (b[1] - a[1]) * k / bays
                    m.paint(*look(style['post']))
                    post(m, x, self.land.height(x, z), z, yaw, wide, -0.3, tall, style.get('cap'))

    def gate(self, m, a, b, text, height=None, opened=0.0):
        """A gate between two posts. `opened` swings its leaves inwards by that many degrees."""
        style = parse(text) if isinstance(text, str) else text
        picture, colour = look(style.get('gate', style.get('panel', 'Bars:3a3d40')))
        high = height or style.get('gate_high', style.get('high', 1.3))
        n = math.dist(a, b)
        yaw = -math.atan2(b[1] - a[1], b[0] - a[0])
        ya, yb = self.land.height(*a), self.land.height(*b)
        wide = max(0.1, style.get('wide', 0.1))
        with m.seen('mid'):
            for (x, z), y in ((a, ya), (b, yb)):
                m.paint(*look(style.get('gate_post', style.get('post', 'Plain:3a3d40'))))
                post(m, x, y, z, yaw, wide, -0.3, max(style.get('tall', 0), high + 0.1), style.get('cap'))
            leaves = 2 if n > 2.4 and not style.get('slide') else 1
            for k in range(leaves):
                hinge, other = (a, b) if k == 0 else (b, a)
                t = 1 / leaves
                turn = math.radians(opened) * (1 if k == 0 else -1)
                dx, dz = (other[0] - hinge[0]) * t, (other[1] - hinge[1]) * t
                ex, ez = dx * math.cos(turn) - dz * math.sin(turn), dx * math.sin(turn) + dz * math.cos(turn)
                p, q = (hinge[0] + ex * 0.04, hinge[1] + ez * 0.04), (hinge[0] + ex * 0.985, hinge[1] + ez * 0.985)
                y0 = max(ya, yb) + 0.07 if not opened else self.land.height(*hinge) + 0.1
                m.paint(picture, colour)
                if picture in CUTOUTS:
                    m.pane((p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y0 + high - 0.07, q[1]), (p[0], y0 + high - 0.07, p[1]), max(1, round(n / leaves / m.tile)))
                else:
                    quad = [(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y0 + high - 0.07, q[1]), (p[0], y0 + high - 0.07, p[1])]
                    m.face(quad)
                    m.face(quad[::-1])
                m.paint('Plain', scale(colour, 0.9))
                for y in (y0, y0 + high - 0.07):
                    m.beam((p[0], y, p[1]), (q[0], y, q[1]), 0.05, 0.05)
        if not opened:
            self.boxes.append((a[0], a[1], b[0], b[1], high))

    def hedge(self, m, line, colour, high, wide=0.8, seed=0, loose=0.0):
        """A clipped hedge, or with `loose` an uneven one. The leaves in front of its faces are only drawn nearby."""
        rng = random.Random(f'hedge{seed}{line.coords[0]}')
        parts = pieces(self.land, line, 3.2 if loose else 9.0)
        if not parts:
            return
        # Height, half width and sideways shift where two pieces meet.
        knots = [(high * (1 + rng.uniform(-loose, loose)), wide / 2 * (1 + rng.uniform(-loose, loose) * 0.8), rng.uniform(-loose, loose) * 0.5)
                 for _ in range(len(parts) + 1)]
        if loose:          # it slopes down and tapers off at both ends
            end = 1 - min(0.5, loose * 2.5)
            for k in (0, -1):
                knots[k] = (knots[k][0] * end, knots[k][1] * end * 0.95, knots[k][2])
        # Which way is sideways: across a piece, and halfway between two pieces where they meet.
        across = [(-(bz - az) / n, (bx - ax) / n) for ax, az, _, bx, bz, _, n, _ in parts]
        turns = [across[0]]
        for p, q in zip(across, across[1:]):
            k = max(0.55, (1 + p[0] * q[0] + p[1] * q[1]) / 2)
            turns.append(((p[0] + q[0]) / 2 / k, (p[1] + q[1]) / 2 / k))
        turns.append(across[-1])

        def section(x, z, y, ox, oz, knot):
            h, w, shift = knot
            rim = [(-w, -0.25), (-w * 1.04, h * 0.45), (-w * 0.92, h * 0.86), (-w * 0.55, h), (w * 0.55, h), (w * 0.92, h * 0.86), (w * 1.04, h * 0.45), (w, -0.25)]
            return [(x + ox * (s + shift), y + t, z + oz * (s + shift)) for s, t in rim]
        dark = [0.5, 0.86, 1.05, 1.16, 1.16, 1.05, 0.86, 0.5]
        with m.seen('' if high >= 1.7 else 'mid'):
            for k, piece in enumerate(parts):
                ax, az, ay, bx, bz, by, n, at = piece
                (ox, oz), (px, pz) = turns[k], turns[k + 1]
                m.paint('Foliage', colour)
                a, b = section(ax, az, ay, ox, oz, knots[k]), section(bx, bz, by, px, pz, knots[k + 1])
                u0, u1 = at / m.tile % 1, at / m.tile % 1 + n / m.tile
                v = [0.0]
                for p, q in zip(a, a[1:]):
                    v.append(v[-1] + math.dist(p, q) / m.tile)
                for i in (range(7) if high > 1.0 else (0, 2, 3, 4, 6)):
                    j = i + 1
                    if high <= 1.0 and i in (0, 6):
                        i, j = (0, 2) if i == 0 else (5, 7)
                    m.face([a[i], a[j], b[j], b[i]], [(u0, v[i]), (u0, v[j]), (u1, v[j]), (u1, v[i])], [dark[i], dark[j], dark[j], dark[i]])
                for ring, first in ((a, k == 0), (b[::-1], k == len(parts) - 1)):
                    if first:
                        m.face(ring[::-1], None, [dark[i] for i in (range(7, -1, -1))])
                # Loose leaves in front of both faces and along the top.
                m.paint('Thicket', mix(colour, 'c8d480', 0.12))
                r = n / 1.0
                for i, j, d in ((0, 2, -1), (5, 7, 1)):
                    p, q, s, t = a[i], b[i], b[j], a[j]
                    lift = [(e[0] + x * d * 0.1, e[1], e[2] + z * d * 0.1) for e, x, z in ((p, ox, oz), (q, px, pz), (s, px, pz), (t, ox, oz))]
                    lift = lift if d < 0 else [lift[3], lift[2], lift[1], lift[0]]
                    tall = max(1.0, high * 0.86)
                    m.face([lift[0], lift[1], lift[2], lift[3]], [(at % 1, tall), (at % 1 + r, tall), (at % 1 + r, 0), (at % 1, 0)], [0.6, 0.6, 1.1, 1.1])
                for i, d in ((3, -1), (4, 1)):
                    p, q = a[i], b[i]
                    top = [(p[0], p[1] - 0.1, p[2]), (q[0], q[1] - 0.1, q[2]),
                           (q[0] + px * d * 0.12, q[1] + 0.17, q[2] + pz * d * 0.12), (p[0] + ox * d * 0.12, p[1] + 0.17, p[2] + oz * d * 0.12)]
                    m.face(top, [(at % 1, 0.3), (at % 1 + r, 0.3), (at % 1 + r, 0.0), (at % 1, 0.0)], [0.9, 0.9, 1.2, 1.2])
        self.solid(line, high)

    def creeper(self, m, line, colour, high, rng, sides=(0.12, -0.12)):
        """Ivy or Virginia creeper that has climbed a fence in patches: high in the middle, low at both ends."""
        at = rng.uniform(0, 2)
        while at < line.length - 0.8:
            n = min(rng.uniform(1.6, 5.0), line.length - at)
            self.climb(m, substring(line, at, at + n), mix(colour, 'b8a040', rng.uniform(0, 0.25)), high, rng, sides)
            at += n + rng.uniform(0.3, 3.5)

    def climb(self, m, line, colour, high, rng, sides):
        """One patch of it: tufts of leaves one above the other."""
        n = line.length
        (ax, az), (bx, bz) = line.coords[0], line.coords[-1]
        w = math.dist((ax, az), (bx, bz)) or 1.0
        ux, uz = (bx - ax) / w, (bz - az) / w
        count = max(2, round(n / 0.72))
        for out in sides:
            for k in range(count):
                s = min(n, (k + rng.uniform(0.25, 0.75)) * n / count)
                p = line.interpolate(s)
                top = high * (1.02 - 0.72 * abs(2 * s / n - 1) ** 2.4) * rng.uniform(0.72, 1.08)
                y = rng.uniform(0.15, 0.35)
                while y < max(top - 0.25, 0.4):
                    m.paint(rng.choice(('FruitLeaves', 'OakLeaves')), mix(colour, 'c8c070', rng.uniform(0, 0.16)))
                    x, z = p.x - uz * out, p.y + ux * out
                    m.tuft((x, self.land.height(p.x, p.y) + y, z), (ux, uz) if out > 0 else (-ux, -uz), rng.uniform(0.95, 1.35), rng.uniform(0, 6.28), 0.72 + 0.4 * y / high)
                    y += rng.uniform(0.5, 0.7)

    def hang(self, m, line, colours, top, rng, out, share):
        """Creeper that hangs over the top of a wall like a curtain with an uneven edge. It covers about `share` of the wall."""
        turn, tone = rng.uniform(0, 6.28), {}

        def depth(s):
            return top * min(1.0, share * 1.15 + 0.32 * math.sin(s * 0.23 + turn) + 0.22 * math.sin(s * 0.91 + turn * 2))

        def colour(s):
            a, t = int(s // 5), s / 5 % 1
            pair = [tone.setdefault(k, rng.choice(colours)) for k in (a, a + 1)]
            return tuple(int(mix(*pair, t)[i:i + 2], 16) / 255 for i in (0, 2, 4))
        m.paint('Creeper')
        for ax, az, ay, bx, bz, by, n, at in pieces(self.land, line):
            count = max(1, round(n / 2.0))
            for k in range(count):
                ends = []
                for t in (k / count, (k + 1) / count):
                    s = at + n * t
                    ends.append((ax + (bx - ax) * t - (bz - az) / n * out, ay + (by - ay) * t, az + (bz - az) * t + (bx - ax) / n * out, max(0.35, depth(s)), colour(s), s / 4.0))
                p, q = ends
                if max(p[3], q[3]) < top * 0.2:
                    continue
                shift = math.floor(p[5])
                m.face([(p[0], p[1] + top - p[3], p[2]), (q[0], q[1] + top - q[3], q[2]), (q[0], q[1] + top + 0.3, q[2]), (p[0], p[1] + top + 0.3, p[2])],
                       [(p[5] - shift, 1.0), (q[5] - shift, 1.0), (q[5] - shift, 0.0), (p[5] - shift, 0.0)], [tuple(c * k for c in e[4]) for e, k in ((p, 0.8), (q, 0.8), (q, 1.05), (p, 1.05))])
