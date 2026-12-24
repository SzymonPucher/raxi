"""Collects what the street descriptions build, and turns it into a Blender file."""
import json
import math
import random

import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import car_copper  # noqa: F401  (adds its part to the kit, as cars and kit_station do)
import cars  # noqa: F401
import kit
import kit_station  # noqa: F401
from fences import Fence
from houses import House
from mesh import Model, linear, mix


class Places:
    """Areas that are taken, for quick questions about whether something still fits."""

    def __init__(self):
        self.shapes, self.tree, self.known = [], None, 0

    def add(self, shape):
        for part in shapely.get_parts(shape):
            if not part.is_empty:
                self.shapes.append(part)

    def near(self, shape, gap=0.0):
        if self.known != len(self.shapes):
            self.tree, self.known = shapely.STRtree(self.shapes), len(self.shapes)
        if not self.shapes:
            return []
        return [self.shapes[k] for k in self.tree.query(shape, predicate='dwithin', distance=gap)]

    def free(self, shape, gap=0.0):
        return not self.near(shape, gap)


class Scene:
    def __init__(self, land):
        self.land = land
        self.kit = kit.models()
        self.models = []          # (street, Model)
        self.copies = []          # (street, name, x, y, z, yaw, scale, tall, tint)
        self.wires = []           # (street, points)
        self.solids = []          # outlines and lines that stop cars
        self.replaced = []        # areas whose old houses, fences, trees and lamps disappear
        self.repaved = []         # ground that is laid out here whole, so that the game leaves out its roads and sidewalks on it
        self.landmarks = []       # landmarks that are modelled here, so that the game only builds their walls
        self.banks = []           # earth that is heaped up above the terrain, see earthwork.py
        self.houses = {}
        self.taken = Places()     # houses, paving, fences
        self.walls = Places()     # houses
        self.claimed = Polygon()  # ground that a street has already been given
        self.crowns = Places()    # trees
        self.street = ''
        self.fences = Fence(land, self.walls)
        self.road = land.carriageway.buffer(0.3)
        self.open = unary_union([land.on_road, *(p.buffer(0.8) for p in land.spots)])
        shapely.prepare(self.road)
        shapely.prepare(self.open)

    def claim(self, area):
        """Ground for one street, without what the streets before it took."""
        mine = area.difference(self.claimed).buffer(0)
        self.claimed = self.claimed.union(mine)
        return mine

    # -- putting things down ------------------------------------------------------------------------

    def model(self, name, tier='solid', reach=''):
        m = Model(name, tier, reach)
        self.models.append((self.street, m))
        return m

    def put(self, name, x, z, yaw=0.0, scale=1.0, tint='ffffff', tall=1.0, lift=0.0, y=None):
        """Stands a copy of a kit part on the ground. With yaw 0 its front looks south."""
        y = self.land.height(x, z) + lift if y is None else y
        self.copies.append((self.street, name, x, y, z, yaw, scale, tall, tint))

    def plant(self, name, x, z, scale=1.0, gap=0.8, tint=None, tall=1.0, spacing=None, seed=None, force=False, crowded=False):
        """Plants something unless it would stand on a road, a drive, in a wall or, if it is not `crowded`, in another crown."""
        p = Point(x, z)
        width = {'maple': 3.4, 'gold': 3.4, 'rust': 3.2, 'grove': 6.0, 'oak': 3.8, 'ash': 2.8, 'pale': 3.0, 'willow': 4.0, 'spruce': 2.3, 'fir': 1.6, 'pine': 1.8, 'birch': 1.7, 'acacia': 2.0,
                 'column': 1.1, 'fruit': 1.7, 'young': 0.9, 'thicket': 1.7, 'clump': 2.9, 'park_maple': 4.5, 'park_ash': 3.6, 'lime': 1.3}.get(name, 0.6) * scale
        if not force:
            if self.road.intersects(p.buffer(gap)) or self.land.keep_clear.intersects(p.buffer(0.6)) or not self.taken.free(p, gap):
                return False
            if not crowded and not self.crowns.free(p, width * (0.75 if spacing is None else spacing)):
                return False
        self.crowns.add(p.buffer(width * 0.55, quad_segs=3))
        r = random.Random(f'{name}{x:.1f}{z:.1f}{seed}')
        tint = tint or shade(r)
        self.put(name, x, z, r.uniform(0, 6.28), scale * r.uniform(0.92, 1.08), tint, tall * r.uniform(0.93, 1.07))
        return True

    def house(self, source, spec, street_dir=None):
        h = House(source, spec, self.land, street_dir)
        h.street = self.street
        self.houses[h.id] = h
        self.walls.add(h.poly)
        self.taken.add(h.poly.buffer(spec.get('apron', 0.35), join_style='mitre'))
        return h

    def build_houses(self):
        """Draws all houses; done last, because each needs to know its neighbours."""
        found = list(self.houses.values())
        tree = shapely.STRtree([h.poly for h in found])
        for h in found:
            def others(x, z, me=h):
                hits = [found[k] for k in tree.query(Point(x, z), predicate='intersects') if found[k] is not me]
                return max((q.roof.eaves for q in hits), default=None)
            self.models.append((h.street, h.build(others)))
            outline, low, high = h.outline()
            self.solids.append(dict(outline=outline, low=low, high=high))

    def pave(self, m, shape, look_text, lift=0.03, shade=None, turn=None, fine=1.0, smooth=0.05):
        """Lays a flat surface on the ground. Its outline is smoothed by a few centimetres (`smooth`), or tiny corners would take
        more triangles than all the rest. The picture runs along the compass, or with `turn` (radians) along a house, and with
        `fine` its pattern is that many times smaller."""
        from houses import look
        m.paint(*look(look_text))
        shape = shape.simplify(smooth)
        for ring in self.land.ground.drape(shape):
            uv = m.laid(ring, turn or 0.0, fine) if turn is not None or fine != 1.0 else None
            m.towards([(x, self.land.height(x, z) + lift, z) for x, z in ring], (0, 1, 0), uv, [shade(x, z) for x, z in ring] if shade else None)

    def fence(self, m, line, style, seed=0):
        """A fence that ends at the walls of houses. It is left open where it would stand on a road and where somebody waits for the taxi."""
        if style in ('none', '', None):
            return
        for piece in self.fences.outdoors(line):
            for part in shapely.get_parts(piece.difference(self.open)) if self.open.intersects(piece) else [piece]:
                self.fences.run(m, part, style, seed)
                self.taken.add(part.buffer(0.25, cap_style='flat'))

    def rise(self, line):
        """How far the ground below a wall is raised above the terrain, from which the game measures heights."""
        ends = ((line[0], line[1]), (line[2], line[3]))
        return max(self.land.height(x, z) - self.land.ground.height(x, z) for x, z in ends)

    def carport(self, lane, colour):
        """A carport over the inner end of a drive, `lane` being the line from its gate to the house."""
        (ax, az), (bx, bz) = lane.coords[0], lane.coords[-1]
        ux, uz = (ax - bx) / lane.length, (az - bz) / lane.length
        x, z = bx + ux * 2.9, bz + uz * 2.9
        self.put('carport', x, z, math.atan2(ux, uz), 1.0, colour)
        for along in (-2.2, 2.2):
            for off in (-1.45, 1.45):
                px, pz = x + ux * along - uz * off, z + uz * along + ux * off
                self.fences.boxes.append((px - ux * 0.1, pz - uz * 0.1, px + ux * 0.1, pz + uz * 0.1, 2.2))
        self.taken.add(LineString([(x - ux * 2.6, z - uz * 2.6), (x + ux * 2.6, z + uz * 2.6)]).buffer(1.6, cap_style='flat'))

    def gate_house(self, lane, wall, roof, half=1.75, deep=2.4):
        """A flat roof over the gate of a drive, on two walls beside it."""
        (ax, az), (bx, bz) = lane.coords[0], lane.coords[-1]
        ux, uz = (bx - ax) / lane.length, (bz - az) / lane.length
        m, y = self.model('gate house'), max(self.land.height(ax, az), self.land.height(ax + ux * deep, az + uz * deep))
        m.place(ax, y, az, math.atan2(ux, uz))
        for k in (-1, 1):
            x0, x1 = sorted((k * half, k * (half + 0.42)))
            m.paint(*wall.split(':'))
            m.box(x0, -0.6, 0.0, x1, 2.35, deep)
            q = k * (half + 0.21)
            self.fences.boxes.append((ax - uz * -q, az - ux * q, ax - uz * -q + ux * deep, az - ux * q + uz * deep, 2.4))
        m.paint(*roof.split(':'))
        m.box(-half - 1.3, 2.35, -0.45, half + 1.3, 2.85, deep + 0.5, '')
        m.place()

    # -- Blender ------------------------------------------------------------------------------------

    def to_blender(self, path):
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        groups = {}

        def group(name, parent=None):
            if name not in groups:
                groups[name] = bpy.data.collections.new(name)
                (parent or scene.collection).children.link(groups[name])
            return groups[name]
        kit_group = group('Kit')
        used = {c[1] for c in self.copies}
        meshes = {}
        for k, (name, m) in enumerate(self.kit.items()):
            if name in used:
                obj = m.to_blender(kit_group)
                obj.location = (-1900 + (k % 8) * 12, 1300 - (k // 8) * 14, 0)
                meshes[name] = obj.data
        for street, m in self.models:
            if m.faces:
                m.to_blender(group(street, None))
        for street, name, x, y, z, yaw, scale, tall, tint in self.copies:
            obj = bpy.data.objects.new(name, meshes[name])
            obj.location = (x, -z, y)
            obj.rotation_euler = (0, 0, yaw)
            obj.scale = (scale, scale, scale * tall)
            obj.color = (*linear(tint), 1.0)
            obj['copy'] = name
            group(street + ' plants and furniture').objects.link(obj)
        for street, points in self.wires:
            mesh = bpy.data.meshes.new('wire')
            mesh.from_pydata([(x, -z, y) for x, y, z in points], [(i, i + 1) for i in range(len(points) - 1)], [])
            obj = bpy.data.objects.new('wire', mesh)
            obj['tier'] = 'wire'
            group(street + ' wires').objects.link(obj)
        notes = bpy.data.texts.new('for the game')
        notes.write(json.dumps({
            'solids': self.solids + [dict(line=[round(v, 2) for v in b[:4]], high=round(b[4] + self.rise(b), 2)) for b in self.fences.boxes],
            'replaced': [[[round(x, 1), round(z, 1)] for x, z in part.simplify(0.3).exterior.coords[:-1]]
                         for area in self.replaced for part in shapely.get_parts(area) if part.geom_type == 'Polygon'],
            'repaved': [[[round(x, 2), round(z, 2)] for x, z in part.simplify(0.02).exterior.coords[:-1]]
                      for area in self.repaved for part in shapely.get_parts(area) if part.geom_type == 'Polygon' and part.area > 1],
            'landmarks': self.landmarks,
            'banks': [stretch for bank in self.banks for stretch in bank.stretches()],
        }))
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def shade(r, warm=0.0):
    """A tint that makes every plant a little different from the next."""
    v = r.uniform(0.82, 1.0)
    hue = r.uniform(-0.05, 0.09) + warm
    return ''.join(f'{round(255 * min(1.0, max(0.2, c))):02x}' for c in (v * (0.96 + hue), v, v * (0.9 - hue)))

