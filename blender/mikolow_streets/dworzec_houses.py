"""The houses around the two stations of Mikołów, as they looked in Street View in September 2026.

`LOOKS` is written like the tables of the other streets. What a table cannot say, such as the striped ground floor of
Kolejowa 2 or the round windows of Miarki 28, is drawn by the small functions above it.
"""
import math
import random

from shapely.geometry import Point

from houses import awning, lettering, main_wall, patch, side_steps
from mesh import mix
from quarter import typical
from roadside import HALL


def yard_building(source, poly, rng):
    """What the map shows but no photo: a garage, a shed or a hall behind the houses."""
    if poly.area > 120:
        return {**HALL, 'storey': 5.0, 'wall': rng.choice(['cbd0d4', 'c9c7be', 'Corrugated:b9bdbd'])}
    return typical(source, poly, rng)


def striped_base(colours, wide=(0.75, 1.5), sides=('front', 'left', 'right')):
    """Upright stripes in changing greys from the ground to the top of the ground floor; the wall shows between them as thin lines."""
    def build(h):
        rng = random.Random('stripes' + h.id)
        for w in h.walls:
            if w.side not in sides or w.length < 1:
                continue
            foot, s, last = min(h.land.height(*w.at(t, 0)[::2]) for t in (0, w.length)) - 0.1, 0.0, None
            while s < w.length - 0.1:
                end = min(w.length, s + rng.uniform(*wide))
                last = rng.choice([c for c in colours if c != last])
                h.paint(last)
                w.plate(h.m, s, foot, end - 0.05, h.level + h.storey - 0.12, 0.012)
                s = end
    return build


def cellar_windows(side, count):
    """Low windows with bars just above the ground."""
    def build(h):
        w = main_wall(h, side)
        for k in range(count):
            s = (k + 0.5) * w.length / count
            y = h.land.height(*w.at(s, 0)[::2]) + 0.12
            h.m.paint('Plain', '3c4146')
            w.plate(h.m, s - 0.55, y, s + 0.55, y + 0.5, 0.03)
    return build


def stacks(count, rows=2, colour='Brick:94503e', size=(0.95, 0.5, 1.15)):
    """Rows of short brick chimneys along a flat roof."""
    def build(h):
        f, (u0, v0, u1, v1), top = h.roof.frame, h.roof.rect, h.roof.eaves + h.spec.get('edge_height', 0.28)
        for r in range(rows):
            for k in range(count):
                x, z = f.world(u0 + (u1 - u0) * (k + 0.5 + (0.12 if r else -0.12)) / count, v0 + (v1 - v0) * (r + 1) / (rows + 1))
                if not h.poly.contains(Point(x, z)):
                    continue
                h.m.place(x, top, z, -math.atan2(f.uz, f.ux))
                h.paint(colour)
                h.m.box(-size[0] / 2, -0.05, -size[1] / 2, size[0] / 2, size[2], size[1] / 2)
                h.m.paint('Concrete', '8f8b84')
                h.m.box(-size[0] / 2 - 0.05, size[2], -size[1] / 2 - 0.05, size[0] / 2 + 0.05, size[2] + 0.08, size[1] / 2 + 0.05)
        h.m.place()
    return build


def picture(side, name, start, end, low, high):
    """A picture on a wall, between two shares of its length and two heights above the ground floor."""
    def build(h):
        w = main_wall(h, side)
        h.m.paint(name, 'ffffff')
        w.pane(h.m, w.length * start, h.level + low, w.length * end, h.level + high, 0.03)
    return build


def solar_roof(share=(0.06, 0.94), rows=2):
    """Solar panels lying on a flat roof in long rows."""
    def build(h):
        f, (u0, v0, u1, v1), y = h.roof.frame, h.roof.rect, h.roof.eaves + h.spec.get('edge_height', 0.28)
        h.m.paint('Solar', '3a4656')
        a, b, deep = u0 + (u1 - u0) * share[0], u0 + (u1 - u0) * share[1], (v1 - v0) / rows
        for r in range(rows):
            c, d = v0 + deep * r + 0.6, v0 + deep * (r + 1) - 0.6
            pts = [(*f.world(u, v), k) for u, v, k in ((a, c, 0.5), (b, c, 0.5), (b, d, 0.12), (a, d, 0.12))]
            h.m.towards([(x, y + k, z) for x, z, k in pts], (0, 1, 0))
    return build


