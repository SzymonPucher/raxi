"""Assembles Czernica and writes what the game loads.

    python blender/czernica/build_town.py [--blend town.blend]

Reads map_data.json, survey.json and ground_classes.png and writes to src/assets/czernica:
  town.pack       gzipped glTF: streets and rails in 200 m squares, houses in 100 m squares
  placements.pack  where every kit asset stands, plus collision boxes and overhead wires
  layout.json     driving graph, passenger spots, garages, ramps, terrain heights
  ground.webp     colour of the open ground, from the satellite survey

kit.pack, the assets themselves, comes from build_kit.py.
"""
import gzip
import json
import math
import os
import random
import struct
import sys
import time
from collections import defaultdict

import numpy as np
import shapely
import shapely.affinity
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from corrections import load
from details import Details
from ground import COARSE, CUT_LEFT, DATUM, FINE, PATH_FROM, PATH_LEFT, PATH_TO, WATER_LEVEL, X0, X1, Z0, Z1, Ground, grid_points
from groundworks import Groundworks
from houses import plan_buildings
from kit import PANELS
from landmarks import Landmark
from meshkit import MATERIALS, Model
from places import all_places, replaced
from plots import Furniture, Greenery, Plots
from shells import draw_building
from streets import DRIVABLE, VILLAGE, Streets
from strolls import Strolls
from textures import OUT, STREET_NAMES

CELL = 200
HOUSES = 100      # what stands up comes in smaller squares: only those near the car and in view cast shadows
BELL = (112.0, 196.0)

# Named places, shown on the map and picked more often as destinations:
# id, name shown in the game, style (drives how many people gather there), (x, z), street, height
PLACES = [
    ('ratusz_gmina', 'Urząd Gminy Czernica', 'townhall', (-391.7, -120.9), 'Kolejowa', 9),
    ('dworzec', 'Stacja Czernica Wrocławska', 'train_station', (-294.3, -195.2), 'Kolejowa', 11),
    ('kosciol', 'Kościół Podwyższenia Krzyża Świętego', 'church', (372.9, 148.1), 'Świętego Brata Alberta Adama Chmielowskiego', 15),
    ('dino', 'Supermarket Dino', 'retail_center', (418.0, 207.2), 'Świętego Brata Alberta Adama Chmielowskiego', 6),
    ('dzwonnica', 'Dzwonnica, Plac Jana Pawła II', 'station', (112.0, 196.0), 'Plac Jana Pawła II', 10),
    ('szkola', 'Szkoła Podstawowa w Czernicy', 'campus', (482.0, 90.0), 'Świętego Brata Alberta Adama Chmielowskiego', 10),
    ('przedszkole', 'Przedszkole', 'campus', (-542.0, -45.0), 'Wrocławska', 7),
    ('radwar', 'Zakłady PIT-RADWAR', 'hall', (237.7, -13.5), 'Fabryczna', 28),
    ('zabka', 'Sklep przy Poprzecznej', 'retail_center', (-308.0, -8.0), 'Wrocławska', 7),
    ('stihl', 'Salon ogrodniczy', 'hall', (-619.0, -68.7), 'Wrocławska', 7),
    ('stadion', 'Stadion w Czernicy', 'stadium', (600.0, -105.0), 'Wojska Polskiego', 4),
    ('swietlica', 'Świetlica i OSP Czernica', 'hall', (77.0, 239.0), 'Odrzańska', 7),
    ('osiedle', 'Osiedle przy Wojska Polskiego', 'block_estate', (385.0, 20.0), 'Wojska Polskiego', 15),
    ('barn', 'Stara stodoła', 'hall', (-41.9, 152.2), 'Wrocławska', 7),
    ('centrum_ogrodnicze', 'Centrum Ogrodnicze, Główna 2', 'retail_center', (-1378.0, -567.5), 'Główna', 5),
    ('swietlica_jeszkowice', 'Świetlica w Jeszkowicach', 'hall', (-1333.0, -946.0), 'Główna', 6),
]
# Addresses that always have a passenger spot; the others are drawn from the whole village.
ALWAYS = {('Jana Pawła II', '3'), ('Truskawkowa', '8'), ('Wrocławska', '96')}
# Workshops of the village, each with a bay to drive into: name, (x, z) wanted, street.
GARAGES = [
    ('garage_wroclawska', 'Auto Naprawa, Wrocławska', (-92, 84), 'Wrocławska'),
    ('garage_kolejowa', 'Warsztat, Kolejowa', (-452, -168), 'Kolejowa'),
    ('garage_wojska', 'Wulkanizacja, Wojska Polskiego', (420, -150), 'Wojska Polskiego'),
    ('garage_kochanowskiego', 'Warsztat, Kochanowskiego', (300, 330), 'Jana Kochanowskiego'),
]
RAMPS = [('Skocznia w polu przy Gajowej', (-905, -330)), ('Nasyp za stacją', (-120, -260)), ('Łąka nad Odrą', (-330, 330)),
         ('Pole przy Wojska Polskiego', (560, -330)), ('Hopka za szkołą', (690, 60)), ('Żwirownia przy Fabrycznej', (30, -120))]


