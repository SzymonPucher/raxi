"""Draws the surface textures and the sign sheet of the Czernica map.

    python blender/czernica/textures.py

Surfaces are neutral: every one averages to the same mid grey, and the game multiplies it with the
colour of the wall, roof or road it covers. They are stacked into one strip that becomes a texture
array, so a whole neighbourhood can be drawn in one go. The second strip holds the cut-outs (leaves,
wire mesh, grass); its right half is the mask.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates, uniform_filter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'src', 'assets', 'czernica')
SIZE = 256

# name: metres covered by one repeat. The order is the layer number in the game.
SURFACES = {
    'Plain': 1.0, 'Plaster': 3.0, 'RoofTile': 1.8, 'RoofSheet': 2.1, 'Seam': 2.0, 'Felt': 4.0, 'Brick': 1.5,
    'WhiteStone': 2.4, 'Concrete': 3.0, 'Boards': 1.4, 'Asphalt': 6.0, 'Pavers': 1.6, 'Gravel': 3.0, 'Setts': 1.6,
    'Grass': 5.0, 'Soil': 5.0, 'Bark': 1.2, 'Corrugated': 1.2, 'Ballast': 2.5, 'SplitStone': 2.0, 'Gabion': 1.4,
    'Foliage': 1.8, 'FencePanel': 2.0, 'Slabs': 2.0, 'Glass': 1.0, 'Sleepers': 2.4, 'GridPavers': 1.6,
    'Cloth': 1.6, 'LimeBrick': 1.5, 'RockFace': 2.0,
}
CUTOUTS = {      # the two kinds of wire come first: the game draws them differently far away
    'ChainLink': 0.5, 'WeldedMesh': 1.0, 'OakLeaves': 1.0, 'BirchLeaves': 1.0, 'WillowLeaves': 1.0,
    'GrassTuft': 1.0, 'Thuja': 1.0, 'FruitLeaves': 1.0, 'Corn': 1.0, 'Skirt': 1.0, 'PineTuft': 1.0, 'Thicket': 1.0,
    'Litter': 1.0, 'Blossoms': 1.0, 'Plumes': 1.0, 'Panicle': 1.0,
}
LAYER = {name: i for i, name in enumerate(SURFACES)}
CUTOUT_LAYER = {name: i for i, name in enumerate(CUTOUTS)}

rng = np.random.default_rng(55003)
yy, xx = np.mgrid[0:SIZE, 0:SIZE] / SIZE


def noise(scale, stretch=(1, 1), power=1.0):
    """Tileable noise in [-1, 1]; `scale` is the feature size as a fraction of the tile, `stretch` squeezes x or y."""
    f = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    ky, kx = np.meshgrid(np.fft.fftfreq(SIZE) * SIZE, np.fft.fftfreq(SIZE) * SIZE, indexing='ij')
    k = np.hypot(kx * stretch[1], ky * stretch[0]) * scale
    out = np.real(np.fft.ifft2(f * np.exp(-(k ** 2) * 2)))
    out /= np.abs(out).max()
    return np.sign(out) * np.abs(out) ** power


def grain(amount):
    return rng.standard_normal((SIZE, SIZE)) * amount


def neutral(rgb):
    """Scales a picture so that its linear average is 0.5 in every channel."""
    if rgb.ndim == 2:
        rgb = np.repeat(rgb[..., None], 3, 2)
    rgb = np.clip(rgb, 0, None)
    grey = rgb.mean()
    linear = np.clip(rgb / grey * 0.5, 0, 1)
    linear *= 0.5 / linear.mean()
    linear = np.clip(linear, 0, 1)
    srgb = np.where(linear < 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    return (srgb * 255 + 0.5).astype(np.uint8)


def tint(grey, warm):
    """Adds a slight warm (+) or cool (-) cast that varies with `warm`."""
    return np.stack([grey * (1 + 0.5 * warm), grey, grey * (1 - 0.7 * warm)], 2)


def cells(columns, rows, offset=0.5, joint=0.04, jitter=0.18, aspect=1.0):
    """Running bond: returns (tone per brick, 1 on the face / 0 in the joint)."""
    row = np.floor(yy * rows).astype(int)
    shift = (row % 2) * offset
    col = np.floor(xx * columns + shift).astype(int) % columns
    fx, fy = (xx * columns + shift) % 1, (yy * rows) % 1
    tone = 1 + (rng.random((rows, columns))[row, col] - 0.5) * 2 * jitter
    jx, jy = joint * columns / max(columns, rows * aspect), joint * rows / max(columns, rows * aspect)
    edge = np.minimum(np.minimum(fx, 1 - fx) / jx, np.minimum(fy, 1 - fy) / jy)
    return tone, np.clip(edge, 0, 1), fx, fy


def voronoi(count, seed, stretch=1.0):
    """Irregular stones: (index of the nearest seed, distance to the border)."""
    r = np.random.default_rng(seed)
    n = int(math.sqrt(count))
    gx, gy = np.meshgrid(np.arange(n), np.arange(n))
    px, py = (gx.ravel() + r.uniform(0.1, 0.9, n * n)) / n, (gy.ravel() + r.uniform(0.1, 0.9, n * n)) / n
    tree = cKDTree(np.column_stack([px % 1, (py % 1) * stretch]), boxsize=(1, stretch))
    d, owner = tree.query(np.column_stack([xx.ravel(), yy.ravel() * stretch]), k=2)
    d = d.reshape(SIZE, SIZE, 2) * n
    return owner[:, 0].reshape(SIZE, SIZE), d[..., 1] - d[..., 0], n * n


def stones(count, seed, joint, contrast, warm=0.0, stretch=1.0):
    owner, border, n = voronoi(count, seed, stretch)
    r = np.random.default_rng(seed + 1)
    tone = 1 + (r.random(n)[owner] - 0.5) * contrast
    face = np.clip(border / joint, 0, 1)
    dome = 0.86 + 0.14 * np.clip(border / (joint * 3), 0, 1)
    grey = tone * dome * (0.35 + 0.65 * face) + grain(0.03) + noise(0.03) * 0.06
    return tint(grey, (r.random(n)[owner] - 0.5) * warm)


def surfaces():
    global rng
    s = {}
    s['Plain'] = np.ones((SIZE, SIZE))
    s['Plaster'] = 1 + noise(0.16) * 0.05 + noise(0.03) * 0.03 + noise(0.05, (1, 0.12)) * 0.045 + grain(0.022)
    # Pantiles: a wave across, a lip at the bottom of every course.
    tone, _, fx, fy = cells(8, 6, 0, 0.02, 0.09)
    wave = 0.80 + 0.30 * np.sin(np.pi * fx) ** 0.8
    lip = np.where(fy > 0.86, 0.58, 1.0) * (0.92 + 0.12 * fy)
    s['RoofTile'] = tint(wave * lip * tone + noise(0.2) * 0.07 + grain(0.02), noise(0.12) * 0.1)
    # Pressed metal tiles: waves lit from one side, and the lip of every course follows them.
    fx, fy = (xx * 10) % 1, (yy * 6) % 1
    wave = 1 + 0.25 * np.sin(2 * np.pi * fx) + 0.15 * np.exp(-((fx - 0.27) / 0.1) ** 2)
    lip = 0.915 - 0.05 * np.cos(2 * np.pi * (fx - 0.27))
    s['RoofSheet'] = wave * np.where(fy > lip, 0.66, np.where(fy > lip - 0.06, 1.1, 1.0)) * (0.94 + 0.09 * fy) + noise(0.3) * 0.04
    fx = (xx * 4) % 1
    s['Seam'] = 1 + noise(0.3) * 0.05 + np.where(fx < 0.035, 0.32, 0) - np.where((fx > 0.035) & (fx < 0.085), 0.35, 0)
    s['Felt'] = 1 + noise(0.12) * 0.09 + grain(0.05) - np.where((yy * 4) % 1 < 0.02, 0.18, 0)
    tone, face, *_ = cells(6, 20, 0.5, 0.055, 0.22, 0.33)
    s['Brick'] = tint(np.where(face > 0.6, tone + grain(0.05), 1.22 + grain(0.04)), np.where(face > 0.6, (tone - 1) * 0.35, -0.12))
    s['WhiteStone'] = stones(36, 7, 0.10, 0.22, 0.10)
    s['Concrete'] = 1 + noise(0.2) * 0.09 + noise(0.05, (1, 0.25)) * 0.06 + grain(0.03)
    fx = (xx * 10) % 1
    board = 1 + (rng.random(10)[np.floor(xx * 10).astype(int)] - 0.5) * 0.24
    s['Boards'] = tint(board * np.where(fx < 0.07, 0.42, 1) + noise(0.02, (1, 0.05)) * 0.12, noise(0.1, (1, 0.1)) * 0.12)
    speck = np.where(rng.random((SIZE, SIZE)) > 0.94, 0.22, 0)
    crack = np.where(np.abs(noise(0.16)) < 0.006, 0.16, 0)
    s['Asphalt'] = 1 + noise(0.25) * 0.08 + noise(0.06) * 0.07 + grain(0.075) + speck - crack
    tone, face, *_ = cells(8, 16, 0.5, 0.04, 0.12, 0.5)
    s['Pavers'] = tint(tone * (0.6 + 0.4 * face) + grain(0.035) + noise(0.3) * 0.05, (tone - 1) * 0.25)
    s['Gravel'] = tint(stones(1600, 11, 0.24, 0.6)[..., 0] + noise(0.25) * 0.1, noise(0.1) * 0.12)
    s['Setts'] = stones(196, 13, 0.16, 0.42, 0.12)
    blades = noise(0.012, (1, 0.35)) * 0.30 + noise(0.008, (0.5, 1)) * 0.16
    s['Grass'] = tint(1 + blades + noise(0.18) * 0.12 + grain(0.07), noise(0.09) * 0.2)
    s['Soil'] = tint(1 + noise(0.03) * 0.18 + noise(0.2) * 0.12 + np.sin(xx * 2 * np.pi * 7) * 0.12 + grain(0.06), noise(0.1) * 0.12)
    s['Bark'] = 1 + noise(0.03, (1, 0.12)) * 0.45 + grain(0.05)
    fx = (xx * 6) % 1
    s['Corrugated'] = np.select([fx < 0.35, fx < 0.45, fx < 0.90], [1.1, 0.72, 0.98], 1.28) + noise(0.3) * 0.05
    s['Ballast'] = tint(stones(900, 17, 0.24, 0.75)[..., 0], noise(0.12) * 0.1)
    tone, face, *_ = cells(3, 12, 0.37, 0.05, 0.26, 0.5)
    s['SplitStone'] = tint(tone * (0.45 + 0.55 * face) + noise(0.03) * 0.22 + grain(0.05), (tone - 1) * 0.3)
    s['Gabion'] = stones(144, 19, 0.2, 0.55, 0.18)
    wire = (np.abs((xx * 8) % 1 - 0.5) > 0.47) | (np.abs((yy * 8) % 1 - 0.5) > 0.47)
    s['Gabion'] = np.where(wire[..., None], 1.25, s['Gabion'])
    leaf = noise(0.018) * 0.5 + noise(0.035) * 0.35
    s['Foliage'] = tint(np.clip(1 + leaf + grain(0.12), 0.25, 2), noise(0.03) * 0.2)
    # Concrete fence: three stacked panels between posts, each cast with a stone relief.
    fy = (yy * 4) % 1
    tone, face, *_ = cells(8, 12, 0.5, 0.05, 0.12, 0.7)
    s['FencePanel'] = tone * (0.72 + 0.28 * face) * np.where(fy < 0.06, 0.62, 1) + noise(0.15) * 0.07 + grain(0.025)
    tone, face, *_ = cells(4, 4, 0, 0.022, 0.09)
    s['Slabs'] = tone * (0.6 + 0.4 * face) + noise(0.1) * 0.05 + grain(0.03)
    s['Glass'] = glass()
    # Track bed: sleepers across every 0.6 m, rails are modelled.
    fy = (yy * 4) % 1
    bed = stones(900, 23, 0.24, 0.7)[..., 0] * 0.82
    s['Sleepers'] = tint(np.where((fy < 0.42) & (np.abs(xx - 0.5) < 0.5), 1.35 + noise(0.05, (0.2, 1)) * 0.2, bed), noise(0.1) * 0.1)
    # Openwork slabs of parking bays: a lattice of concrete ribs, the openings filled with dirt and moss.
    fx, fy = np.abs(((xx + yy) * 8) % 1 - 0.5), np.abs(((xx - yy) * 8) % 1 - 0.5)
    rib = np.clip((np.maximum(fx, fy) - 0.3) / 0.06, 0, 1)[..., None]
    soil = np.stack([0.72 + noise(0.02) * 0.16, 0.68 + noise(0.02) * 0.18, 0.56 + noise(0.03) * 0.12], 2) * (0.92 + grain(0.12))[..., None]
    s['GridPavers'] = soil * (1 - rib) + tint(1.05 + grain(0.05) + noise(0.12) * 0.09, noise(0.1) * 0.05) * rib
    # Woven sheet over a tunnel greenhouse; the game lets daylight shine through it.
    weave = np.sin(xx * 2 * np.pi * 64) * np.sin(yy * 2 * np.pi * 64)
    s['Cloth'] = 1 + weave * 0.03 + noise(0.22) * 0.05 + noise(0.07, (1, 0.25)) * 0.035
    # Later additions draw from numbers of their own, so that the pictures above stay as they are.
    kept, rng = rng, np.random.default_rng(55004)
    tone, face, *_ = cells(6, 20, 0.5, 0.045, 0.1, 0.33)
    s['LimeBrick'] = tint(tone * (0.7 + 0.3 * face) + noise(0.15) * 0.12 + noise(0.03) * 0.06 + grain(0.04), noise(0.1) * 0.12)
    # Blocks with a hewn face, lit from above.
    tone, face, _, fy = cells(8, 12, 0.5, 0.06, 0.1, 0.7)
    s['RockFace'] = tone * (0.55 + 0.45 * face) * (1.14 - 0.26 * fy) + (noise(0.025) * 0.2 + noise(0.06) * 0.12) * face + grain(0.04)
    rng = kept
    return s


def glass():
    """A window pane at daytime: dark room, bright sky towards the top, lace curtains at the sides."""
    img = 0.55 + 0.75 * (1 - yy) ** 2 + noise(0.3) * 0.12
    folds = 0.5 + 0.5 * np.sin(xx * 2 * np.pi * 9 + np.sin(yy * 6) * 0.6)
    side = np.clip(1 - np.minimum(xx, 1 - xx) / (0.16 + 0.12 * yy), 0, 1) ** 0.5
    img = img * (1 - 0.65 * side) + side * (1.3 + 0.35 * folds) * 0.65
    band = np.clip((0.20 - yy) / 0.03, 0, 1)
    return img * (1 - 0.5 * band) + band * (1.35 + 0.2 * folds) * 0.5


# -- cut-outs --------------------------------------------------------------------------------------

CUTOUT_SIZE = 512
BIG = CUTOUT_SIZE * 2


def blank():
    return Image.new('RGBA', (BIG, BIG), (0, 0, 0, 0))


def leafy(draw_leaf, twigs, leaves, spread, seed, autumn=0.0):
    """A cluster of twigs seen from outside: leaves in tufts along each twig, lighter towards the front."""
    r = np.random.default_rng(seed)
    img = blank()
    d = ImageDraw.Draw(img)
    for i in range(twigs):
        front = i / twigs
        a = i * 2.39996 + r.uniform(-0.3, 0.3)
        start = r.uniform(0.0, 0.24) * (1 - front * 0.6)
        length = spread * r.uniform(0.62, 1.0) - start * 0.4
        x0, y0 = 0.5 + math.cos(a) * start, 0.5 + math.sin(a) * start
        bend = r.uniform(-0.5, 0.5)
        warm = autumn if r.random() < 0.25 else 0.0
        for k in range(leaves):
            t = (k + r.random()) / leaves
            x = x0 + math.cos(a + bend * t) * length * t + r.normal(0, 0.028 * (1 - 0.45 * t))
            y = y0 + math.sin(a + bend * t) * length * t + r.normal(0, 0.028 * (1 - 0.45 * t))
            light = 0.55 + 0.42 * front + 0.16 * t + r.uniform(-0.14, 0.14)
            draw_leaf(d, x * BIG, y * BIG, a + r.choice([-0.8, 0.8]) + r.uniform(-0.5, 0.5), light, r, warm)
    return img


def thicket(draw_leaf, count, seed):
    """Dense small foliage that repeats in both directions, for hedges and thujas."""
    r = np.random.default_rng(seed)
    img = blank()
    d = ImageDraw.Draw(img)
    for i in range(count):
        x, y, a, light = r.random() * BIG, r.random() * BIG, r.uniform(0, 2 * math.pi), 0.55 + 0.5 * i / count + r.uniform(-0.12, 0.12)
        size = r.uniform(0.75, 1.2)
        for ox in (-BIG, 0, BIG):
            for oy in (-BIG, 0, BIG):
                if -BIG * 0.05 < x + ox < BIG * 1.05 and -BIG * 0.05 < y + oy < BIG * 1.05:
                    draw_leaf(d, x + ox, y + oy, a, light, np.random.default_rng(i), 0.0, size)
    return img


def skirt(seed):
    """One whorl of spruce boughs, repeating sideways: closed at the top, ragged tips below."""
    r = np.random.default_rng(seed)
    img = blank()
    d = ImageDraw.Draw(img)
    boughs = 9
    for layer in range(3):
        for k in range(boughs):
            x0 = (k + layer / 3 + r.uniform(-0.15, 0.15)) / boughs
            tip = 0.66 + 0.11 * layer + r.uniform(-0.1, 0.1)
            for side in np.linspace(-1, 1, 15):
                for j in range(16):
                    t = (j + r.random()) / 16
                    y = t * tip
                    x = x0 + side * 0.085 * math.sin(math.pi * min(1, 0.2 + t * 0.86)) + r.normal(0, 0.004)
                    ln = 0.05 * r.uniform(0.7, 1.3)
                    a = math.pi / 2 - side * 0.75 + r.uniform(-0.25, 0.25)
                    light = 0.5 + 0.2 * layer + 0.35 * t - 0.12 * abs(side) + r.uniform(-0.12, 0.12)
                    for ox in (-1, 0, 1):
                        if -0.06 < x + ox < 1.06:
                            px, py = (x + ox) * BIG, y * BIG
                            d.line([(px, py), (px + math.cos(a) * ln * BIG, py + math.sin(a) * ln * BIG)], fill=shade(light, r), width=max(3, BIG // 150))
    return img


def pine_tuft(seed):
    """Bunches of long needles radiating from the twig ends."""
    r = np.random.default_rng(seed)
    img = blank()
    d = ImageDraw.Draw(img)
    for i in range(46):
        a, rad = i * 2.39996, math.sqrt((i + 0.5) / 46) * 0.36
        x, y = 0.5 + math.cos(a) * rad, 0.5 + math.sin(a) * rad
        for _ in range(44):
            b, ln = r.uniform(0, 2 * math.pi), r.uniform(0.05, 0.1)
            light = 0.5 + 0.35 * r.random() + 0.25 * i / 46
            d.line([(x * BIG, y * BIG), ((x + math.cos(b) * ln) * BIG, (y + math.sin(b) * ln) * BIG)], fill=shade(light, r), width=max(3, BIG // 260))
    return img


def blossoms(seed):
    """Loose heads of small five-petalled flowers, dense in the middle; painted in the colour of the plant."""
    r = np.random.default_rng(seed)
    img = blank()
    d = ImageDraw.Draw(img)
    petal = oval(0.0135, 0.8)
    for i in range(330):
        a, rad = i * 2.39996 + r.uniform(-0.2, 0.2), math.sqrt((i + 0.5) / 330) * 0.45 * r.uniform(0.8, 1.04)
        x, y = 0.5 + math.cos(a) * rad, 0.5 + math.sin(a) * rad
        light, turn = r.uniform(0.78, 1.2), r.uniform(0, 1.26)
        for k in range(5):
            b = turn + k * 1.2566
            petal(d, (x + math.cos(b) * 0.0125) * BIG, (y + math.sin(b) * 0.0125) * BIG, b, light * (0.94 + 0.03 * k), r, 0.0, 1.0)
        d.ellipse([(x - 0.004) * BIG, (y - 0.004) * BIG, (x + 0.004) * BIG, (y + 0.004) * BIG], fill=(150, 140, 96, 255))
    return img


def panicle(seed):
    """One upright head of small four-petalled flowers, as panicle hydrangeas carry them."""
    r = np.random.default_rng(seed)
    img = blank()
    d = ImageDraw.Draw(img)
    petal = oval(0.036, 0.85)
    for i in range(460):
        t, side = r.random(), r.uniform(-1, 1)      # t is 0 at the foot of the head, 1 at its tip
        half = 0.45 * math.sin(math.pi * (0.24 + 0.76 * t)) ** 0.75
        x, y = 0.5 + side * half, 0.94 - 0.88 * t + r.normal(0, 0.012)
        light, turn = 0.86 + 0.32 * i / 460 + 0.12 * (0.5 - abs(side)) + r.uniform(-0.07, 0.07), r.uniform(0, 1.57)
        for k in range(4):
            b = turn + k * 1.5708
            petal(d, (x + math.cos(b) * 0.027) * BIG, (y + math.sin(b) * 0.027) * BIG, b, light * (0.93 + 0.035 * k), r, 0.0, 1.0)
        d.ellipse([(x - 0.006) * BIG, (y - 0.006) * BIG, (x + 0.006) * BIG, (y + 0.006) * BIG], fill=(190, 182, 140, 255))
    return img


def plumes(seed):
    """Arching blades with fluffy ears, as fountain grass has them."""
    r = np.random.default_rng(seed)
    img = blank()
    d = ImageDraw.Draw(img)
    for i in range(150):
        ear = i > 118
        lean, h = r.uniform(-1, 1), r.uniform(0.62, 0.95) if ear else r.uniform(0.45, 0.85)
        x0 = 0.5 + lean * 0.09 + r.normal(0, 0.02)
        t = np.linspace(0, 1, 9)
        xs = (x0 + lean * 0.36 * t ** 1.7) * BIG
        ys = (1 - h * (t - 0.32 * abs(lean) * t ** 2.4)) * BIG
        light = r.uniform(0.55, 1.05)
        d.line(list(zip(xs, ys)), fill=shade(light, r, 0.04), width=max(4, BIG // (260 if ear else 190)))
        if ear:
            for k in range(70):
                s = r.uniform(0.72, 1.0)
                x, y = np.interp(s, t, xs), np.interp(s, t, ys)
                b = math.atan2(ys[-1] - ys[-2], xs[-1] - xs[-2]) + r.choice([-0.55, 0.55])
                ln = BIG * 0.026 * math.sin(math.pi * min(0.98, (s - 0.66) / 0.38))
                d.line([(x, y), (x + math.cos(b) * ln, y + math.sin(b) * ln)], fill=shade(r.uniform(0.95, 1.3), r, 0.05), width=max(3, BIG // 300))
    return img


def shade(light, r, warm=0.0):
    v = min(255, max(0, int(188 * light)))
    w = r.uniform(-0.06, 0.10) + warm
    return (min(255, int(v * (1 + w))), v, max(0, int(v * (1 - 1.6 * abs(w)))), 255)


def oval(size, slim):
    def leaf(d, x, y, a, light, r, warm=0.0, scale=None):
        n, s = 9, size * (scale or r.uniform(0.75, 1.2)) * BIG
        pts = []
        for k in range(n):
            t = k / n * 2 * math.pi
            u, v = math.cos(t) * s, math.sin(t) * s * slim
            pts.append((x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)))
        d.polygon(pts, fill=shade(light, r, warm))
    return leaf


def cutouts():
    c = {}
    c['OakLeaves'] = leafy(oval(0.021, 0.62), 30, 46, 0.46, 1, 0.12)
    c['BirchLeaves'] = leafy(oval(0.0135, 0.7), 34, 62, 0.46, 2, 0.14)
    c['FruitLeaves'] = leafy(oval(0.019, 0.5), 28, 48, 0.45, 3, 0.08)
    c['WillowLeaves'] = leafy(oval(0.028, 0.17), 34, 50, 0.46, 4, 0.05)
    c['Thuja'] = leafy(oval(0.02, 0.36), 34, 46, 0.45, 6)
    c['Skirt'] = skirt(5)
    c['PineTuft'] = pine_tuft(7)
    c['Thicket'] = thicket(oval(0.022, 0.42), 1900, 9)
    img = blank()
    d = ImageDraw.Draw(img)
    for k in range(-8, 17):
        for sgn in (1, -1):
            x0 = k * BIG / 8
            d.line([(x0, 0), (x0 + sgn * BIG, BIG)], fill=(190, 192, 190, 255), width=13)
    c['ChainLink'] = img
    img = blank()
    d = ImageDraw.Draw(img)
    for k in range(20):
        d.line([(k * BIG / 20 + 6, 0), (k * BIG / 20 + 6, BIG)], fill=(188, 188, 188, 255), width=9)
    for k in range(5):
        d.line([(0, k * BIG / 5 + 6), (BIG, k * BIG / 5 + 6)], fill=(200, 200, 200, 255), width=13)
    c['WeldedMesh'] = img
    r = np.random.default_rng(8)
    img = blank()
    d = ImageDraw.Draw(img)
    for k in range(120):
        x, h, lean = r.uniform(0.05, 0.95) * BIG, r.uniform(0.35, 0.98) * BIG, r.uniform(-0.12, 0.12) * BIG
        d.polygon([(x - 6, BIG), (x + 6, BIG), (x + lean * 0.5 + 4, BIG - h * 0.6), (x + lean, BIG - h), (x + lean * 0.5 - 4, BIG - h * 0.6)],
                  fill=shade(r.uniform(0.7, 1.1), r, 0.05))
    c['GrassTuft'] = img
    img = blank()
    d = ImageDraw.Draw(img)
    for k in range(20):
        x, top = (k + r.uniform(0.2, 0.8)) / 20 * BIG, BIG * r.uniform(0.05, 0.16)
        light = r.uniform(0.65, 1.0)
        d.line([(x, BIG), (x, top)], fill=shade(light, r, 0.1), width=BIG // 110)
        for _ in range(4):
            d.line([(x, top + BIG * 0.03), (x + r.uniform(-0.03, 0.03) * BIG, top - BIG * 0.045)], fill=shade(1.0, r, 0.3), width=BIG // 220)
        for j in range(9):
            y, side, ln = BIG * (0.16 + 0.088 * j + r.uniform(-0.03, 0.03)), (1 if j % 2 else -1), BIG * r.uniform(0.09, 0.17)
            arc = [(x + side * ln * t, y - ln * 0.95 * math.sin(math.pi * min(1, t * 0.8 + 0.02))) for t in np.linspace(0, 1, 7)]
            w = BIG * 0.0095
            d.polygon([(p, q - w * (1 - i / 6)) for i, (p, q) in enumerate(arc)] + [(p, q + w * (1 - i / 6)) for i, (p, q) in reversed(list(enumerate(arc)))], fill=shade(light + r.uniform(-0.1, 0.2), r))
    c['Corn'] = img
    r = np.random.default_rng(14)
    img = blank()
    d = ImageDraw.Draw(img)
    fallen = oval(0.011, 0.7)
    for k in range(620):
        a, rad = r.uniform(0, 2 * math.pi), abs(r.normal(0, 0.19))
        if rad < 0.47:
            fallen(d, (0.5 + math.cos(a) * rad) * BIG, (0.5 + math.sin(a) * rad) * BIG, r.uniform(0, 6.28), r.uniform(0.6, 1.15), r, r.uniform(0, 0.5))
    c['Litter'] = img
    c['Blossoms'] = blossoms(23)
    c['Plumes'] = plumes(24)
    c['Panicle'] = panicle(23)
    return c


def settle(img):
    """Shrinks the drawing, spreads leaf colour under the mask and evens out the average tone."""
    size = CUTOUT_SIZE
    alpha = np.asarray(img.resize((size, size), Image.LANCZOS)).astype(float)[..., 3]
    solid = np.asarray(img.convert('RGBA')).astype(float)[::BIG // size, ::BIG // size]
    weight = (solid[..., 3:] > 200).astype(float)
    colour, w = solid[..., :3] * weight, weight
    for radius in (1, 2, 4, 8, 16, 32):
        size = (radius * 2 + 1, radius * 2 + 1, 1)
        near = uniform_filter(w, size)
        colour = np.where(w > 0, colour, uniform_filter(colour * w, size) / np.maximum(near, 1e-4))
        w = (near > 0.01).astype(float)
    lin = np.clip(colour / 255, 0, 1) ** 2.2
    inside = alpha > 128
    lin *= 0.5 / max(lin[inside].mean(), 1e-3)
    return (np.clip(lin, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), alpha.astype(np.uint8)


# -- signs -----------------------------------------------------------------------------------------

SIGN_SIZE = (1024, 1536)
SIGN_RECTS = {}
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_NARROW = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'


def font(size, narrow=False):
    path = FONT_NARROW if narrow and os.path.exists(FONT_NARROW) else FONT
    return ImageFont.truetype(path, size)


def write(d, box, text, fill, narrow=False, margin=0.1):
    """The largest size at which `text` fits inside the box."""
    x0, y0, x1, y1 = box
    w, h = (x1 - x0) * (1 - margin), (y1 - y0) * (1 - margin)
    size = int(h)
    while size > 6:
        f = font(size, narrow)
        b = d.multiline_textbbox((0, 0), text, font=f, spacing=size * 0.15, align='center')
        if b[2] - b[0] <= w and b[3] - b[1] <= h:
            break
        size -= 1
    d.multiline_text(((x0 + x1) / 2 - (b[0] + b[2]) / 2, (y0 + y1) / 2 - (b[1] + b[3]) / 2), text, font=f, fill=fill,
                     spacing=size * 0.15, align='center')


STREET_NAMES = ['ul. Wrocławska', 'ul. Wojska Polskiego', 'ul. Kolejowa', 'ul. Fabryczna', 'ul. Kochanowskiego', 'ul. Odrzańska',
                'ul. św. Brata Alberta', 'pl. Jana Pawła II', 'ul. Morelowa', 'ul. Wiśniowa', 'ul. Gajowa', 'ul. Cicha',
                'ul. Spokojna', 'ul. Polna', 'ul. Wesoła', 'ul. Miła', 'ul. Radosna', 'ul. Słoneczna', 'ul. Reja', 'ul. Ogrodowa',
                'ul. Jabłoniowa', 'ul. Szkolna', 'ul. Poprzeczna', 'ul. Wiosenna', 'ul. Klonowa', 'ul. Dębowa', 'ul. Promienna',
                'ul. Poziomkowa', 'ul. Tęczowa', 'ul. Kwiatowa',
                'ul. Jelczańska', 'ul. Główna', 'ul. Truskawkowa', 'ul. Wspólna', 'ul. Wiejska', 'ul. Ciepła', 'ul. Sezamkowa',
                'ul. Orzechowa', 'ul. Cukierkowa', 'ul. Azaliowa']


def signs():
    img = Image.new('RGB', SIGN_SIZE, (200, 200, 200))
    d = ImageDraw.Draw(img)

    def area(name, x, y, w, h):
        SIGN_RECTS[name] = [x / SIGN_SIZE[0], y / SIGN_SIZE[1], (x + w) / SIGN_SIZE[0], (y + h) / SIGN_SIZE[1]]
        return x, y, x + w, y + h

    # Street plates: white on blue, as on the posts in the village.
    for i, name in enumerate(STREET_NAMES):
        b = area('street:' + name, (i % 4) * 256, (i // 4) * 48, 256, 48)
        d.rectangle(b, fill=(24, 62, 132))
        d.rectangle((b[0] + 3, b[1] + 3, b[2] - 4, b[3] - 4), outline=(245, 245, 245), width=2)
        write(d, (b[0] + 8, b[1] + 5, b[2] - 8, b[3] - 5), name, (250, 250, 250), True)
    y = 488

    def wide(name, x, w, h, back, text, colour, narrow=False, margin=0.15):
        b = area(name, x, y, w, h)
        d.rectangle(b, fill=back)
        write(d, b, text, colour, narrow, margin)
        return b

    wide('town_hall', 0, 384, 64, (52, 54, 58), 'URZĄD GMINY CZERNICA', (240, 240, 240), True)
    wide('station', 384, 256, 64, (24, 62, 132), 'Czernica Wrocławska', (250, 250, 250), True)
    wide('dino', 640, 192, 64, (176, 26, 32), 'MARKET', (255, 255, 255))
    wide('shop', 832, 192, 64, (32, 110, 60), 'SKLEP', (255, 255, 255))
    y += 68
    wide('town_name', 0, 256, 72, (240, 240, 238), 'CZERNICA', (20, 20, 20))
    wide('pharmacy', 256, 160, 72, (235, 245, 238), 'APTEKA', (20, 130, 60))
    wide('florist', 416, 160, 72, (120, 40, 90), 'KWIATY', (255, 240, 250))
    wide('workshop', 576, 224, 72, (208, 104, 24), 'NAPRAWA OPON', (255, 255, 255), True)
    wide('fire_station', 800, 224, 72, (170, 24, 24), 'OSP CZERNICA', (255, 255, 255), True)
    y += 76
    # Crossing (white person on blue square), drawn as simple shapes.
    b = area('crossing', 0, y, 128, 128)
    d.rectangle(b, fill=(18, 78, 160))
    d.polygon([(64, y + 14), (118, y + 112), (10, y + 112)], fill=(250, 250, 250))
    d.ellipse((57, y + 38, 71, y + 52), fill=(10, 10, 10))
    d.line([(64, y + 52), (62, y + 78)], fill=(10, 10, 10), width=9)
    d.line([(62, y + 78), (48, y + 100)], fill=(10, 10, 10), width=7)
    d.line([(62, y + 78), (78, y + 100)], fill=(10, 10, 10), width=7)
    d.line([(63, y + 58), (48, y + 74)], fill=(10, 10, 10), width=6)
    d.line([(63, y + 58), (80, y + 72)], fill=(10, 10, 10), width=6)
    b = area('bus', 128, y, 128, 128)
    d.rectangle(b, fill=(18, 78, 160))
    d.rectangle((152, y + 18, 232, y + 110), fill=(250, 250, 250))
    d.rectangle((162, y + 34, 222, y + 82), fill=(15, 15, 15))
    d.rectangle((168, y + 40, 216, y + 64), fill=(250, 250, 250))
    for cx in (174, 210):
        d.ellipse((cx - 8, y + 74, cx + 8, y + 90), fill=(15, 15, 15), outline=(250, 250, 250), width=3)
    b = area('limit50', 256, y, 128, 128)
    d.rectangle(b, fill=(250, 250, 250))
    d.ellipse((258, y + 2, 382, y + 126), fill=(200, 16, 26))
    d.ellipse((276, y + 20, 364, y + 108), fill=(250, 250, 250))
    write(d, (282, y + 34, 358, y + 94), '50', (12, 12, 12))
    b = area('clearance', 384, y, 128, 128)
    d.rectangle(b, fill=(250, 250, 250))
    d.ellipse((386, y + 2, 510, y + 126), fill=(200, 16, 26))
    d.ellipse((404, y + 20, 492, y + 108), fill=(250, 250, 250))
    write(d, (410, y + 40, 486, y + 88), '3,8 m', (12, 12, 12), True)
    d.polygon([(441, y + 24), (455, y + 24), (448, y + 36)], fill=(12, 12, 12))
    d.polygon([(441, y + 104), (455, y + 104), (448, y + 92)], fill=(12, 12, 12))
    b = area('timetable', 512, y, 96, 128)
    d.rectangle(b, fill=(245, 245, 240))
    d.rectangle((512, y, 608, y + 26), fill=(24, 62, 132))
    write(d, (514, y + 2, 606, y + 24), 'CZERNICA', (250, 250, 250), True)
    for k in range(9):
        d.line([(520, y + 36 + k * 10), (600, y + 36 + k * 10)], fill=(90, 90, 90), width=2)
    b = area('arms', 608, y, 112, 128)     # the coat of arms, reduced to its fields
    d.rectangle(b, fill=(60, 62, 66))
    d.polygon([(616, y + 8), (712, y + 8), (712, y + 76), (664, y + 122), (616, y + 76)], fill=(238, 238, 236))
    d.polygon([(622, y + 14), (664, y + 14), (664, y + 114), (622, y + 74)], fill=(196, 34, 40))
    d.polygon([(664, y + 14), (706, y + 14), (706, y + 74), (664, y + 114)], fill=(28, 84, 168))
    d.line([(636, y + 62), (692, y + 62)], fill=(240, 220, 90), width=8)
    b = area('notices', 720, y, 160, 128)
    d.rectangle(b, fill=(120, 84, 52))
    r = np.random.default_rng(3)
    for k in range(9):
        x0, y0 = 726 + (k % 3) * 51, y + 6 + (k // 3) * 40
        d.rectangle((x0, y0, x0 + 42, y0 + 34), fill=tuple(int(v) for v in r.choice([[250, 248, 240], [250, 236, 150], [190, 220, 245], [245, 200, 190]])))
        for j in range(4):
            d.line([(x0 + 5, y0 + 8 + j * 6), (x0 + 36 - (j == 3) * 14, y0 + 8 + j * 6)], fill=(110, 110, 110), width=1)
    b = area('level_crossing', 880, y, 144, 128)
    d.rectangle(b, fill=(250, 250, 250))
    for k in range(6):
        d.polygon([(880 + k * 48 - 40, y + 128), (880 + k * 48 - 16, y + 128), (880 + k * 48 + 24, y), (880 + k * 48, y)], fill=(200, 16, 26))
    y += 132
    # Shop windows, seen from the street: shelves and posters behind glass.
    b = area('shop_window', 0, y, 256, 160)
    d.rectangle(b, fill=(58, 66, 72))
    for k in range(3):
        d.rectangle((6, y + 38 + k * 38, 250, y + 42 + k * 38), fill=(150, 146, 138))
        for j in range(22):
            h = int(r.integers(14, 28))
            c = [int(v) for v in r.integers(60, 230, 3)]
            d.rectangle((10 + j * 11, y + 38 + k * 38 - h, 17 + j * 11, y + 38 + k * 38), fill=tuple(c))
    d.rectangle((168, y + 16, 236, y + 112), fill=(236, 208, 66))
    write(d, (170, y + 20, 234, y + 70), 'PROMO\nCJA', (190, 20, 26), True)
    b = area('info_board', 256, y, 192, 160)
    d.rectangle(b, fill=(238, 240, 232))
    d.rectangle((262, y + 6, 442, y + 34), fill=(60, 116, 70))
    write(d, (266, y + 8, 438, y + 32), 'GMINA CZERNICA', (250, 250, 250), True)
    d.polygon([(270, y + 60), (330, y + 44), (420, y + 58), (434, y + 120), (360, y + 146), (284, y + 130)], fill=(176, 206, 150))
    d.line([(268, y + 120), (330, y + 96), (380, y + 104), (436, y + 78)], fill=(80, 130, 190), width=7)
    d.line([(274, y + 74), (352, y + 90), (430, y + 66)], fill=(220, 90, 50), width=4)
    b = area('graffiti', 448, y, 256, 96)
    d.rectangle(b, fill=(176, 173, 166))
    for k, c in enumerate([(60, 110, 170), (200, 80, 60), (70, 140, 90)]):
        write(d, (456 + k * 80, y + 16, 532 + k * 80, y + 84), 'WKS'[k], c)
    b = area('town_jeszkowice', 704, y, 256, 72)
    d.rectangle(b, fill=(240, 240, 238))
    write(d, b, 'JESZKOWICE', (20, 20, 20), margin=0.15)
    garden_centre_signs(img, d, area, y + 168)
    return img


def outlined(img, box, text, fill, edge):
    """Bold lettering with a light rim, stretched to fill the box as on a printed banner."""
    f, rim = font(160, True), 13
    probe = ImageDraw.Draw(Image.new('L', (1, 1)))
    x0, y0, x1, y1 = probe.textbbox((0, 0), text, font=f, stroke_width=rim)
    word = Image.new('RGBA', (round(x1 - x0), round(y1 - y0)), (*edge, 0))
    ImageDraw.Draw(word).text((-x0, -y0), text, font=f, fill=(*fill, 255), stroke_width=rim, stroke_fill=(*edge, 255))
    word = word.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
    img.paste(word, box[:2], word)


def blossom(d, x, y, r, petals, colour, heart, turn=0.0):
    for k in range(petals):
        a = turn + k / petals * 2 * math.pi
        cx, cy = x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6
        d.ellipse((cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42), fill=colour)
    d.ellipse((x - r * 0.26, y - r * 0.26, x + r * 0.26, y + r * 0.26), fill=heart)


def gnome(d, x, y, h):
    """The garden gnome among vegetables that decorates the banners; (x, y) is its foot."""
    r = np.random.default_rng(6)
    for _ in range(26):
        px, py, s = x + r.uniform(-0.75, 0.95) * h, y - r.uniform(0.0, 0.42) * h, h * r.uniform(0.06, 0.13)
        d.ellipse((px - s, py - s * 0.6, px + s, py + s * 0.6), fill=[(74, 128, 52), (104, 152, 62), (52, 98, 44)][int(r.integers(3))])
    for px, s, c in ((-0.55, 0.13, (222, 96, 38)), (-0.34, 0.11, (206, 44, 40)), (0.36, 0.14, (226, 128, 42)), (0.6, 0.12, (196, 40, 44)), (0.8, 0.1, (232, 190, 62))):
        d.ellipse((x + (px - s) * h, y - 2 * s * h, x + (px + s) * h, y), fill=c)
    d.polygon([(x - 0.2 * h, y), (x + 0.2 * h, y), (x + 0.15 * h, y - 0.42 * h), (x - 0.15 * h, y - 0.42 * h)], fill=(58, 104, 160))
    d.ellipse((x - 0.13 * h, y - 0.66 * h, x + 0.13 * h, y - 0.4 * h), fill=(232, 188, 156))
    d.polygon([(x - 0.15 * h, y - 0.5 * h), (x + 0.15 * h, y - 0.5 * h), (x, y - 0.2 * h)], fill=(246, 246, 242))
    d.polygon([(x - 0.17 * h, y - 0.58 * h), (x + 0.17 * h, y - 0.58 * h), (x + 0.05 * h, y - 1.0 * h)], fill=(204, 38, 34))


def garden_centre_signs(img, d, area, y):
    """The banners and plates on the fence of the garden centre at Główna 2, sun-bleached as they are."""
    r = np.random.default_rng(22)
    green, white = (62, 152, 92), (250, 250, 244)

    def cloth(b, left, right):
        x0, y0, x1, y1 = b
        for x in range(x0, x1):
            t = (x - x0) / (x1 - x0)
            w = 0.5 + 0.5 * math.sin(t * 23) * math.sin(t * 7)
            d.line([(x, y0), (x, y1 - 1)], fill=tuple(int((left[k] * (1 - t) + right[k] * t) * (0.965 + 0.05 * w)) for k in range(3)))
        for x in range(x0 + 6, x1, 40):         # eyelets
            for ey in (y0 + 5, y1 - 6):
                d.ellipse((x - 2, ey - 2, x + 2, ey + 2), fill=(120, 120, 112))
    # West side, along Główna: the yellow one. South side, along Jelczańska: bleached to cream.
    for name, left, right, ink in (('banner_west', (250, 220, 128), (252, 230, 150), green), ('banner_south', (244, 238, 206), (238, 230, 190), (78, 166, 112))):
        b = area(name, 0, y, 1024, 108)
        cloth(b, left, right)
        gnome(d, 62, y + 98, 78)
        outlined(img, (140, y + 26, 1012, y + 98), 'CENTRUM OGRODNICZE  PAN KWIATEK', ink, white)
        blossom(d, 700, y + 17, 15, 6, (150, 186, 220), (242, 214, 96))
        y += 112
    b = area('banner_corner', 0, y, 480, 240)
    cloth(b, (246, 240, 200), (226, 236, 206))
    d.rectangle((0, y + 204, 479, y + 239), fill=(70, 160, 104))
    for k in range(60):
        px, py, s = r.uniform(4, 190), y + r.uniform(110, 204), r.uniform(5, 15)
        d.ellipse((px - s, py - s * 0.6, px + s, py + s * 0.6), fill=[(74, 132, 58), (110, 158, 72), (176, 60, 52), (226, 170, 66)][int(r.integers(4)) if k > 30 else int(r.integers(2))])
    for bx in (34, 92):         # a pair of rubber boots
        d.rounded_rectangle((bx, y + 86, bx + 38, y + 176), 8, fill=(66, 140, 92))
        d.rounded_rectangle((bx, y + 156, bx + 62, y + 190), 14, fill=(58, 126, 82))
        d.rectangle((bx - 2, y + 82, bx + 40, y + 94), fill=(214, 226, 206))
    outlined(img, (20, y + 14, 468, y + 80), 'CENTRUM OGRODNICZE', green, white)
    outlined(img, (206, y + 112, 468, y + 188), 'PAN KWIATEK', green, white)
    blossom(d, 330, y + 98, 14, 6, (150, 186, 220), (242, 214, 96))
    b = area('banner_flowers', 484, y, 384, 240)
    d.rectangle(b, fill=(244, 243, 238))
    for k in range(170):
        a, q = r.uniform(0, 6.283), math.sqrt(r.random())
        px, py, s = 676 + math.cos(a) * q * 158, y + 112 + math.sin(a) * q * 88, r.uniform(9, 16)
        if k < 60:
            d.ellipse((px - s, py - s * 0.6, px + s, py + s * 0.6), fill=(94, 136, 70))
        else:
            blossom(d, px, py, s, 5, [(232, 128, 158), (240, 176, 190), (214, 84, 124), (248, 222, 226)][int(r.integers(4))], (250, 236, 200), r.uniform(0, 1))
    write(d, (500, y + 206, 640, y + 234), 'VISTA', (120, 96, 110), True)
    b = area('no_parking', 872, y, 72, 72)
    d.rectangle(b, fill=(244, 244, 242))
    d.ellipse((882, y + 6, 918, y + 42), fill=(196, 28, 36))
    d.ellipse((887, y + 11, 913, y + 37), fill=(36, 84, 160))
    d.line([(888, y + 12), (912, y + 36)], fill=(196, 28, 36), width=5)
    write(d, (876, y + 46, 940, y + 58), 'ZAKAZ', (30, 30, 30), True)
    write(d, (876, y + 58, 940, y + 70), 'PARKOWANIA', (30, 30, 30), True)
    b = area('welcome', 948, y, 72, 72)
    d.rectangle(b, fill=(246, 244, 226))
    write(d, (951, y + 6, 1017, y + 26), 'ZAPRASZAMY', (40, 110, 60), True)
    blossom(d, 984, y + 48, 17, 6, (226, 120, 150), (242, 214, 96))
    b = area('red_notice', 872, y + 76, 72, 48)          # too small to read from the street
    d.rectangle(b, fill=(208, 48, 44))
    for k, w in enumerate((44, 56, 50, 36)):
        d.line([(908 - w / 2, y + 84 + k * 10), (908 + w / 2, y + 84 + k * 10)], fill=(250, 244, 240), width=4)
    # Pedestrian crossing: white triangle with a walking figure on a blue plate.
    b = area('crossing_plain', 880, y + 178, 120, 150)
    d.rounded_rectangle(b, 8, fill=(236, 240, 242))
    d.rounded_rectangle((b[0] + 5, b[1] + 5, b[2] - 6, b[3] - 6), 6, fill=(40, 122, 196))
    d.polygon([(940, y + 192), (992, y + 304), (888, y + 304)], fill=(250, 250, 250))
    for shape in ([(938, y + 226), (950, y + 228), (952, y + 264), (934, y + 264)], [(936, y + 262), (944, y + 262), (928, y + 298), (918, y + 298)],
                  [(942, y + 262), (951, y + 262), (960, y + 296), (950, y + 298)], [(950, y + 232), (964, y + 256), (960, y + 259), (947, y + 240)],
                  [(938, y + 232), (924, y + 254), (928, y + 257), (942, y + 238)]):
        d.polygon(shape, fill=(14, 14, 16))
    d.ellipse((938, y + 212, 951, y + 225), fill=(14, 14, 16))
    b = area('heather_offer', 948, y + 76, 72, 96)
    d.rectangle(b, fill=(250, 250, 246))
    d.rectangle((948, y + 76, 1019, y + 94), fill=(70, 150, 84))
    write(d, (950, y + 78, 1018, y + 92), 'WRZOSY', (255, 255, 255), True)
    for k in range(60):
        px, py = 952 + r.uniform(0, 60), y + 100 + r.uniform(0, 62)
        d.ellipse((px, py, px + 5, py + 8), fill=[(170, 70, 130), (214, 130, 176), (96, 138, 76)][int(r.integers(3))])


def sky(width=2048, height=512, haze=(0xBC, 0xD9, 0xEA)):
    """The sky above the horizon, unrolled: fair-weather clouds on blue, fading into haze below.

    The bottom row is the horizon and has the colour of the game's fog, so distant houses melt into it."""
    r = np.random.default_rng(21)
    el = (1 - (np.arange(height) + 0.5) / height)[:, None] * math.pi / 2
    az = (np.arange(width) / width * 2 * math.pi)[None, :]
    far = 1 / np.maximum(np.tan(el), 0.04)
    px, pz = np.cos(az) * far, np.sin(az) * far

    def fbm(x, z, octaves, seed_shift=0.0):
        total, amp = np.zeros(np.broadcast(x, z).shape), 0.5
        for o in range(octaves):
            grid = grids[o]
            f = 2.03 ** o
            total += amp * map_coordinates(grid, [((z * f + 40 + seed_shift) % 128).ravel(), ((x * f + 40) % 128).ravel()], order=1, mode='grid-wrap').reshape(total.shape)
            amp *= 0.52
        return total
    grids = [r.random((128, 128)) for _ in range(6)]
    broad = fbm(px * 0.35, pz * 0.35, 2, 9.0)
    shape = fbm(px * 1.15, pz * 1.15, 6)
    density = np.clip((shape + (broad - 0.38) * 0.75 - 0.52) / 0.20, 0, 1)
    density = density * np.clip((np.degrees(el) - 2.5) / 6, 0, 1)      # too far away to tell one from the next
    # Lit from the south-east, where the game's sun stands: thinner towards the light is brighter.
    lit = fbm(px * 1.15 + 0.10, pz * 1.15 + 0.08, 6)
    glow = np.clip(0.5 + (shape - lit) * 4.0, 0, 1)
    cloud = np.stack([186 + 66 * glow, 196 + 57 * glow, 210 + 43 * glow], 2)
    t = np.clip(el / (math.pi / 2), 0, 1)[..., None]
    blue = np.array([0x9F, 0xCB, 0xEC]) * (1 - t ** 0.55) + np.array([0x3F, 0x82, 0xC8]) * t ** 0.55
    img = blue * (1 - density[..., None] * 0.94) + cloud * density[..., None] * 0.94
    near = np.exp(-np.degrees(el) / 5.5)[..., None]
    img = img * (1 - near) + np.array(haze) * near
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


SIGNS = signs()      # drawn once on import, which also fills in SIGN_RECTS


def main():
    os.makedirs(OUT, exist_ok=True)
    drawn = surfaces()
    strip = np.concatenate([neutral(np.asarray(drawn[name], float)) for name in SURFACES], 0)
    Image.fromarray(strip).save(os.path.join(OUT, 'surfaces.webp'), quality=86, method=4)
    drawn = cutouts()
    rows = []
    for name in CUTOUTS:
        rgb, alpha = settle(drawn[name])
        rows.append(np.concatenate([rgb, np.repeat(alpha[..., None], 3, 2)], 1))
    Image.fromarray(np.concatenate(rows, 0)).save(os.path.join(OUT, 'cutouts.webp'), quality=88, method=4)
    SIGNS.save(os.path.join(OUT, 'signs.webp'), quality=88, method=4)
    sky().save(os.path.join(OUT, 'sky.webp'), quality=84, method=4)


if __name__ == '__main__':
    main()