def gable_windows(h):
    """The windows in the west gable of Prusa 4: four small ones above the coloured part of the wall and one below them."""
    w = main_wall(h, 'right')
    for s, up, wide, high in ((0.27, 5.5, 0.8, 0.85), (0.43, 5.5, 1.1, 1.2), (0.6, 5.5, 1.1, 1.2), (0.76, 5.5, 0.8, 0.85), (0.5, 2.75, 1.1, 1.5)):
        for picture_name, colour, grow, out in (('Plain', 'e9e6dd', 0.12, 0.022), ('WinA2', 'ffffff', 0.0, 0.035)):
            h.m.paint(picture_name, colour)
            w.pane(h.m, w.length * s - wide / 2 - grow, h.level + up - grow, w.length * s + wide / 2 + grow, h.level + up + high + grow, out)


def showroom(h):
    """The glass front of a car showroom: two rows of tall panes between pale posts, with lit rooms and plants behind them."""
    m, y0, y1, rng = h.m, h.level, h.roof.eaves - 0.04, random.Random('showroom')
    for w in h.walls:
        if w.nx * 0.9 + w.nz * 0.45 < 0.6:          # the glass looks east; the side towards the railway is a plain wall
            continue
        n = max(1, round(w.length / 1.9))
        cell, middle = w.length / n, y0 + 2.05
        for k in range(n):
            for low, high, looks, k0, k1 in ((y0 + 0.12, middle, ('5d655f', '6f7469', '4c5654'), 0.75, 0.95), (middle, y1, ('b3ab94', 'a49d88', '7d8280'), 1.0, 0.8)):
                m.paint('Plain', rng.choice(looks))
                w.plate(m, k * cell, low, (k + 1) * cell, high, 0.02, [k0, k0, k1, k1])
        with h.m.seen('mid'):
            m.paint('Plain', 'd3d7d7')
            for k in range(n + 1):
                s = min(max(k * cell, 0.06), w.length - 0.06)
                w.block(m, s - 0.06, y0, s + 0.06, y1, 0.0, 0.09, 'bud')
            for y in (y0, middle - 0.05, y1 - 0.12):
                w.block(m, 0, y, w.length, y + 0.12, 0.0, 0.07, 'blr')


def showroom_side(h):
    """Two small windows and a sign on the plain wall beside the glass."""
    w = max((q for q in h.walls if q.nx > 0.4 and q.nz < -0.4), key=lambda q: q.length)
    for name, s, y, wide, high in (('WinA2', 1.9, 2.2, 1.2, 1.1), ('WinA2', 2.0, 0.6, 0.9, 0.7), ('Plain', 4.7, 1.7, 1.5, 0.75)):
        h.m.paint(name, 'ffffff' if name != 'Plain' else '2c2f33')
        w.pane(h.m, s, h.level + y, s + wide, h.level + y + high, 0.03)


def to_the_street(w):
    """Whether a wall of Miarki 28 looks at one of its two streets or belongs to the rounded corner between them."""
    return w.nx * -0.62 + w.nz * -0.35 > 0.12 and w.length > 1.2


def corner_openings(w):
    """Shops below and two rows of narrow windows above along both streets; a few windows to the yard."""
    if to_the_street(w):
        n = max(1, round(w.length / 3.35))
        return '/'.join((''.join('H' if n > 2 and k % 3 == 1 else 'h' for k in range(n)), 'n' * n, 'n' * n))
    if w.nx > 0.9:          # the gable towards the bus station
        return 'd...../.....n/.....n'
    n = round(w.length / 3.6)
    return '/'.join(['.'.join('w' * n)] * 3) if n else ''