# Half width and half depth of the street furniture that stops a car.
BLOCKING = {
    'pole_power': (0.13, 0.13), 'pole_low': (0.13, 0.13), 'pole_lamp': (0.13, 0.13), 'pylon': (2.0, 2.0), 'lamp_street': (0.11, 0.11), 'lamp_modern': (0.09, 0.09), 'rail_mast': (0.2, 0.2),
    'transformer_box': (1.3, 1.3), 'crossing_gate': (0.3, 0.3), 'crossing_signal': (0.08, 0.08), 'planter': (0.6, 0.6), 'topiary': (0.35, 0.35),
    'info_board': (1.0, 0.1), 'flagpole': (0.06, 0.06), 'grave': (0.45, 0.95), 'grave_light': (0.42, 0.9), 'goal': (3.7, 0.1), 'swing': (1.7, 0.8),
    'slide': (0.6, 1.2), 'trampoline': (1.5, 1.5), 'woodpile': (1.2, 0.4), 'garden_set': (0.8, 0.8),
}


class Town:
    """The map cut into squares, each with one Model for the ground and one for road paint; houses have squares of their own."""

    def __init__(self):
        self.cells = defaultdict(Model)
        self.houses = defaultdict(Model)
        self.decals = defaultdict(Model)
        self.parts = []                 # placed kit assets

    @staticmethod
    def key(x, z):
        return int(math.floor(x / CELL)), int(math.floor(z / CELL))

    def cell(self, x, z):
        return self.cells[self.key(x, z)]

    def decal(self, x, z):
        return self.decals[self.key(x, z)]

    def house(self, x, z):
        """For whatever stands on the ground or is dug into it, and so casts a shadow."""
        return self.houses[int(math.floor(x / HOUSES)), int(math.floor(z / HOUSES))]

    def split(self, area):
        for part in shapely.get_parts(area):
            if part.geom_type != 'Polygon' or part.area < 0.01:
                continue
            x0, z0, x1, z1 = part.bounds
            (i0, j0), (i1, j1) = self.key(x0, z0), self.key(x1, z1)
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    piece = part if (i0, j0) == (i1, j1) else part.intersection(box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL))
                    for g in shapely.get_parts(piece):
                        if g.geom_type == 'Polygon' and g.area > 0.005:
                            yield (i, j), g


def fence_panels(fences, height_at):
    """Turns fence lines into stretched copies of the panel assets, and into collision boxes."""
    parts, boxes = [], []
    for style, tint, pts, height in fences:
        length, tall = PANELS[style]
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            run = math.dist((ax, az), (bx, bz))
            if run < 0.25:
                continue
            n = max(1, round(run / length))
            t = (np.arange(n) + 0.5) / n
            xs, zs = ax + (bx - ax) * t, az + (bz - az) * t
            ys = height_at(xs, zs)
            yaw = math.atan2(-(bz - az), bx - ax)
            for x, y, z in zip(xs.tolist(), ys.tolist(), zs.tolist()):
                parts.append((style, x, y, z, yaw, 0.0, run / n / length, height / tall, 1.0, tint or 'ffffff'))
            y0, y1 = float(ys.min()) - 0.4, float(ys.max()) + height
            thick = {'hedge': 0.38, 'gabion': 0.2, 'stone_wall': 0.2}.get(style, 0.09)
            boxes.append(((ax + bx) / 2, (y0 + y1) / 2, (az + bz) / 2, run / 2, (y1 - y0) / 2, thick, yaw))
    return parts, boxes


def building_boxes(b, ground):
    out = []
    for u0, v0, u1, v1 in b.rects:
        x, z = b.frame.world((u0 + u1) / 2, (v0 + v1) / 2)
        top = b.floor + b.eaves
        out.append((x, (b.base + top) / 2, z, (u1 - u0) / 2, (top - b.base) / 2, (v1 - v0) / 2, -b.frame.angle))
    return out


def clear_spot(wanted, half_w, half_d, yaw, blocked, reach=60, way=None):
    """The free place nearest to `wanted` for an upright rectangle turned by `yaw`, or facing the end of `way(x, z)`.

    With `way`, the drive to it has to be free of buildings and fences too."""
    shapely.prepare(blocked)
    for r in np.arange(0, reach, 3.0):
        for k in range(max(1, int(r * 2))):
            a = k / max(1, int(r * 2)) * 2 * math.pi
            x, z = wanted[0] + math.cos(a) * r, wanted[1] + math.sin(a) * r
            if way:
                found = way(x, z)
                if not found or found[3].intersects(found[2]):
                    continue
                yaw = found[1]
            body = shapely.affinity.rotate(box(x - half_w, z - half_d, x + half_w, z + half_d), -yaw, (x, z), use_radians=True)
            if not blocked.intersects(body):
                return x, z, body
    raise ValueError(f'no free place near {wanted}')


def ground_picture(streets, ground, data, lawns, height=2048):
    """Paints the open ground from the satellite classes, softened, with worn verges.

    `lawns` are areas whose colour is known better: (polygon, colour)."""
    k = height / (Z1 - Z0)
    size = round((X1 - X0) * k), height
    # The classes cover the whole map, one pixel for every 1.5 m.
    grid = np.asarray(Image.open(os.path.join(HERE, 'ground_classes.png')).resize(size, Image.NEAREST))
    base = Image.new('L', size, 0)
    draw = ImageDraw.Draw(base)

    def pixels(coords):
        return [((a - X0) * k, (b - Z0) * k) for a, b in coords]

    def fill(polygon, value):
        for p in shapely.get_parts(polygon):
            if p.geom_type == 'Polygon':
                draw.polygon(pixels(p.exterior.coords), fill=value)
    kinds = {'farmland': 3, 'farmyard': 2, 'forest': 6, 'wood': 6, 'scrub': 2, 'meadow': 1, 'grass': 1, 'orchard': 1, 'allotments': 1, 'cemetery': 5, 'railway': 2, 'industrial': 1, 'residential': 1}
    for a in sorted((a for a in data['areas'] if a['shape'] == 'poly'), key=lambda a: -Polygon(a['pts']).area):
        kind = kinds.get(a['cls']) or kinds.get(a['sub'])
        if kind:
            fill(Polygon(a['pts']).buffer(0), kind)
    land = np.asarray(base)
    kind = np.where(grid == 0, np.where(land == 0, 1, land), np.where((grid == 3) & (land == 1), 2, grid))
    kind = np.where((kind == 5) & (land != 5), 1, kind)
    colours = {1: '6a853c', 2: '7c853f', 3: '84704f', 4: '587f36', 5: '8b8674', 6: '4c602e', 0: '6a853c'}
    lut = np.zeros((8, 3), np.float32)
    for c, v in colours.items():
        lut[c] = [int(v[i:i + 2], 16) for i in (0, 2, 4)]
    img = lut[kind]
    rng = np.random.default_rng(3)

    def cloud(cells):
        a = Image.fromarray((rng.random((cells, cells)) * 255).astype(np.uint8)).resize(size, Image.BICUBIC)
        return np.asarray(a, np.float32) / 255 - 0.5
    img = np.stack([np.asarray(Image.fromarray(img[..., c].astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32) for c in range(3)], 2)
    tone = 1 + cloud(48) * 0.20 + cloud(220) * 0.22
    warm = cloud(90) * 0.14
    img *= tone[..., None]
    img[..., 0] *= 1 + warm
    img[..., 2] *= 1 - warm
    # Worn, sandy strips beside the streets; shade under the trees.
    mask = Image.new('L', size, 0)
    draw = ImageDraw.Draw(mask)
    for w, line, *_ in streets.pieces:
        if w['cls'] in DRIVABLE or w['cls'] in ('service', 'track'):
            draw.line(pixels(line.coords), fill=150, width=round(8.5 * k))
    worn = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.3)), np.float32)[..., None] / 255
    img = img * (1 - worn) + np.array([118, 126, 74], np.float32) * tone[..., None] * worn
    known = [(area, tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)), 1.2) for area, c in lawns]
    for bank, colour, soft in ((ground.water.buffer(7), (104, 100, 66), 2), (ground.water.buffer(1), (72, 74, 54), 2), *known):
        mask = Image.new('L', size, 0)
        draw = ImageDraw.Draw(mask)
        for p in shapely.get_parts(bank):
            draw.polygon(pixels(p.exterior.coords), fill=255)
        m = np.asarray(mask.filter(ImageFilter.GaussianBlur(soft)), np.float32)[..., None] / 255
        img = img * (1 - m) + np.array(colour, np.float32) * m
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