def corner_front(h):
    """Pillars, round windows, a dark band for the signs and ochre panels on the street sides of Miarki 28."""
    m, top = h.m, h.roof.eaves
    for w in h.walls:
        if not to_the_street(w):
            continue
        n = max(1, round(w.length / 3.35))
        cell = w.length / n
        for colour, y0, y1, out in (('Plaster:cdb795', h.level - 0.1, h.level + 2.72, 0.012), ('Plain:4a3226', h.level + 2.72, h.level + 3.32, 0.07), ('Plain:b98f5c', h.level + 3.4, h.level + 3.56, 0.05)):
            h.paint(colour)
            w.plate(m, 0, y0, w.length, y1, out)
        h.paint('c9a878')
        for k in range(n + 1):
            s = min(max(k * cell, 0.36), w.length - 0.36)
            w.plate(m, s - 0.36, h.level + 3.56, s + 0.36, top, 0.03)
        for k in range(n):
            s = (k + 0.5) * cell
            m.paint('Plain', 'c4a06a')          # a panel under the upper window
            w.plate(m, s - 0.5, h.level + 2 * h.storey + 0.1, s + 0.5, h.level + 2 * h.storey + 0.5, 0.03)
            for size, colour, out in ((0.42, 'a87c50', 0.02), (0.29, '2e2620', 0.035)):
                m.paint('Plain', colour)
                m.face([w.at(s + math.cos(a) * size, top - 0.6 + math.sin(a) * size, out) for a in (j * math.pi / 5 for j in range(10))])
    w = max((q for q in h.walls if q.nx > 0.9), key=lambda q: q.length)
    h.paint('Plaster:dcc3a2')
    w.plate(m, 0, h.level, w.length, top, 0.01)
    h.paint('Plaster:efe9dc')
    w.plate(m, w.length * 0.62, h.level + h.storey, w.length * 0.84, top, 0.018)


def kebab_openings(w):
    """Three glass doors to the yard's north side and a wide window to the lane."""
    return 'S' if w.length > 7 else 'H' if w.nz < -0.3 and w.length > 2 else ''


def awnings(h):
    """Red awnings over the doors of the kebab bar."""
    h.paint('Plain:a83430')
    for w in h.walls:
        if w.nz < -0.3 and w.length > 2:
            s, y = w.length / 2, h.level + 2.4
            h.m.towards([w.at(s - 1.0, y, 0.85), w.at(s + 1.0, y, 0.85), w.at(s + 0.85, y + 0.5, 0.02), w.at(s - 0.85, y + 0.5, 0.02)], (w.nx, 1, w.nz))
            h.m.paint('Plain', '8a2a27')
            h.m.towards([w.at(s - 1.0, y - 0.16, 0.85), w.at(s + 1.0, y - 0.16, 0.85), w.at(s + 1.0, y, 0.85), w.at(s - 1.0, y, 0.85)], (w.nx, 0, w.nz))
            h.m.paint('Plain', 'a83430')


def gablets(count, half=1.3, rise=0.75):
    """A row of small tiled gables over the eaves of the front."""
    def build(h):
        w, r = main_wall(h, 'front'), h.roof
        top, deep = r.eaves + rise, rise / max(0.05, r.tan)
        for k in range(count):
            s = w.length * (k + 0.6) / count
            h.paint(h.spec['roof_look'])
            for side in (-1, 1):
                h.m.towards([w.at(s + side * half, r.eaves, 0.2), w.at(s, top, 0.2), w.at(s, top, -deep)], (w.rx * side, 1.5, w.rz * side))
            h.m.paint('Plain', '6e342a')
            h.m.towards([w.at(s - half, r.eaves - 0.05, 0.16), w.at(s + half, r.eaves - 0.05, 0.16), w.at(s, top - 0.05, 0.16)], (w.nx, 0, w.nz))
    return build


def arched_canopy(at, wide, deep=2.4, up=2.75, colour='d8c090'):
    """A curved roof over the entrance on two pillars."""
    def build(h):
        w, m, s = main_wall(h, 'front'), h.m, main_wall(h, 'front').length * at
        rim = [(s - wide / 2 * math.cos(k * math.pi / 6), h.level + up + 0.62 * math.sin(k * math.pi / 6)) for k in range(7)]
        m.paint('Plain', colour)
        for (a, y), (b, z) in zip(rim, rim[1:]):
            m.towards([w.at(a, y, 0), w.at(b, z, 0), w.at(b, z, deep), w.at(a, y, deep)], (0, 1, 0))
            m.towards([w.at(a, y - 0.14, deep), w.at(b, z - 0.14, deep), w.at(b, z, deep), w.at(a, y, deep)], (w.nx, 0, w.nz))
        m.paint('Plain', mix(colour, '000000', 0.35))
        m.towards([w.at(a, y - 0.1, 0) for a, y in (rim[0], rim[3], rim[6])] + [w.at(a, y - 0.1, deep) for a, y in (rim[6], rim[3], rim[0])], (0, -1, 0))
        m.paint('Plaster', 'e9e4d8')
        ground = h.land.height(*w.at(s, 0, deep)[::2])
        for q in (s - wide / 2 + 0.15, s + wide / 2 - 0.15):
            m.tube(w.at(q, ground - 0.1, deep - 0.2), w.at(q, h.level + up, deep - 0.2), 0.12, 6)
    return build