# -- output ----------------------------------------------------------------------------------------


def glb(meshes, path):
    """Writes a quantised glTF: shorts for positions and texture coordinates, bytes for the rest.

    Each mesh gets its own offset and scale. The surface number travels in the `_LAYER` attribute."""
    doc = dict(asset=dict(version='2.0', generator='build_town.py'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'],
               scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], buffers=[])
    blob = bytearray()

    def view(array, target, stride=None):
        while len(blob) % 4:
            blob.append(0)
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=array.nbytes, target=target, **({'byteStride': stride} if stride else {})))
        blob.extend(array.tobytes())
        return len(doc['bufferViews']) - 1

    def accessor(array, kind, component, target=34962, normalized=False, **extra):
        doc['accessors'].append(dict(bufferView=view(array, target, array.strides[0] if target == 34962 else None), componentType=component, count=len(array),
                                     type=kind, **({'normalized': True} if normalized else {}), **extra))
        return len(doc['accessors']) - 1
    for name, a in meshes:
        pos = a['pos']
        if len(a['tris']) == 0:
            continue
        lo, hi = pos.min(0), pos.max(0)
        centre, scale = (lo + hi) / 2, float((hi - lo).max()) / 2 / 32760
        layer = np.zeros(len(pos), np.uint8)
        layer[a['tris'].ravel()] = np.repeat(a['mat'], 3)
        q = np.zeros((len(pos), 4), np.int16)
        q[:, :3] = np.round((pos - centre) / scale)
        n = np.zeros((len(pos), 4), np.int8)
        n[:, :3] = np.round(a['nrm'] * 127)
        uv = np.round(np.clip(a['uv'], -127, 127) * 256).astype(np.int16)
        rgb = np.full((len(pos), 4), 255, np.uint8)
        rgb[:, :3] = np.round(np.clip(a['rgb'], 0, 1) ** 0.5 * 255)       # square roots, undone in the shader
        lay = np.zeros((len(pos), 4), np.uint8)
        lay[:, 0] = layer
        tris = a['tris'].astype(np.uint16 if len(pos) < 65535 else np.uint32).ravel()
        prim = dict(attributes=dict(
            POSITION=accessor(q, 'VEC3', 5122, min=q[:, :3].min(0).tolist(), max=q[:, :3].max(0).tolist()),
            NORMAL=accessor(n, 'VEC3', 5120, normalized=True), TEXCOORD_0=accessor(uv, 'VEC2', 5122),
            COLOR_0=accessor(rgb, 'VEC4', 5121, normalized=True), _LAYER=accessor(lay, 'SCALAR', 5121)),
            indices=accessor(tris, 'SCALAR', 5123 if tris.dtype == np.uint16 else 5125, 34963))
        doc['meshes'].append(dict(primitives=[prim], name=name))
        doc['nodes'].append(dict(mesh=len(doc['meshes']) - 1, name=name, translation=[float(v) for v in centre], scale=[scale] * 3))
        doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
    while len(blob) % 4:
        blob.append(0)
    doc['buffers'] = [dict(byteLength=len(blob))]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as raw, gzip.GzipFile('', 'wb', 9, raw, mtime=0) as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(blob)))
        f.write(struct.pack('<II', len(text), 0x4E4F534A) + text)
        f.write(struct.pack('<II', len(blob), 0x004E4942) + bytes(blob))
    return sum(len(a['tris']) for _, a in meshes)


def pack(parts, boxes, wires, path):
    """placements.pack: arrays back to back; layout.json holds their offsets."""
    order = defaultdict(list)
    for p in parts:
        order[p[0]].append(p)
    assets, rows = {}, []
    for name in sorted(order):
        assets[name] = [len(rows), len(order[name])]
        rows += order[name]
    n = len(rows)
    pos = np.array([r[1:4] for r in rows], np.float32)
    rot = np.round(np.array([[math.remainder(r[4], 2 * math.pi), r[5]] for r in rows]) * 10000).astype(np.int16)
    scale = np.round(np.clip(np.array([r[6:9] for r in rows]), 0, 60) * 1000).astype(np.uint16)
    tint = np.array([[round((int(r[9][i:i + 2], 16) / 255) ** 1.1 * 255) for i in (0, 2, 4)] + [255] for r in rows], np.uint8)      # square root of linear
    line = np.array([[*a, *b] for w in wires for a, b in zip(w, w[1:])], np.float32)
    solid = np.array(boxes, np.float32)
    sections, blob = {}, bytearray()
    for name, array in (('position', pos), ('box', solid), ('wire', line), ('rotation', rot), ('scale', scale), ('tint', tint)):
        while len(blob) % 4:
            blob.append(0)
        sections[name] = [len(blob), int(array.size)]
        blob += array.tobytes()
    with open(path, 'wb') as f:
        f.write(gzip.compress(bytes(blob), 9, mtime=0))
    return dict(count=n, assets=assets, sections=sections)