def ramp(side, start, end, deep=1.5, rail='c4c8ca'):
    """A ramp along a wall up to the level of the ground floor, with tubes for a railing."""
    def build(h):
        w, m = main_wall(h, side), h.m
        a, b = w.length * start, w.length * end
        ground = h.land.height(*w.at(a, 0, deep)[::2])
        p = lambda s, y, out: w.at(s, y, out)
        m.paint('Concrete', 'd8d6d0')
        m.towards([p(a, ground, 0.1), p(b, h.level, 0.1), p(b, h.level, deep), p(a, ground, deep)], (0, 1, 0))
        m.towards([p(a, ground - 0.2, deep), p(b, ground - 0.2, deep), p(b, h.level, deep), p(a, ground, deep)], (w.nx, 0, w.nz))
        m.paint('Tubes', rail)
        n = abs(b - a) / 1.5
        pts = [p(a, ground, deep), p(b, h.level, deep), p(b, h.level + 0.95, deep), p(a, ground + 0.95, deep)]
        m.towards(pts, (w.nx, 0, w.nz), [(0, 1), (n, 1), (n, 0), (0, 0)])
    return build


OWN = dict(plot=False)
LOW = dict(OWN, floors=1, storey=2.7, plinth=0.1, wall='efece4', roof='flat', over=0.12, edge='8c3f34', edge_height=0.18, chimneys=0, side='', back='', canopy=None)
SHED = {**HALL, 'storey': 3.4, 'edge': '55504a'}
WITHOUT = ('f57c05af', 'f8a03b52', 'acb928ce', 'e69c5eab', '782c0b53', '89dde809')          # shadows, trees and a tent that the map takes for buildings, and the shelter on platform 1
LOOKS = {
    # Behind the taxi: Kolejowa 2 and the yards around it. Its front has no window sills, because the camera behind the taxi stands
    # inside the house when a shift starts and would see them hang in the air.
    '3a0c91e2': dict(OWN, name='Kolejowa 2', face=223, floors=3, storey=3.2, plinth=1.1, wall='efeeea', plinth_look='Plaster:e2e0da', ground_floor='Plaster:e2e0da', win='W', trim='8d9092', sill=None, roof='flat', over=0.4, edge='3f4449', edge_height=0.16,
                     roof_look='Felt:4c525a', soffit='d8d6d0', chimneys=0, front='wwwwwwwww/wwwwwwwww/wwwwwwwww', left='w.dw/wwww/wwww', right='wwww/wwww/wwww', back='wwwwwwww/wwwwwwww/wwwwwwww', door='dark', canopy='3f4449',
                     extras=[striped_base(('b5aea6', '9a9c98', 'c4beb4', 'a8a29a')), cellar_windows('front', 9), stacks(7)]),
    '0adb8c90': dict(OWN, name='Kolejowa 2 workshops', floors=2, storey=3.0, plinth=0.3, wall='d4c2ab', win='B', roof='flat', over=0.2, edge='3f4449', roof_look='Felt:4b5159', chimneys=2, front='w.G.w.w/wwwwwww', side='w.w/www', back='w.w.G.w/wwwwwww', garage='6b6f72'),
    '98feb9e4': dict(OWN, name='Kolejowa 4a', floors=1, storey=3.6, plinth=0.1, wall='Boards:b98a5c', roof='flat', over=0.25, edge='4a4f54', roof_look='Felt:6f7276', chimneys=0, front='S.H.S.S.S', side='S', back='s.s.s.s', canopy=None),
    '0435dd21': {**SHED, 'name': 'Kolejowa yard store', 'storey': 4.6, 'wall': 'Corrugated:cfd3d7', 'front': 'G.G', 'garage': '6f8294', 'garage_wide': True, 'side': 'S'},
    'bf3ef85a': {**SHED, 'name': 'Dark workshop', 'storey': 5.2, 'wall': 'Corrugated:737980', 'front': 'G.S', 'garage': 'b9bdbd', 'garage_wide': True, 'side': 'S'},
    'd8c38882': {**SHED, 'name': 'Kolejowa 4', 'storey': 5.0, 'wall': 'Corrugated:6c7278', 'front': 'S.G', 'side': 'S'},
    '70c55760': dict(OWN, name='Gatehouse', floors=1, storey=3.0, plinth=0.15, wall='e2e4e6', roof='flat', over=0.45, edge='4a4f54', chimneys=0, front='Wd', side='w', back='w', win='A', canopy=None),
    '0cc70e0e': dict(OWN, name='White factory', floors=4, storey=3.5, plinth=0.6, wall='eceef0', plinth_look='Concrete:8f9294', roof='flat', over=0.05, edge='d4d7da', edge_height=0.9, roof_look='Felt:7b7f84', chimneys=0,
                     front='SSSSSSSSSSS/SSSSSSSSSSS/SSSSSSSSSSS/SSSSSSSSSSS', back='SSSSSSSSSSS/SSSSSSSSSSS/SSSSSSSSSSS/SSSSSSSSSSS', side='SSSS/SSSS/SSSS/SSSS', window_width={'S': 5.0}),
    'e58680d0': {**HALL, 'name': 'Factory annex', 'storey': 5.8, 'wall': 'Corrugated:cbd0d4', 'front': 'S..S..G..S..S', 'side': 'S'},
    'f29f57b8': {**HALL, 'name': 'Factory hall', 'storey': 8.0, 'wall': 'Corrugated:c3c8cb', 'front': 'S..S..S..G..S..S', 'side': 'S.G', 'back': 'S..S..S..S'},
    'ff7be17a': dict(OWN, name='Workshop with solar roof', floors=2, storey=3.6, plinth=0.3, wall='c2c7cc', win='A', roof='flat', over=0.1, edge='6d7375', roof_look='Felt:5d6166', chimneys=0, front='G.G.S.S/S.S.S.S', side='S.S/S.S', back='S.S.S/S.S.S', garage='8b9195', garage_wide=True,
                     extras=[solar_roof()]),
    '09603775': dict(OWN, name='Yard office', floors=2, storey=3.4, plinth=0.3, wall='d8d5ce', roof='flat', over=0.1, edge='6d7375', chimneys=0, front='w.w.w/w.w.w', side='w.w/w.w', back='w.w/w.w'),
    '3c07dc67': dict(OWN, name='Row of stores', floors=1, storey=3.2, plinth=0.15, wall='bdb9b0', roof='mono', pitch=5, roof_look='RoofSheet:7a7d80', chimneys=0, front='g.g.g.g.g.g.g.g.g.g', side='', back='', garage='7d8082', over=0.25, canopy=None),
    '57040f79': dict(OWN, name='Fire red brick house', face=235, floors=2, storey=3.6, plinth=0.3, wall='Brick:9a4636', win='W', roof='flat', over=0.1, edge='d9d6ce', edge_height=0.5, roof_look='Felt:6a6d70', chimneys=0, front='w.w.G.G.w.w.w/w.w.t.t.w.w.w', side='w.w/w.w', back='w.w.w.w.w/w.w.w.w.w',
                     garage='e6e6e2', garage_wide=True, trim='e4e2dc', bands=[(7.0, 7.6, 'd2cec4')]),
    '5799a74b': dict(OWN, name='Prusa 4', face=213, floors=2, storey=3.45, plinth=0.95, wall='f2f0ea', plinth_look='Slabs:96503f', win='A', roof='gable', pitch=12, roof_look='RoofTile:8e4434', over=0.35, over_end=0.15, edge='7c3c30', soffit='c9c4b8', trim='d2cfc6', chimneys=5, chimney='Brick:a8553f',
                     front='nn..hHh.n/nnnnnnnnn', left='n.n/n..n', right='./.', back='nnnnnnnn/nnnnnnnn', corners='f8f7f3', steps='none', canopy=None, window_width={'h': 2.7},
                     extras=[patch('right', 'd9bfa6', 0.0, 1.0, 0.0, 5.1), gable_windows, arched_canopy(0.611, 3.4), side_steps(0.611, 1, 1.7, 'c4c8ca'), ramp('front', 0.2, 0.585)]),
    'c02ca467': dict(OWN, name='Prusa 4 annex', floors=1, storey=3.0, plinth=0.3, wall='ebe7de', roof='flat', over=0.15, chimneys=0, front='w.w', side='w', back='w', canopy=None),
    'a88b0cd4': dict(OWN, name='Prusa 4 garages', floors=1, storey=3.2, plinth=0.1, wall='ebe7de', roof='flat', over=0.2, edge='7c3c30', chimneys=0, front='g.g', side='', back='', garage='6e4a3a', canopy=None),
    '211b7115': dict(OWN, name='Old freight house', floors=1, storey=4.2, plinth=0.6, wall='d9d0cc', win='B', roof='gable', pitch=20, roof_look='RoofSheet:555a60', over=1.1, over_end=0.8, edge='4a4038', soffit='5a4a40', chimneys=0, front='a.G.a.a.G.a', side='aaa', back='a.G.a.a.G.a', garage='6e5644',
                     arches='c9beb8', trim='b9aca6'),
    '0184df6b': dict(OWN, name='Prusa 2', floors=2, storey=3.1, wall='ebe8e1', roof='gable', pitch=30, roof_look='RoofTile:98503c', front='w.w.d.w.w/w.w.w.w.w', side='w.w/w.w'),
    # South of ul. Prusa, from the east to the west.
    'eca3902e': dict(OWN, name='Prusa 15', floors=3, storey=2.9, wall='Pebble:989287', roof='flat', over=0.3, edge='4d4641', front='w.wdw.w.wdw.w/w.www.w.www.w/w.www.w.www.w', side='w.w/w.w/w.w'),
    '01439a7e': dict(OWN, name='Prusa 17', floors=2, storey=3.0, wall='ddcda8', win='B', roof='hip', pitch=32, roof_look='RoofTile:4e4440', front='wwdww/wwbww', side='w.w/w.w', chimneys=2),
    '35102178': dict(OWN, name='Prusa 17 garage', floors=1, storey=2.5, wall='cfc3a8', roof='flat', front='g', side='', back='', plinth=0.05, chimneys=0, canopy=None),
    '04c51548': dict(OWN, name='Prusa 19', floors=2, storey=2.8, wall='d6cbb6', win='B', roof='gable', pitch=36, roof_look='RoofTile:5a4036', front='wdw.ww/www.ww', side='w.w/w.w'),
    'f36a9202': dict(OWN, name='Prusa 21a', face=281, floors=5, storey=2.95, plinth=0.7, wall='e6e4dc', win='W', roof='flat', over=0.15, edge='6d7375', chimneys=2, chimney='Plaster:c9c4b8', front='wlDlw/wlzlw/wlzlw/wlzlw/wlzlw', back='wbwbw/wbwbw/wbwbw/wbwbw/wbwbw', left='..w/..w/..w/..w/..w', right='././././.',
                     stripes=('c9b9a2', 2.2, 5.6), striped=('front', 'back'), rail_look='Plain:b9a489', extras=[picture('right', 'GableMural', 0.0, 1.0, 0.05, 14.7)]),
    'cf282f49': dict(OWN, name='Prusa 21b', face=281, floors=5, storey=2.95, plinth=0.7, wall='e6e4dc', win='W', roof='flat', over=0.15, edge='6d7375', chimneys=2, chimney='Plaster:c9c4b8', front='wlDlw/wlzlw/wlzlw/wlzlw/wlzlw', back='wbwbw/wbwbw/wbwbw/wbwbw/wbwbw', side='.w./.w./.w./.w./.w.',
                     stripes=('c9b9a2', 2.2, 5.6), striped=('front', 'back'), rail_look='Plain:b9a489'),
    '947bc518': dict(OWN, name='Prusa 23', face=12, floors=1, storey=3.9, plinth=0.2, wall='Brick:d0b078', roof='flat', over=0.12, edge='8a7a5c', edge_height=0.4, chimneys=0, front='h.H.h', side='w', back='w.w', bands=[(3.1, 3.5, 'Brick:b8945c')], extras=[lettering('front', 'KWIATY', at=0.5, up=2.95, wide=2.6)]),
    'f62d72d9': dict(OWN, name='Yellow brick shop', face=12, floors=1, storey=3.7, plinth=0.2, wall='Brick:d6bc8c', roof='flat', over=0.12, edge='8a7a5c', edge_height=0.4, chimneys=0, front='hH', side='h', back='w', extras=[lettering('front', 'SKLEP', at=0.3, up=2.8, wide=2.4)]),
    '060c605f': dict(OWN, name='Kebab', face=324, floors=1, storey=3.2, plinth=0.1, wall='Boards:4a3f3a', roof='flat', over=0.1, edge='33302e', edge_height=0.5, chimneys=0, openings=kebab_openings, canopy=None, extras=[awnings]),
    'e12ed6e9': dict(OWN, name='Miarki 28', face=350, floors=3, storey=3.45, plinth=0.25, knee=1.15, wall='e9dfc6', plinth_look='Slabs:a08d76', win='B', trim='a87c50', sill=None, roof='flat', over=0.3, edge='4a3a30', edge_height=0.25, roof_look='Felt:5f5e5c', chimneys=3, chimney='Brick:8e4f3e',
                     openings=corner_openings, window_width={'n': 1.05}, canopy=None, extras=[corner_front, lettering('front', 'SKLEP', at=0.62, up=2.78, wide=2.2), lettering('right', 'APTEKA', at=0.33, up=2.78, wide=2.2)]),
    '338c0639': dict(OWN, name='Yard house', floors=2, storey=2.8, wall='dccbb2', roof='gable', pitch=28, roof_look='RoofTile:7a4a3c', front='wdw/www', side='w/w'),
    '51b1a062': dict(OWN, name='Miarki 26', face=323, floors=4, storey=3.2, plinth=0.8, wall='Pebble:8d877a', win='W', roof='flat', over=0.45, edge='4a3f38', edge_height=0.2, chimneys=4, chimney='Brick:8a4a3a', trim='c9c4b8', front='w.w.D.w.w.w.D.w.w/w.w.w.w.w.w.w.w.w/w.w.w.w.w.w.w.w.w/w.w.w.w.w.w.w.w.w',
                     back='w.w.w.w.w.w.w.w/wbw.w.w.wbw/wbw.w.w.wbw/wbw.w.w.wbw', side='w.w/w.w/w.w/w.w'),
    'e7c01dc6': dict(OWN, name='Prusa 25', face=10, floors=3, storey=3.2, plinth=0.3, wall='f0efec', win='W', roof='gable', pitch=16, roof_look='RoofTile:8e4434', over=0.12, over_end=0.05, edge='8e4434', chimneys=2, chimney='Brick:8a4a3a', front='d.ww.Hh/www.w.w/www.w.w', left='.../..././.n', right='.../.nn/.nn', trim='d6d4cc',
                     canopy=None, extras=[patch('front', 'Brick:8d4e3d', 0.0, 0.5), gablets(3)]),
    'b3a3d1e1': dict(LOW, name='Low white house', front='.d.', side='s...'),
    '6b57d4e4': dict(LOW, name='Low white store', front='..'),
    '811f7a17': dict(LOW, name='Low white garage', front='.s'),
    'dc279bdc': dict(OWN, name='Prusa 27', face=22, floors=3, storey=2.85, plinth=0.9, wall='Plaster:8f8c82', win='W', roof='flat', over=0.55, edge='2f2d2b', edge_height=0.14, soffit='4a4642', roof_look='Felt:4a4b4d', chimneys=1, front='w.d.w.w/w.z.w.w/s.s.s.s', side='w.w/w.w/s.s', canopy='5a5650', sill='8a867e',
                     extras=[patch('front', 'Plaster:aaa496', 0.0, 0.3, 0.2, 2.4)]),
    'f93f50e1': dict(OWN, name='Prusa 29', face=22, floors=3, storey=2.85, plinth=0.9, wall='Plaster:94918a', win='W', roof='flat', over=0.55, edge='2f2d2b', edge_height=0.14, soffit='4a4642', roof_look='Felt:4a4b4d', chimneys=1, front='w.w.d.w/w.w.z.w/s.s.s.s', side='w.w/w.w/s.s', canopy='5a5650', sill='8a867e'),
    '4410e1e4': dict(OWN, name='Car showroom', floors=1, storey=4.1, plinth=0.1, wall='eceae4', roof='flat', over=0.9, edge='6a6e71', edge_height=1.75, soffit='4a4d4f', roof_look='RoofSheet:cfcdc4', chimneys=0, hatch=False, openings=lambda w: '.S.' if w.nx < -0.5 and w.length > 8 else '', extras=[showroom, showroom_side]),
    '7157ee75': dict(OWN, name='Coral house', floors=2, storey=2.8, wall='d67458', win='W', roof='flat', over=0.3, edge='4a3f38', front='wdw/www', side='w.w/w.w'),
    # West of the railway.
    '9c2a31b6': dict(OWN, name='House by the railway', floors=2, storey=3.0, wall='Pebble:8f8474', win='W', roof='gable', pitch=34, roof_look='RoofTile:4a3a36', front='wwdww/wwwww', side='w.w/w.w', chimneys=2),
}