def main():
    start = time.time()

    def log(*what):
        print(f'{time.time() - start:5.1f}s', *what)
    data, survey = load()
    ground = Ground(data)
    streets = Streets(data, ground)
    buildings = [b for b in plan_buildings(data, survey, streets, ground) if not replaced(b)]
    places = all_places(ground)
    log('planned', len(buildings), 'buildings')

    rails = [LineString(w['pts']).intersection(box(X0, Z0, X1, Z1)) for w in data['ways'] if w['kind'] != 'road']
    rail_zone = unary_union([r.buffer(4.5) for r in rails])
    bell = box(BELL[0] - 1.7, BELL[1] - 1.7, BELL[0] + 1.7, BELL[1] + 1.7)

    # Garages and ramps need free ground, so they are placed before anything grows there.
    taken = unary_union([streets.driven.buffer(0.8), streets.walk.buffer(0.3), streets.built.buffer(1.2), ground.water.buffer(12), ground.cut.buffer(6), rail_zone, bell.buffer(6)])
    graph_lines = [(e, LineString([streets.nodes[e['from']], streets.nodes[e['to']]])) for e in streets.edges]
    built = unary_union([streets.built.buffer(0.5), rail_zone, ground.cut, ground.path_cut])
    shapely.prepare(built)
    garages, reserved = [], []
    for gid, name, wanted, street in GARAGES:
        # Close to its street, so that it is found from the road.
        line = unary_union([l for e, l in graph_lines if e['name'] == street])

        def way(x, z, line=line):
            gate = nearest_points(line, Point(x, z))[0]
            if not 13 < gate.distance(Point(x, z)) < 34:
                return None
            return gate, math.atan2(gate.x - x, gate.y - z), LineString([gate, (x, z)]).buffer(4.4, cap_style='flat'), built
        x, z, body = clear_spot(wanted, 8.2, 7.5, 0, unary_union([taken, *reserved]), 160, way)
        gate, yaw, lane, _ = way(x, z)
        reserved += [body.buffer(1.5), lane]
        garages.append(dict(id=gid, name=name, x=round(x, 2), z=round(z, 2), yaw=round(yaw, 4), lane=lane, body=body))
    ramps = []
    for i, (label, wanted) in enumerate(RAMPS):
        yaw = random.Random(label).uniform(0, 6.28)
        x, z, body = clear_spot(wanted, 5, 16, yaw, unary_union([taken, *reserved]))
        reserved.append(body)
        ramps.append(dict(id=f'ramp_{i + 1}', x=round(x, 2), y=0, z=round(z, 2), width=5.5, length=9, height=2.1, yaw=round(yaw, 3), label=label))
    keep_clear = [rail_zone, bell.buffer(1.2), *reserved, *[p.area for p in places]]
    log('garages', [(g['x'], g['z']) for g in garages], 'ramps', [(r['x'], r['z']) for r in ramps])

    plots = Plots(data, streets, buildings, ground, keep_clear, unary_union([p.area for p in places if p.bare_edges]))
    greenery = Greenery(data, survey, streets, plots, buildings, ground, keep_clear)
    furniture = Furniture(data, streets, plots, ground)
    furniture.leave(unary_union([p.area for p in places]))
    details = Details(data, streets, plots, greenery, furniture, buildings, ground, keep_clear, BELL)
    log(len(plots.fences), 'fences', len(greenery.trees), 'trees', len(furniture.items), 'street items')

    town = Town()
    works = Groundworks(town, streets, plots, furniture, ground, buildings)
    for p in [a for a in data['infra'] if a['cls'] == 'platform' and a['shape'] == 'poly']:
        works.platform(Polygon(p['pts']).buffer(0))
    for g in garages:
        area = unary_union([g['lane'], g['body']]).difference(unary_union([streets.driven, streets.walk, streets.built]))
        works.lay(area, ('Pavers', '9a938b'), 0.05, angle=g['yaw'])
    for area, colour in details.lines:
        works.lay(area, ('Plain', colour), 0.03, decal=True)
    for place in places:
        for area, look, lift, angle, decal in place.paving:
            works.lay(area, look, lift, angle=angle, decal=decal)
    log('streets and rails')

    boxes = [(x, (y0 + y1) / 2, z, half, (y1 - y0) / 2, thick, yaw) for x, z, half, thick, yaw, y0, y1 in works.wall_boxes]
    parts = town.parts
    for b in buildings:
        c = b.poly.centroid
        if b.landmark:
            k = Landmark(b.landmark, b.poly, b.floor)
            parts.append(('lm_' + b.landmark, k.frame.cx, b.floor, k.frame.cz, -k.frame.angle, 0.0, 1, 1, 1, 'ffffff'))
            parts += k.world_parts()
            for x0, z0, x1, z1, tall in k.solids:
                x, z = k.frame.world((x0 + x1) / 2, (z0 + z1) / 2)
                boxes.append((x, b.floor + tall / 2 - 0.8, z, (x1 - x0) / 2, tall / 2 + 0.8, (z1 - z0) / 2, -k.frame.angle))
            continue
        draw_building(town.house(c.x, c.y), b, survey['palette'])
        parts += b.parts
        boxes += building_boxes(b, ground)
    log(len(parts), 'house parts')

    level = lambda x, z: float(ground.top(np.array([x]), np.array([z]))[0])
    parts.append(('lm_bell_tower', BELL[0], level(*BELL) + 0.1, BELL[1], 0.35, 0.0, 1, 1, 1, 'ffffff'))
    boxes.append((BELL[0], level(*BELL) + 2, BELL[1], 1.7, 2.6, 1.7, 0.35))
    for place in places:
        parts += place.parts
        boxes += place.boxes
        furniture.wires += place.wires
        for hook in place.hooks:
            furniture.connect(hook)
        furniture.parked += [(round(x, 2), round(furniture.top(x, z), 2), round(z, 2), round(yaw, 3), model, colour) for x, z, yaw, model, colour in place.cars]
    for fences, height_at in ((plots.fences + [f for p in places for f in p.fences], ground.top), (plots.bridge_rails, ground.natural)):
        panels, fence_boxes = fence_panels(fences, height_at)
        parts += panels
        boxes += fence_boxes
    for style, x, z, yaw, width, tint, opened in plots.gates:
        asset = 'wicket' if style == 'wicket' else f'gate_{style}' + ('_open' if opened else '')
        parts.append((asset, x, level(x, z), z, yaw, 0.0, width / (1.1 if style == 'wicket' else 3.6), 1, 1, tint))
        if not opened:
            boxes.append((x, level(x, z) + 0.7, z, width / 2, 0.8, 0.08, yaw))
    tree_tints = ['ffffff', 'f2f4e6', 'e6ecd2', 'fff4dc', 'd9e2c6', 'f7ecc8']
    rng = random.Random(8)
    for kind, x, z, scale, yaw in greenery.trees:
        parts.append((kind, x, level(x, z), z, yaw, 0.0, scale, scale * rng.uniform(0.9, 1.12), scale, rng.choice(tree_tints)))
        if kind not in ('shrub', 'thuja') and streets.driven.distance(Point(x, z)) < 22:
            boxes.append((x, level(x, z) + 1.5, z, 0.22 * scale, 1.8, 0.22 * scale, 0.0))
    for asset, x, y, z, yaw, scale, tint in furniture.items:
        if asset.startswith('sign_street:'):
            parts.append((f'plate_{STREET_NAMES.index(asset.split(":")[1])}', x, y, z, yaw, 0.0, 1, 1, 1, tint))
            asset = 'sign_street'
        parts.append((asset, x, y, z, yaw, 0.0, scale, scale, scale, tint))
        if 'shelter' in asset:
            boxes.append((x - math.sin(yaw) * 0.8, y + 1.2, z - math.cos(yaw) * 0.8, 1.9, 1.3, 0.15, yaw))
        elif asset in BLOCKING:
            across, along = BLOCKING[asset]
            boxes.append((x, y + 1.0, z, across * scale, 1.3, along * scale, yaw))
    log(len(parts), 'parts', len(boxes), 'collision boxes')

    meshes = [(f'cell_{i}_{j}', m.arrays()) for (i, j), m in sorted(town.cells.items())]
    meshes += [(f'house_{i}_{j}', m.arrays()) for (i, j), m in sorted(town.houses.items())]
    meshes += [(f'paint_{i}_{j}', m.arrays()) for (i, j), m in sorted(town.decals.items())]
    caps, count = [], 0
    for pts, tris in works.caps:
        caps.append((pts, tris + count))
        count += len(pts)
    zero = Model('caps')
    zero.sheet(np.concatenate([p for p, _ in caps]), np.concatenate([t for _, t in caps]), np.zeros((count, 2)))
    path = Model('path')
    path.sheet(*works.path_floor, np.zeros((len(works.path_floor[0]), 2)))
    meshes += [('caps', zero.arrays()), ('path', path.arrays()), ('water', works.water().arrays())]
    total = glb(meshes, os.path.join(OUT, 'town.pack'))
    log(total, 'triangles in town.pack')
    index = pack(parts, boxes, [*furniture.wires, *works.wires], os.path.join(OUT, 'placements.pack'))

    strolls = Strolls(streets, boxes, furniture.parked, greenery.trees)
    layout = dict(kit=index, **graph(data, streets, ground, strolls), garages=[{k: v for k, v in g.items() if k not in ('lane', 'body')} for g in garages], ramps=ramps,
                  parked=[list(p) for p in furniture.parked], heights=heights(ground), waterLevel=WATER_LEVEL, cut=cut(ground), surfaces=MATERIALS)
    with open(os.path.join(OUT, 'layout.json'), 'w') as f:
        json.dump(layout, f, separators=(',', ':'), ensure_ascii=False)
    ground_picture(streets, ground, data, [lawn for p in places for lawn in p.lawns]).save(os.path.join(OUT, 'ground.webp'), quality=82, method=4)
    for name in ('town.pack', 'placements.pack', 'layout.json', 'ground.webp'):
        log(name, os.path.getsize(os.path.join(OUT, name)) // 1024, 'KB')


def heights(ground):
    """Coarse 48 m grid in centimetres plus the 4 m cells that differ from it."""
    x, z = grid_points(FINE)
    off = np.abs(ground.fine - ground.natural(x, z)) > 0.011
    flat = np.nonzero(off.ravel())[0]
    return dict(area=[X0, X1, Z0, Z1], coarseCell=COARSE, fineCell=FINE, datum=DATUM, coarse=np.round(ground.coarse * 100).astype(int).ravel().tolist(),
                at=np.diff(flat, prepend=0).tolist(), to=np.round(ground.fine.ravel()[flat] * 100).astype(int).tolist(),
                fineTiles=np.nonzero(ground.fine_tiles.ravel())[0].tolist())


def cut(ground):
    """Outlines of the dip under the railway, where the game needs to know on which level a point is."""
    ring = lambda p: [[round(x, 2), round(z, 2)] for x, z in p.exterior.coords[:-1]]
    s = np.arange(PATH_FROM, PATH_TO + 1, 5.0)
    middle = np.array(ground.frame.offset(s, (PATH_LEFT + CUT_LEFT) / 2))
    drop = ground.natural(middle[:, 0], middle[:, 1]) - ground.path_floor(middle[:, 0], middle[:, 1])
    return dict(road=ring(ground.cut), path=ring(ground.path_cut), dip=np.round(np.column_stack([middle, drop]), 2).tolist())


def district(x, z):
    d = math.hypot(x - 150, z - 170)
    return 'downtown' if d < 330 else 'outskirts' if x < -760 or z < -260 or x > 640 else 'residential'


def short(name):
    return (name or '').replace('Świętego Brata Alberta Adama Chmielowskiego', 'Świętego Brata Alberta').replace('Jana Kochanowskiego', 'Kochanowskiego').replace('Mikołaja Reja', 'Reja')


def graph(data, streets, ground, strolls):
    nodes = [[x, z, round(float(ground.surface(np.array([x]), np.array([z]))[0]), 2), district(x, z)] for x, z in streets.nodes]
    walks = streets.walk
    shapely.prepare(walks)
    edges, lines = [], []
    for e in streets.edges:
        a, b = streets.nodes[e['from']], streets.nodes[e['to']]
        line = LineString([a, b])
        lines.append(line)
        ux, uz = (b[0] - a[0]) / line.length, (b[1] - a[1]) / line.length
        side = []
        for s in (1, -1):        # left, right of travel
            p = line.interpolate(0.5, normalized=True)
            off = e['width'] / 2 + 1.0
            side.append(1.8 if shapely.contains_xy(walks, p.x + uz * s * off, p.y - ux * s * off) else 0)
        name = short(e['name'])
        if name and not name.startswith('Plac'):
            name = 'ul. ' + name
        edges.append([e['from'], e['to'], name, e['cls'], e['width'], e['speed'], *side])
    tree = shapely.STRtree(lines)
    by_street = defaultdict(list)
    for i, e in enumerate(streets.edges):
        by_street[e['name']].append(i)

    def curb(x, z, street):
        """The kerb point in front of (x, z), on its own street if that is near."""
        p = Point(x, z)
        own = by_street.get(street, [])
        i = min(own, key=lambda i: lines[i].distance(p), default=None)
        if i is None or lines[i].distance(p) > 90:
            i = int(tree.nearest(p))
        q = lines[i].interpolate(lines[i].project(p))
        n = math.hypot(x - q.x, z - q.y) or 1
        off = streets.edges[i]['width'] / 2 + 0.9
        return i, q.x + (x - q.x) / n * off, q.y + (z - q.y) / n * off
    spots, places = [], []
    blocked = streets.built.buffer(0.3)
    shapely.prepare(blocked)

    def add(x, z, i, address, place=None, gap=17):
        if any(math.hypot(x - s[0], z - s[1]) < gap for s in spots) or not VILLAGE.contains(Point(x, z).buffer(16)) or shapely.contains_xy(blocked, x, z):
            return False
        y = float(ground.surface(np.array([x]), np.array([z]))[0])
        if float(ground.natural(np.array([x]), np.array([z]))[0]) - y > 0.5:        # nobody waits down in the underpass
            return False
        e = streets.edges[i]
        a, b = streets.nodes[e['from']], streets.nodes[e['to']]
        n = math.dist(a, b)
        spots.append([round(x, 2), round(z, 2), round(y, 2), i, district(x, z), address, place, strolls.near(x, z, (b[0] - a[0]) / n, (b[1] - a[1]) / n)])
        return True
    for pid, name, style, at, street, tall in PLACES:
        i, x, z = curb(*at, street)
        poly = min((Polygon(b['poly']) for b in data['buildings']), key=lambda p: p.distance(Point(at)))
        size = poly.bounds if poly.distance(Point(at)) < 12 else (at[0] - 8, at[1] - 8, at[0] + 8, at[1] + 8)
        places.append(dict(id=pid, name=name, style=style, x=at[0], z=at[1], w=round(size[2] - size[0], 1), d=round(size[3] - size[1], 1), height=tall,
                           curbX=round(x, 2), curbZ=round(z, 2)))
        add(x, z, i, name, pid, 6)
    rng = random.Random(11)
    homes = [a for a in data['addresses'] if a['town'] in (None, 'Czernica', 'Jeszkowice') and a['street'] and VILLAGE.contains(Point(a['at']).buffer(26))]
    rng.shuffle(homes)
    homes.sort(key=lambda a: (a['street'], a['number']) not in ALWAYS)
    for a in homes:
        i, x, z = curb(*a['at'], a['street'])
        if math.hypot(x - a['at'][0], z - a['at'][1]) < 60:
            name = short(a['street'])
            add(x, z, i, f"{'' if name.startswith('Plac') else 'ul. '}{name} {a['number']}", None, 24)
    return dict(nodes=nodes, edges=edges, spots=spots, places=places)


if __name__ == '__main__':
    main()
