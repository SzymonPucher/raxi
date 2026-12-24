"""Draws the textures of the modelled Mikołów streets.

    python blender/mikolow_streets/pictures.py

Two sheets of square pictures come out, read from left to right and from top to bottom. The game turns each
sheet into a texture array, so walls, roofs, windows and pavings of a whole street are drawn in one go.

surfaces.webp   filled pictures. The first ones repeat and are neutral: they average to mid grey and take
                the colour of the wall or roof they cover. Windows, doors and signs are shown once, as drawn.
cutouts.webp    fences, railings and leaves, each followed by its mask.

The repeating ones share their drawing code with the Czernica map.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, '..', 'czernica'))
import textures as village  # noqa: E402  (blender/czernica/textures.py)

OUT = os.path.join(HERE, '..', '..', 'src', 'assets', 'mikolow')
SIZE = 256
BIG = 1024

# name: metres covered by one repeat, or 0 for a picture that is shown once. The order is the layer number.
SURFACES = {
    'Plain': 1.0, 'Plaster': 3.0, 'Pebble': 1.6, 'Brick': 1.5, 'RoofTile': 1.8, 'RoofSheet': 2.1, 'Felt': 4.0,
    'Corrugated': 1.2, 'Concrete': 3.0, 'Boards': 1.4, 'Slats': 1.0, 'Pavers': 1.6, 'Setts': 1.6, 'GridPavers': 1.6,
    'Slabs': 2.0, 'Asphalt': 6.0, 'Gravel': 3.0, 'Grass': 3.2, 'DryGrass': 3.0, 'Litter': 2.6, 'Soil': 4.0, 'Foliage': 1.8,
    'Bark': 1.2, 'SplitStone': 2.0, 'Panel': 2.0, 'Guardrail': 4.0, 'Cushions': 2.5, 'Ribs': 1.0, 'Solar': 2.0, 'Fields': 5.0,
    'WinW2': 0, 'WinW2b': 0, 'WinW1': 0, 'WinW3': 0, 'WinWd': 0, 'WinB2': 0, 'WinB2b': 0, 'WinB1': 0, 'WinB3': 0,
    'WinBd': 0, 'WinA2': 0, 'WinA3': 0, 'WinAd': 0, 'WinT': 0, 'WinTb': 0, 'Shop': 0, 'ShopDoor': 0, 'Strip': 0,
    'DoorWood': 0, 'DoorWhite': 0, 'DoorDark': 0, 'DoorBlock': 0, 'Garage': 0, 'GarageBoards': 0, 'Steel': 0,
    'SignWest': 0, 'SignEast': 0, 'SignTown': 0, 'SignLanes': 0, 'SignTrade': 0, 'SignSmall': 0, 'Poster': 0, 'PosterB': 0,
    'Letters': 0, 'LettersB': 0, 'Pylon': 0, 'LettersC': 0, 'Tower': 0,
    'Departures': 0, 'Timetable': 0, 'CityLight': 0, 'GableMural': 0, 'Wheel': 0,
}
# name: metres covered by one repeat sideways.
CUTOUTS = {
    'Pickets': 1.0, 'PicketsArch': 2.4, 'Bars': 1.0, 'BarsSpear': 1.2, 'BarsOrnate': 2.4, 'Slatted': 1.0, 'Mesh': 1.0,
    'Diamond': 0.6, 'Openwork': 1.2, 'Lattice': 1.0, 'Railing': 1.2, 'RailingOrnate': 1.2, 'Tubes': 1.5, 'Truss': 1.6,
    'Screen': 1.667, 'Hoops': 2.0, 'BentBars': 0.54,
    'Thicket': 1.0, 'Creeper': 4.0, 'Corn': 1.5, 'Graffiti': 4.0,
    'OakLeaves': 1.0, 'BirchLeaves': 1.0, 'WillowLeaves': 1.0, 'FruitLeaves': 1.0, 'Thuja': 1.0, 'Skirt': 1.0,
    'PineTuft': 1.0, 'GrassTuft': 1.0, 'Blossoms': 1.0, 'VineLeaves': 1.0, 'Spray': 1.0, 'Strands': 1.2,
    'Fringes': 1.2, 'ShrubLeaves': 1.0, 'VineGreen': 1.0,
}
# Shop signs, one below the other in their picture: word, background and letters.
WORDS = {
    'Letters': (('APTEKA', (232, 233, 231), (200, 30, 34)), ('KWIATY', (226, 232, 214), (42, 110, 52)), ('SKLEP', (236, 226, 200), (150, 40, 30)), ('WARSZTAT', (214, 218, 220), (30, 50, 90))),
    'LettersB': (('BARBER', (34, 36, 40), (244, 244, 240)), ('FRYZJER', (52, 60, 72), (240, 236, 224)), ('MARKET', (24, 60, 110), (246, 246, 244)), ('APARATY SŁUCHOWE', (188, 36, 40), (250, 250, 248))),
    'LettersC': (('USŁUGI POGRZEBOWE', (240, 204, 40), (30, 30, 30)), ('HURTOWNIA', (236, 238, 238), (176, 32, 36)), ('PALIWA', (22, 110, 66), (250, 240, 120)), ('BUDOWA', (238, 180, 40), (40, 40, 44))),
}
# Car paint and car windows. They have no picture: the game draws plain colour that mirrors the sky.
GLOSSY = {'Paint': 250, 'Pane': 251}
LAYER = {**{name: i for i, name in enumerate(SURFACES)}, **GLOSSY}
# Surfaces to drive or walk on. On the others, such as grass and soil, the taxi is slower.
PAVINGS = ('Concrete', 'Pavers', 'Setts', 'GridPavers', 'Slabs', 'Asphalt', 'Gravel', 'Fields')
CUTOUT_LAYER = {name: i for i, name in enumerate(CUTOUTS)}
FENCES = 17          # the first cut-outs are fences and rails, which the game thins out differently from leaves
SINGLE_LEAVES = 21   # from here on they are twigs around a crown, which the game hides when it sees them edge on

rng = np.random.default_rng(43190)
yy, xx = np.mgrid[0:SIZE, 0:SIZE] / SIZE


# -- repeating surfaces ----------------------------------------------------------------------------

def surfaces():
    drawn = village.surfaces()
    s = {name: drawn[name] for name in ('Plain', 'Plaster', 'Brick', 'RoofTile', 'RoofSheet', 'Felt', 'Corrugated', 'Concrete',
                                        'Boards', 'Pavers', 'Setts', 'GridPavers', 'Slabs', 'Asphalt', 'Gravel', 'Grass',
                                        'Soil', 'Foliage', 'Bark', 'SplitStone')}
    noise, grain, tint = village.noise, village.grain, village.tint
    # Pebble-dash: small light and dark stones pressed into the plaster.
    s['Pebble'] = tint(village.stones(3600, 31, 0.5, 0.75)[..., 0] * 0.55 + 0.5 + noise(0.2) * 0.07 + grain(0.1), noise(0.02) * 0.12)
    fy = (yy * 8) % 1
    board = 1 + (rng.random(8)[np.floor(yy * 8).astype(int)] - 0.5) * 0.14
    s['Slats'] = board * np.where(fy < 0.09, 0.42, np.where(fy < 0.15, 1.12, 1)) + noise(0.02, (0.05, 1)) * 0.07
    s['DryGrass'] = tint(1 + noise(0.014, (1, 0.3)) * 0.42 + noise(0.008, (0.5, 1)) * 0.2 + noise(0.16) * 0.16 + grain(0.08), noise(0.1) * 0.24)
    leaf = village.stones(2000, 37, 0.35, 1.0, 0.7)
    s['Litter'] = leaf * (0.8 + 0.2 * noise(0.2)[..., None]) + grain(0.06)[..., None]
    # Concrete fence: five cast boards with a rough relief between the posts.
    fy = (yy * 5) % 1
    s['Panel'] = np.where(fy < 0.05, 0.55, np.where(fy < 0.1, 1.15, 1)) * (1 + noise(0.05, (0.35, 1)) * 0.24 + noise(0.2) * 0.08) + grain(0.04)
    # W-beam seen from the front: two rounded waves with a groove between them, lit from above.
    wave = np.interp(yy, [0, 0.04, 0.16, 0.30, 0.42, 0.5, 0.58, 0.70, 0.84, 0.96, 1],
                     [0.75, 1.3, 1.22, 0.92, 0.58, 0.45, 1.15, 1.25, 0.92, 0.6, 0.45])
    bolt = (np.abs(xx - 0.03) < 0.006) & (np.abs((yy * 4) % 1 - 0.5) < 0.12)
    s['Guardrail'] = np.where(bolt | (np.abs(xx - 0.06) < 0.003), 0.55, wave) + noise(0.2, (0.2, 1)) * 0.06 + grain(0.02)
    # Noise barrier from its foot to its top: dark mats behind a wire grid, with a pale rail halfway up.
    fx, fy = (xx * 11) % 1, (yy * 14) % 1
    mat = 0.62 + 0.3 * np.sin(np.pi * fx) ** 0.7 * np.sin(np.pi * fy) ** 0.4 + noise(0.05) * 0.16 + noise(0.3) * 0.1
    grid = (np.abs(fx - 0.5) > 0.44) | (np.abs(fy - 0.5) > 0.46)
    s['Cushions'] = np.where(np.abs(yy - 0.47) < 0.013, 2.6, np.where(np.abs(yy - 0.49) < 0.01, 0.35, np.where(grid, 1.1, mat))) + grain(0.04)
    fy = (yy * 6) % 1
    s['Ribs'] = np.interp(fy, [0, 0.08, 0.45, 0.55, 0.9, 1], [0.5, 1.2, 1.12, 0.8, 0.78, 0.5]) + noise(0.3) * 0.05
    # Two solar panels side by side: dark cells between fine lines, each panel in a bright frame.
    fx, fy = (xx * 2) % 1, yy
    cell = np.where((np.abs((fx * 6) % 1 - 0.5) > 0.46) | (np.abs((fy * 10) % 1 - 0.5) > 0.46), 1.25, 0.82)
    s['Solar'] = np.where((np.abs(fx - 0.5) > 0.472) | (np.abs(fy - 0.5) > 0.485), 3.4, cell * (1 + 0.25 * (fx - fy))) + grain(0.02)
    # One field of the promenade around the bus station: pale paving stones in a frame of darker ones. It runs from left to right.
    stone = np.where((np.abs((xx * 25 + np.floor(yy * 14) * 0.5) % 1 - 0.5) > 0.45) | (np.abs((yy * 14) % 1 - 0.5) > 0.44), 0.86, 1.04) + noise(0.12) * 0.05 + grain(0.03)
    s['Fields'] = np.where((np.abs(xx - 0.5) > 0.465) | (np.abs(yy - 0.5) > 0.42), 0.42, 1.0) * stone
    return s


# -- windows and doors -----------------------------------------------------------------------------

WHITE, BROWN, DARK = (238, 239, 236), (104, 66, 42), (66, 70, 75)


def vertical(top, bottom, w, h, power=1.0):
    t = (np.linspace(0, 1, h) ** power)[:, None, None]
    return np.broadcast_to(np.array(top) * (1 - t) + np.array(bottom) * t, (h, w, 3)).copy()


def pane(w, h, r, curtain):
    """Glass by day: the sky mirrored at the top, a dark room below, and whatever hangs behind it."""
    img = vertical((132, 156, 176), (50, 58, 64), w, h, 0.8)
    x = np.linspace(0, 1, w)[None, :, None]
    y = np.linspace(0, 1, h)[:, None, None]
    folds = 0.5 + 0.5 * np.sin(x * r.uniform(34, 48) + np.sin(y * 5) * 0.5)
    cloth = np.array([226, 226, 220]) * (0.80 + 0.2 * folds)
    if curtain == 'net':
        veil = np.full_like(y, 0.72)
    elif curtain == 'half':
        veil = np.clip((0.62 - y) / 0.03, 0, 1) * 0.74
    elif curtain == 'sides':
        veil = np.clip((0.30 - np.minimum(x, 1 - x) * (1.5 - 0.5 * y)) / 0.05, 0, 1) * 0.78
    elif curtain == 'blind':
        slats = 0.86 + 0.14 * np.sin(y * h / 5.0)
        img = np.where(y < r.uniform(0.3, 0.6), np.array([205, 200, 188]) * slats, img)
        veil = 0.0
    else:
        veil = 0.0
    img = img * (1 - veil) + cloth * veil
    # A bright streak of mirrored sky across the pane.
    streak = np.clip(1 - np.abs(x + y * 0.7 - r.uniform(0.5, 1.2)) / 0.16, 0, 1) * 0.16
    return img * (1 - streak) + np.array([190, 208, 222]) * streak


def window(width, height, frame, lights, seed, curtains=('net', 'sides', 'half'), sill=0.0, reveal=0.07):
    """A window of `width` x `height` metres. `lights` are its panes as (x0, y0, x1, y1) in metres from the top left."""
    r = np.random.default_rng(seed)
    kx, ky = BIG / width, BIG / height
    img = np.empty((BIG, BIG, 3))
    img[:] = frame
    img *= 0.94 + 0.06 * np.linspace(1, 0, BIG)[:, None, None]
    out = Image.fromarray(img.astype(np.uint8))
    d = ImageDraw.Draw(out)
    dark = tuple(int(c * 0.62) for c in frame)
    light = tuple(min(255, int(c * 1.07)) for c in frame)
    for k, (x0, y0, x1, y1) in enumerate(lights):
        # The sash stands a little proud of the frame: a dark joint around it, then its own bars.
        d.rectangle((x0 * kx, y0 * ky, x1 * kx, y1 * ky), fill=dark)
        g = 0.012
        d.rectangle(((x0 + g) * kx, (y0 + g) * ky, (x1 - g) * kx, (y1 - g) * ky), fill=light)
        b = 0.058
        px0, py0, px1, py1 = round((x0 + b) * kx), round((y0 + b) * ky), round((x1 - b) * kx), round((y1 - b) * ky)
        glass = pane(px1 - px0, py1 - py0, r, curtains[k % len(curtains)])
        shadow = np.clip(1 - np.linspace(0, y1 - y0, py1 - py0) / 0.10, 0, 1)[:, None, None] * 0.45
        out.paste(Image.fromarray(np.clip(glass * (1 - shadow), 0, 255).astype(np.uint8)), (px0, py0))
        d.rectangle((px0, py0, px1, py1), outline=dark, width=max(2, int(0.008 * kx)))
    # The wall throws its shadow on the top and on one side of the recess.
    a = np.asarray(out).astype(float)
    fall = np.maximum(np.clip(1 - np.arange(BIG) / (reveal * 1.5 * ky), 0, 1)[:, None] * 0.55, np.clip(1 - np.arange(BIG) / (reveal * 0.8 * kx), 0, 1)[None, :] * 0.4)
    return a * (1 - fall[..., None])


def rows_of(n, width, height, edge=0.05):
    step = (width - 2 * edge) / n
    return [(edge + k * step, edge, edge + (k + 1) * step, height - edge) for k in range(n)]


def door(width, height, colour, style, seed=0):
    r = np.random.default_rng(seed)
    kx, ky = BIG / width, BIG / height
    grainy = 1 + (village.noise(0.05, (1, 0.05))[np.ix_(np.arange(BIG) * SIZE // BIG, np.arange(BIG) * SIZE // BIG)] * 0.07)[..., None]
    img = Image.fromarray(np.clip(np.array(colour) * np.ones((BIG, BIG, 3)) * grainy, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    dark, light = tuple(int(c * 0.6) for c in colour), tuple(min(255, int(c * 1.22 + 8)) for c in colour)

    def rect(x0, y0, x1, y1, fill, outline=None, w=0.012):
        d.rectangle((x0 * kx, y0 * ky, x1 * kx, y1 * ky), fill=fill, outline=outline, width=max(2, int(w * kx)))

    def glass(x0, y0, x1, y1, curtain='none'):
        a = (round(x0 * kx), round(y0 * ky), round(x1 * kx), round(y1 * ky))
        img.paste(Image.fromarray(pane(a[2] - a[0], a[3] - a[1], r, curtain).astype(np.uint8)), a[:2])
        d.rectangle(a, outline=dark, width=6)

    rect(0, 0, width, height, None, dark, 0.03)
    if style == 'panels':
        for y0, y1 in ((0.95, 1.35), (1.45, 1.95)):
            for x0, x1 in ((0.14, width / 2 - 0.04), (width / 2 + 0.04, width - 0.14)):
                rect(x0, y0, x1, y1, None, dark)
                d.line((x0 * kx + 8, y1 * ky - 8, x1 * kx - 8, y1 * ky - 8), fill=light, width=6)
        glass(0.2, 0.2, width - 0.2, 0.82, 'net')
    elif style == 'modern':
        for k in range(1, 7):
            d.line((0, k * BIG / 7, BIG, k * BIG / 7), fill=dark, width=8)
        glass(width * 0.62, 0.18, width * 0.80, height - 0.22)
    elif style == 'block':
        for x0, x1 in ((0.06, width / 2 - 0.02), (width / 2 + 0.02, width - 0.06)):
            rect(x0, 0.06, x1, height - 0.02, light, dark)
            glass(x0 + 0.08, 0.16, x1 - 0.08, height - 0.3)
    elif style == 'steel':
        d.line((BIG / 2, 0, BIG / 2, BIG), fill=dark, width=14)
        for k in range(14):
            for x in (0.16, 0.62):
                y = 0.10 + k * 0.012
                d.line((x * BIG, y * BIG, (x + 0.22) * BIG, y * BIG), fill=dark, width=4)
    if style != 'steel':
        d.rectangle(((width - 0.13) * kx, 1.05 * ky, (width - 0.08) * kx, 1.2 * ky), fill=(196, 190, 176))
    shadow = np.clip(1 - np.arange(BIG) / (0.16 * ky), 0, 1)[:, None, None] * 0.5
    return np.asarray(img).astype(float) * (1 - shadow)


def garage(boards):
    """Garage doors in neutral grey, so that a house can give them its colour."""
    img = np.full((BIG, BIG), 186.0)
    y, x = np.mgrid[0:BIG, 0:BIG] / BIG
    if boards:
        fx = (x * 16) % 1
        img *= np.where(fx < 0.1, 0.6, np.where(fx < 0.2, 1.1, 1))
        img *= np.where(np.abs(x - 0.5) < 0.006, 0.35, 1)
        img *= np.where((y > 0.12) & (y < 0.16) | (y > 0.84) & (y < 0.88), 1.12, 1)
    else:
        fy = (y * 5) % 1
        img *= np.where(fy < 0.025, 0.5, np.where(fy < 0.05, 1.12, 1)) * np.where(np.abs((fy - 0.5)) < 0.012, 0.85, 1)
    img *= 1 - np.clip(1 - y / 0.10, 0, 1) * 0.5
    img *= np.where((x < 0.012) | (x > 0.988), 0.5, 1)
    return np.repeat(img[..., None], 3, 2)


def shop(is_door):
    r = np.random.default_rng(77)
    img = Image.new('RGB', (BIG, BIG), (58, 60, 64))
    d = ImageDraw.Draw(img)
    room = pane(BIG - 100, BIG - 190, r, 'none') * 0.75 + np.array([92, 86, 74]) * 0.4
    img.paste(Image.fromarray(np.clip(room, 0, 255).astype(np.uint8)), (50, 60))
    for k in range(26 if not is_door else 5):
        x, w, h = r.integers(70, BIG - 160), r.integers(30, 90), r.integers(60, 220)
        base = BIG - 150 - (r.integers(0, 2) * 260)
        d.rectangle((x, base - h, x + w, base), fill=tuple(int(c) for c in r.integers(90, 210, 3)))
    d.rectangle((50, BIG - 150, BIG - 50, BIG - 134), fill=(120, 116, 108))
    for x in ([BIG // 2] if not is_door else [120, BIG - 120]):
        d.rectangle((x - 12, 50, x + 12, BIG - 60), fill=(58, 60, 64))
    if is_door:
        d.rectangle((BIG - 190, 480, BIG - 170, 640), fill=(210, 210, 205))
    return np.asarray(img).astype(float)


def strip_window():
    """A band of windows as halls and workshops have it."""
    out = Image.new('RGB', (BIG, BIG), (196, 199, 198))
    r = np.random.default_rng(5)
    for k in range(4):
        for j in range(2):
            x0, y0 = 22 + k * 251, 30 + j * 488
            out.paste(Image.fromarray(pane(228, 460, r, 'none').astype(np.uint8)), (x0, y0))
    return np.asarray(out).astype(float)


# -- signs -----------------------------------------------------------------------------------------

GREEN, BLUE, PAPER = (0, 105, 62), (20, 72, 150), (244, 244, 240)


def board(width, height, colour, edge=PAPER):
    """A sign board of `width` x `height` metres, stretched to the square picture."""
    img = Image.new('RGB', (BIG, round(BIG * height / width)), colour)
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.rounded_rectangle((8, 8, w - 9, h - 9), 22, outline=edge, width=9)
    return img, d, w, h


def arrow(d, x, y, s, turn, colour=PAPER):
    a = math.radians(turn)

    def p(u, v):
        return x + (u * math.cos(a) - v * math.sin(a)) * s, y + (u * math.sin(a) + v * math.cos(a)) * s
    d.polygon([p(0, -1), p(0.62, -0.28), p(0.2, -0.28), p(0.2, 1), p(-0.2, 1), p(-0.2, -0.28), p(-0.62, -0.28)], fill=colour)


def number(d, x0, y0, x1, y1, text):
    """Road number on its red plate."""
    d.rectangle((x0, y0, x1, y1), fill=(196, 30, 38), outline=PAPER, width=5)
    village.write(d, (x0, y0, x1, y1), text, PAPER, margin=0.22)


def signs():
    s = {}
    write = village.write

    img, d, w, h = board(6.0, 3.0, GREEN)
    write(d, (60, 40, w * 0.62, h * 0.34), 'Gliwice', PAPER)
    write(d, (60, h * 0.36, w * 0.62, h * 0.66), 'Opole', PAPER)
    number(d, 60, h * 0.72, 210, h * 0.92, '44')
    number(d, 240, h * 0.72, 390, h * 0.92, '81')
    arrow(d, w * 0.80, h * 0.5, 170, 0)
    s['SignWest'] = img

    img, d, w, h = board(6.0, 3.0, GREEN)
    write(d, (60, 40, w * 0.62, h * 0.34), 'Tychy', PAPER)
    write(d, (60, h * 0.36, w * 0.62, h * 0.66), 'Katowice', PAPER)
    number(d, 60, h * 0.72, 210, h * 0.92, '44')
    number(d, 240, h * 0.72, 390, h * 0.92, '81')
    arrow(d, w * 0.80, h * 0.5, 170, 0)
    s['SignEast'] = img

    img, d, w, h = board(6.0, 3.0, GREEN)
    write(d, (60, 40, w * 0.70, h * 0.34), 'Pszczyna', PAPER)
    write(d, (60, h * 0.36, w * 0.70, h * 0.66), 'Kobiór', PAPER)
    d.rectangle((60, h * 0.72, 260, h * 0.92), fill=(246, 206, 40))
    write(d, (60, h * 0.72, 260, h * 0.92), '928', (20, 20, 20), margin=0.25)
    arrow(d, w * 0.84, h * 0.46, 150, 40)
    s['SignTown'] = img

    img, d, w, h = board(3.0, 2.0, BLUE)
    for k in range(3):
        x = w * (0.2 + 0.3 * k)
        arrow(d, x, h * 0.42, 170, 0 if k < 2 else 50)
        if k:
            for j in range(5):
                d.rectangle((x - w * 0.15 - 5, h * (0.1 + j * 0.17), x - w * 0.15 + 5, h * (0.1 + j * 0.17) + 50), fill=PAPER)
    s['SignLanes'] = img

    img, d, w, h = board(6.0, 2.0, PAPER, (30, 30, 30))
    write(d, (50, 30, w * 0.74, h * 0.52), 'Centrum', (20, 20, 20))
    write(d, (50, h * 0.48, w * 0.74, h - 30), 'Handlowe', (20, 20, 20))
    arrow(d, w * 0.86, h * 0.5, 110, 45, (20, 20, 20))
    s['SignTrade'] = img

    img, d, w, h = board(2.4, 1.6, GREEN)
    write(d, (40, 40, w - 40, h * 0.5), 'Mikołów', PAPER)
    write(d, (40, h * 0.5, w - 40, h - 40), 'Centrum', PAPER)
    s['SignSmall'] = img

    for name, ground, ink, lines in (('Poster', (232, 184, 32), (30, 28, 24), ('OKNA', 'DRZWI', 'BRAMY')),
                                     ('PosterB', (180, 34, 40), (250, 248, 240), ('MEBLE', 'NA WYMIAR'))):
        img = Image.new('RGB', (BIG, BIG // 2), ground)
        d = ImageDraw.Draw(img)
        for k, line in enumerate(lines):
            write(d, (40, 24 + k * (464 / len(lines)), BIG * 0.62, 24 + (k + 1) * (464 / len(lines))), line, ink)
        d.rectangle((BIG * 0.66, 60, BIG - 50, 452), fill=tuple(min(255, c + 60) for c in ground), outline=ink, width=8)
        d.line((BIG * 0.82, 60, BIG * 0.82, 452), fill=ink, width=8)
        d.line((BIG * 0.66, 256, BIG - 50, 256), fill=ink, width=8)
        s[name] = img

    for name, words in WORDS.items():
        img = Image.new('RGB', (BIG, BIG))
        d = ImageDraw.Draw(img)
        for k, (word, ground, ink) in enumerate(words):
            y = k * BIG // len(words)
            d.rectangle((0, y, BIG, y + BIG // len(words)), fill=ground)
            write(d, (40, y + 20, BIG - 40, y + BIG // len(words) - 20), word, ink)
        s[name] = img

    img = Image.new('RGB', (BIG // 4, BIG), (238, 240, 238))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, BIG // 4, 210), fill=(0, 112, 62))
    d.ellipse((74, 50, 182, 158), fill=(250, 214, 40))
    for k, (kind, price) in enumerate((('95', '5,89'), ('98', '6,59'), ('ON', '6,09'), ('LPG', '2,79'))):
        y = 240 + k * 190
        write(d, (16, y, 100, y + 80), kind, (20, 20, 20))
        d.rectangle((16, y + 84, 240, y + 168), fill=(26, 26, 28))
        write(d, (16, y + 84, 240, y + 168), price, (255, 196, 40))
    s['Pylon'] = img

    img = Image.new('RGB', (BIG // 4, BIG), (50, 40, 36))          # the tall sign of the hotel in ul. Jasna
    d = ImageDraw.Draw(img)
    for k, letter in enumerate('HOTEL'):
        for ink, by in (((226, 236, 226), 3), ((36, 146, 88), 0)):
            for u, v in ((-by, -by), (by, by), (-by, by), (by, -by)):
                write(d, (54 + u, 50 + k * 150 + v, BIG // 4 - 54 + u, 170 + k * 150 + v), letter, ink)
    s['Tower'] = img
    return {name: np.asarray(im.resize((BIG, BIG), Image.LANCZOS)).astype(float) for name, im in s.items()}


def wheel():
    """An alloy wheel with its tyre, seen from the side. The tyre reaches the edges of the picture."""
    img = Image.new('RGB', (BIG, BIG), (30, 31, 33))
    d = ImageDraw.Draw(img)

    def disc(radius, fill, x=0.5, y=0.5):
        d.ellipse([(x - radius) * BIG, (y - radius) * BIG, (x + radius) * BIG, (y + radius) * BIG], fill=fill)

    for radius, grey in ((0.47, 38), (0.42, 30), (0.365, 120), (0.355, 196), (0.33, 150), (0.318, 24)):
        disc(radius, (grey, grey + 2, grey + 5))
    disc(0.19, (72, 74, 78))          # the brake
    disc(0.12, (40, 41, 44))
    for k in range(5):
        a = math.radians(k * 72 - 90)
        ux, uy = math.cos(a), math.sin(a)
        for s in (-1, 1):          # two blades, which spread towards the rim
            for grow, fill in ((0.007, (104, 108, 112)), (0.0, (204, 208, 211))):
                blade = [(0.05, 0.012 - grow), (0.05, 0.05 + grow), (0.325, 0.098 + grow), (0.325, 0.052 - grow)]
                d.polygon([((0.5 + r * ux - s * o * uy) * BIG, (0.5 + r * uy + s * o * ux) * BIG) for r, o in blade], fill=fill)
    disc(0.078, (186, 190, 194))
    for k in range(5):
        a = math.radians(k * 72 - 54)
        disc(0.011, (58, 60, 64), 0.5 + math.cos(a) * 0.056, 0.5 + math.sin(a) * 0.056)
    disc(0.034, (52, 54, 58))
    return np.asarray(img).astype(float)


def climber():
    """The gable of the block of flats beside the roundabout: a mountaineer in a red down suit on a slope of snow.
    An own drawing after the subject of the mural, without the name that is written on it."""
    big, k = BIG * 2, BIG * 2 / 1000
    img = Image.fromarray(np.vstack([vertical((38, 104, 126), (214, 224, 226), big, big // 2), vertical((214, 224, 226), (236, 240, 240), big, big // 2)]).astype(np.uint8))
    d = ImageDraw.Draw(img)
    ink, red, deep, lit = (38, 36, 48), (178, 40, 44), (124, 24, 36), (208, 72, 62)
    at = lambda points: [(x * k, y * k) for x, y in points]

    def shape(points, fill, edge=ink, wide=7):
        d.polygon(at(points), fill=fill)
        if edge:
            d.line(at([*points, points[0], points[1]]), fill=edge, width=round(wide * k), joint='curve')

    def stroke(points, colour, wide):
        d.line(at(points), fill=colour, width=round(wide * k), joint='curve')

    # The mountains, each with its shaded side.
    shape([(0, 500), (120, 400), (210, 440), (330, 300), (420, 390), (640, 170), (800, 330), (880, 290), (1000, 400), (1000, 1000), (0, 1000)], (228, 234, 238), (150, 164, 178), 4)
    for points in ([(640, 170), (800, 330), (840, 520), (720, 470), (680, 330)], [(330, 300), (420, 390), (430, 520), (360, 460)], [(880, 290), (1000, 400), (1000, 540), (920, 440)], [(120, 400), (210, 440), (220, 560), (150, 500)]):
        shape(points, (186, 200, 212), None)
    shape([(0, 690), (150, 610), (330, 640), (560, 560), (800, 600), (1000, 520), (1000, 1000), (0, 1000)], (246, 248, 248), (168, 180, 192), 4)
    for points in ([(0, 770), (120, 720), (260, 760), (180, 790), (60, 800)], [(700, 690), (860, 640), (1000, 660), (1000, 700), (850, 690)], [(420, 900), (600, 870), (820, 900), (1000, 850), (1000, 920), (760, 950), (520, 930)], [(0, 900), (140, 880), (300, 930), (120, 950)]):
        shape(points, (206, 216, 226), None)
    # The pole, behind the arm that leans on it.
    stroke([(318, 470), (246, 884)], ink, 15)
    stroke([(318, 470), (246, 884)], (150, 158, 170), 6)
    d.ellipse([v * k for v in (224, 822, 292, 846)], fill=ink)
    # The leg in the back, then the one in front, with yellow boots.
    shape([(536, 520), (650, 505), (716, 600), (706, 690), (650, 742), (566, 716), (548, 620)], red)
    shape([(650, 505), (716, 600), (706, 690), (664, 730), (668, 610)], deep, None)
    shape([(566, 706), (668, 730), (656, 800), (722, 852), (724, 882), (562, 882), (566, 800)], (236, 184, 42))
    shape([(562, 866), (724, 866), (732, 896), (556, 896)], (40, 38, 46))
    stroke([(580, 760), (650, 776)], ink, 12)
    stroke([(576, 806), (654, 820)], ink, 12)
    shape([(408, 520), (556, 520), (560, 610), (512, 730), (404, 722), (384, 640)], red)
    shape([(384, 640), (408, 520), (440, 522), (424, 640), (440, 726), (404, 722)], lit, None)
    stroke([(470, 560), (490, 640), (470, 712)], deep, 9)
    shape([(398, 708), (506, 722), (488, 800), (500, 890), (318, 890), (326, 852), (392, 806)], (240, 192, 50))
    shape([(312, 874), (506, 874), (510, 904), (306, 904)], (40, 38, 46))
    stroke([(400, 762), (492, 772)], ink, 12)
    stroke([(388, 812), (486, 820)], ink, 12)
    # The body with its harness.
    shape([(410, 300), (470, 262), (612, 262), (668, 330), (664, 470), (650, 548), (404, 548), (388, 440)], red)
    shape([(668, 330), (664, 470), (650, 548), (590, 548), (620, 420), (612, 262)], deep, None)
    shape([(410, 300), (470, 262), (480, 300), (430, 420), (420, 548), (404, 548), (388, 440)], lit, None)
    for points in ([(440, 390), (500, 402), (560, 396)], [(430, 460), (510, 476), (600, 462)]):
        stroke(points, deep, 8)
    stroke([(478, 268), (500, 420), (486, 520)], ink, 20)
    stroke([(600, 268), (584, 420), (600, 520)], ink, 20)
    stroke([(400, 520), (656, 520)], ink, 26)
    stroke([(520, 524), (548, 640), (640, 560), (660, 524)], (236, 200, 70), 9)
    # The arm on the pole, and the other one with an ice axe.
    shape([(414, 296), (452, 340), (424, 420), (372, 500), (300, 470), (332, 386), (372, 316)], red)
    shape([(414, 296), (372, 316), (332, 386), (300, 470), (326, 480), (368, 392)], lit, None)
    shape([(296, 452), (378, 486), (366, 552), (318, 566), (276, 530), (278, 486)], (44, 42, 54))
    stroke([(742, 380), (640, 836)], ink, 22)
    stroke([(742, 380), (640, 836)], (196, 214, 232), 11)
    shape([(640, 372), (738, 356), (838, 404), (836, 420), (742, 396), (654, 392)], (170, 190, 210))
    shape([(640, 300), (700, 340), (764, 430), (742, 520), (678, 510), (668, 440), (630, 390)], red)
    shape([(700, 340), (764, 430), (742, 520), (712, 516), (716, 430)], deep, None)
    shape([(672, 494), (756, 500), (754, 562), (700, 582), (664, 548)], (44, 42, 54))
    # The hood, with goggles that hide the face.
    shape([(452, 226), (478, 160), (536, 134), (600, 156), (628, 220), (612, 286), (540, 306), (470, 286)], red)
    shape([(536, 134), (600, 156), (628, 220), (612, 286), (570, 298), (588, 220)], deep, None)
    shape([(474, 214), (500, 176), (556, 172), (588, 206), (582, 258), (536, 282), (490, 262)], (52, 50, 62))
    shape([(476, 200), (584, 196), (590, 236), (548, 246), (528, 236), (508, 248), (478, 240)], (232, 128, 40))
    shape([(484, 206), (530, 204), (504, 234), (484, 232)], (250, 200, 120), None)
    return img.resize((BIG, BIG), Image.LANCZOS)


def station():
    """What can be read and looked at around the bus station, and the mural beside it."""
    s, write, r = {}, village.write, np.random.default_rng(800)

    # Departure board: the name of the stop above four lines of orange lights.
    img = Image.new('RGB', (BIG, BIG), (18, 19, 21))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, BIG, 330), fill=(66, 72, 80))
    write(d, (250, 16, BIG - 250, 168), 'MIKOŁÓW', (236, 238, 238))
    write(d, (250, 160, BIG - 250, 314), 'DWORZEC', (236, 238, 238))
    d.ellipse((60, 90, 210, 240), outline=(236, 238, 238), width=16)
    d.polygon([(BIG - 200, 100), (BIG - 70, 165), (BIG - 200, 230)], fill=(238, 142, 36))
    for k, (line, to, wait) in enumerate((('37', 'Katowice', '2'), ('45', 'Tychy', '6'), ('653', 'Orzesze', '11'), ('41', 'Ruda Śl.', '14'))):
        y = 356 + k * 160
        for x0, x1, word in ((30, 230, line), (250, 780, to), (800, 1000, wait + "'")):
            write(d, (x0, y, x1, y + 140), word, (255, 138, 30), margin=0.12)
    a = np.asarray(img).astype(float)
    lights = (np.mgrid[0:BIG, 0:BIG] // 8 % 2).min(0)          # the lamps that make up the letters
    a[340:] *= (0.55 + 0.6 * lights)[340:, :, None]
    s['Departures'] = Image.fromarray(a.clip(0, 255).astype(np.uint8))

    # Timetables behind glass.
    img = Image.new('RGB', (BIG, BIG), (92, 98, 104))
    d = ImageDraw.Draw(img)
    d.rectangle((44, 30, BIG - 44, BIG - 30), fill=(236, 240, 238))
    d.rectangle((44, 30, BIG - 44, 150), fill=(96, 148, 74))
    write(d, (80, 44, BIG - 80, 136), 'ROZKŁAD JAZDY', (250, 250, 246))
    for k in range(3):
        x0 = 84 + k * 292
        d.rectangle((x0, 180, x0 + 268, 236), fill=((38, 92, 160), (206, 160, 30), (38, 92, 160))[k])
        for j in range(24):
            y = 256 + j * 29
            d.rectangle((x0, y, x0 + 30, y + 15), fill=(60, 64, 70))
            d.rectangle((x0 + 46, y, x0 + 46 + r.uniform(60, 215), y + 15), fill=(150, 154, 158))
    s['Timetable'] = img

    # A lit poster at the end of a shelter: an autumn day in town.
    img = Image.fromarray(vertical((250, 214, 150), (236, 122, 60), BIG, BIG).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.ellipse((610, 140, 900, 430), fill=(255, 244, 206))
    for k, (x, w_, h_) in enumerate(((0, 210, 330), (190, 170, 430), (350, 220, 300), (560, 190, 390), (740, 300, 310))):
        tone = ((134, 52, 60), (98, 40, 66), (160, 66, 56), (110, 46, 72), (142, 56, 60))[k]
        d.polygon([(x, 800), (x, 800 - h_), (x + w_ / 2, 700 - h_), (x + w_, 800 - h_), (x + w_, 800)], fill=tone)
        for i in range(2):
            for j in range(3):
                d.rectangle((x + w_ * (0.2 + 0.38 * i), 830 - h_ + j * 90, x + w_ * (0.2 + 0.38 * i) + 36, 880 - h_ + j * 90), fill=(255, 220, 140))
    d.rectangle((0, 790, BIG, BIG), fill=(44, 34, 54))
    write(d, (50, 60, 590, 250), 'JESIEŃ', (120, 40, 50))
    write(d, (60, 830, BIG - 60, 990), 'W MIKOŁOWIE', (255, 236, 200))
    s['CityLight'] = img

    s['GableMural'] = climber()
    s['Wheel'] = wheel()
    return {name: np.asarray(im).astype(float) for name, im in s.items()}


def pictures():
    p = {}
    two, three = rows_of(2, 1.5, 1.45), rows_of(3, 2.3, 1.45)
    door_and_window = [(0.05, 0.05, 0.92, 2.2), (0.97, 0.05, 2.15, 1.35)]
    for tag, frame, seed in (('W', WHITE, 1), ('B', BROWN, 11)):
        p[f'Win{tag}2'] = window(1.5, 1.45, frame, two, seed, ('net', 'net'))
        p[f'Win{tag}2b'] = window(1.5, 1.45, frame, two, seed + 1, ('sides', 'half'))
        p[f'Win{tag}1'] = window(0.9, 1.45, frame, rows_of(1, 0.9, 1.45), seed + 2, ('half',))
        p[f'Win{tag}3'] = window(2.3, 1.45, frame, three, seed + 3, ('sides', 'net', 'sides'))
        p[f'Win{tag}d'] = window(2.2, 2.25, frame, door_and_window, seed + 4, ('sides', 'net'))
    p['WinA2'] = window(1.5, 1.45, DARK, two, 21, ('none', 'sides'))
    p['WinA3'] = window(2.6, 1.45, DARK, rows_of(2, 2.6, 1.45), 22, ('sides', 'none'))
    p['WinAd'] = window(2.4, 2.25, DARK, rows_of(2, 2.4, 2.25), 23, ('sides', 'none'))
    # Doors with a window beside them: the wall below the window is painted over by the house (see houses.py).
    cross = [(0.05, 0.05, 0.52, 0.55), (0.53, 0.05, 1.0, 0.55), (0.05, 0.6, 0.52, 1.7), (0.53, 0.6, 1.0, 1.7)]
    p['WinT'] = window(1.05, 1.75, WHITE, cross, 31, ('none', 'none', 'sides', 'half'))
    p['WinTb'] = window(1.05, 1.75, (92, 58, 40), cross, 32, ('none', 'none', 'half', 'sides'))
    p['Shop'], p['ShopDoor'], p['Strip'] = shop(False), shop(True), strip_window()
    p['DoorWood'] = door(1.0, 2.1, (112, 70, 42), 'panels', 3)
    p['DoorWhite'] = door(1.0, 2.1, (226, 226, 220), 'panels', 4)
    p['DoorDark'] = door(1.05, 2.1, (70, 72, 76), 'modern', 5)
    p['DoorBlock'] = door(1.5, 2.2, (120, 124, 128), 'block', 6)
    p['Garage'], p['GarageBoards'] = garage(False), garage(True)
    p['Steel'] = door(1.6, 2.1, (134, 140, 142), 'steel', 7)
    return {**p, **signs(), **station()}


# -- cut-outs --------------------------------------------------------------------------------------

def blank():
    return Image.new('RGBA', (BIG, BIG), (0, 0, 0, 0))


def fences():
    """Fence fields in neutral grey, from the ground (bottom) to the top rail. `m` pixels are a metre sideways."""
    c = {}
    r = np.random.default_rng(12)

    def field(metres, height):
        img = blank()
        return img, ImageDraw.Draw(img), BIG / metres, BIG / height

    def grey(v):
        v = int(np.clip(188 * v, 0, 255))
        return v, v, v, 255

    # Flat pickets on two rails.
    img, d, kx, ky = field(1.0, 1.3)
    for y in (0.35, 1.05):
        d.rectangle((0, y * ky, BIG, (y + 0.07) * ky), fill=grey(0.7))
    for k in range(8):
        x, v = (k + 0.5) / 8 * BIG, r.uniform(0.85, 1.1)
        w = 0.041 * kx
        d.rectangle((x - w, 0.05 * ky, x + w, BIG), fill=grey(v))
        d.pieslice((x - w, 0, x + w, 0.1 * ky), 180, 360, fill=grey(v))
        d.line((x + w - 5, 0.05 * ky, x + w - 5, BIG), fill=grey(v * 0.7), width=9)
    c['Pickets'] = img
    # A field between two posts whose pickets rise to the middle.
    img, d, kx, ky = field(2.4, 1.3)
    for y in (0.4, 1.05):
        d.rectangle((0, y * ky, BIG, (y + 0.07) * ky), fill=grey(0.68))
    n = 19
    for k in range(n):
        t = (k + 0.5) / n
        x, top, v, w = t * BIG, (0.25 - 0.23 * math.sin(math.pi * t)) * ky, r.uniform(0.85, 1.1), 0.043 * kx
        d.rectangle((x - w, top + 14, x + w, BIG), fill=grey(v))
        d.pieslice((x - w, top, x + w, top + 40), 180, 360, fill=grey(v))
        d.line((x + w - 3, top + 14, x + w - 3, BIG), fill=grey(v * 0.68), width=5)
    c['PicketsArch'] = img
    # Welded steel bars.
    img, d, kx, ky = field(1.0, 1.3)
    for y in (0.06, 1.12):
        d.rectangle((0, y * ky, BIG, (y + 0.045) * ky), fill=grey(1.05))
    for k in range(8):
        x = (k + 0.5) / 8 * BIG
        d.rectangle((x - 0.012 * kx, 0.06 * ky, x + 0.012 * kx, BIG), fill=grey(0.95))
    c['Bars'] = img
    img, d, kx, ky = field(1.2, 1.3)
    for y in (0.16, 0.34, 1.12):
        d.rectangle((0, y * ky, BIG, (y + 0.035) * ky), fill=grey(1.05))
    for k in range(9):
        x = (k + 0.5) / 9 * BIG
        d.rectangle((x - 0.011 * kx, 0.09 * ky, x + 0.011 * kx, BIG), fill=grey(0.95))
        d.polygon([(x, 0), (x + 0.03 * kx, 0.075 * ky), (x, 0.12 * ky), (x - 0.03 * kx, 0.075 * ky)], fill=grey(1.1))
        cx = x + BIG / 18
        d.ellipse((cx - 0.05 * kx, 0.2 * ky, cx + 0.05 * kx, 0.335 * ky), outline=grey(1.0), width=16)
    c['BarsSpear'] = img
    # Ornamental fence: bars, scrolls and a wavy top rail.
    img, d, kx, ky = field(2.4, 1.3)
    xs = np.linspace(0, 1, 60)
    top = 0.13 - 0.09 * np.cos(xs * 2 * math.pi)
    d.line(list(zip(xs * BIG, top * ky)), fill=grey(1.05), width=26)
    for y in (0.5, 1.1):
        d.rectangle((0, y * ky, BIG, (y + 0.035) * ky), fill=grey(1.05))
    for k in range(16):
        t = (k + 0.5) / 16
        d.rectangle((t * BIG - 5, (0.13 - 0.09 * math.cos(t * 2 * math.pi)) * ky, t * BIG + 5, BIG), fill=grey(0.95))
    for k in range(4):
        cx, cy = (k + 0.5) / 4 * BIG, 0.8 * ky
        for sx in (-1, 1):
            for sy in (-1, 1):
                d.arc((cx + sx * 46 - 44, cy + sy * 78 - 66, cx + sx * 46 + 44, cy + sy * 78 + 66), 0, 360, fill=grey(1.1), width=13)
    c['BarsOrnate'] = img
    # Horizontal boards with narrow gaps.
    img, d, kx, ky = field(1.0, 1.3)
    for k in range(10):
        y0, v = k * 0.13 * ky, r.uniform(0.92, 1.06)
        d.rectangle((0, y0 + 0.008 * ky, BIG, y0 + 0.108 * ky), fill=grey(v))
        d.rectangle((0, y0 + 0.09 * ky, BIG, y0 + 0.108 * ky), fill=grey(v * 0.7))
        d.rectangle((0, y0 + 0.008 * ky, BIG, y0 + 0.02 * ky), fill=grey(v * 1.2))
    c['Slatted'] = img
    # Welded panel mesh with folds, and woven diamond mesh in a frame.
    img, d, kx, ky = field(1.0, 1.3)
    for k in range(20):
        d.rectangle((k / 20 * BIG + 18, 0, k / 20 * BIG + 27, BIG), fill=grey(1.0))
    for y in np.arange(0.03, 1.3, 0.2):
        d.rectangle((0, y * ky, BIG, y * ky + 14), fill=grey(1.05))
        if y in (0.03,) or abs(y - 0.63) < 0.01 or abs(y - 1.23) < 0.01:
            d.rectangle((0, (y + 0.045) * ky, BIG, (y + 0.045) * ky + 12), fill=grey(1.05))
    c['Mesh'] = img
    img = blank()
    d = ImageDraw.Draw(img)
    for k in range(-10, 21):
        for side in (1, -1):
            d.line([(k * BIG / 10, 0), (k * BIG / 10 + side * BIG, BIG)], fill=grey(1.0), width=11)
    d.rectangle((0, 0, BIG, 24), fill=grey(1.1))
    d.rectangle((0, BIG - 24, BIG, BIG), fill=grey(1.0))
    c['Diamond'] = img
    # Openwork wall of pierced blocks.
    img, d, kx, ky = field(1.2, 1.2)
    d.rectangle((0, 0, BIG, BIG), fill=grey(1.0))
    a = np.asarray(img).copy()
    y, x = np.mgrid[0:BIG, 0:BIG] / BIG
    fx, fy = (x * 6) % 1 - 0.5, (y * 6) % 1 - 0.5
    hole = (np.abs(fx) + np.abs(fy) < 0.34) | (np.minimum(np.abs(np.abs(fx) - 0.5), 1) + np.abs(np.abs(fy) - 0.5) < 0.14)
    solid = (y < 0.07) | (y > 0.93)
    a[..., :3] = np.where(((np.abs(np.abs(fx) - 0.5) < 0.02) | (np.abs(np.abs(fy) - 0.5) < 0.02))[..., None], 140, a[..., :3])
    a[..., 3] = np.where(hole & ~solid, 0, 255)
    c['Openwork'] = Image.fromarray(a)
    img = blank()
    d = ImageDraw.Draw(img)
    for k in range(-7, 15):
        for side, v in ((1, 0.8), (-1, 1.0)):
            d.line([(k * BIG / 7, 0), (k * BIG / 7 + side * BIG, BIG)], fill=grey(v), width=34)
    d.rectangle((0, 0, BIG, 50), fill=grey(1.05))
    d.rectangle((0, BIG - 50, BIG, BIG), fill=grey(1.0))
    c['Lattice'] = img
    # Balcony railings: plain bars, and bars with rings.
    for name in ('Railing', 'RailingOrnate'):
        img, d, kx, ky = field(1.2, 1.0)
        d.rectangle((0, 0, BIG, 0.06 * ky), fill=grey(1.1))
        d.rectangle((0, 0.9 * ky, BIG, 0.94 * ky), fill=grey(1.0))
        for k in range(10):
            x = (k + 0.5) / 10 * BIG
            d.rectangle((x - 0.01 * kx, 0, x + 0.01 * kx, 0.94 * ky), fill=grey(0.95))
            if name == 'RailingOrnate' and k % 2 == 0:
                d.ellipse((x + 0.06 * kx - 62, 0.36 * ky, x + 0.06 * kx + 62, 0.6 * ky), outline=grey(1.05), width=17)
        c[name] = img
    # Tube railing of pavements and underpasses.
    img, d, kx, ky = field(1.5, 1.1)
    for y in (0.0, 0.52):
        d.rectangle((0, y * ky, BIG, (y + 0.055) * ky), fill=grey(1.05))
    d.rectangle((0, 0, 0.055 * kx, BIG), fill=grey(0.95))
    c['Tubes'] = img
    # Lattice of a sign gantry, and the clear upper part of a noise barrier.
    img = blank()
    d = ImageDraw.Draw(img)
    for y in (0, BIG - 90):
        d.rectangle((0, y, BIG, y + 90), fill=grey(1.05))
    for a_, b_ in (((0, BIG - 60), (BIG / 2, 60)), ((BIG / 2, 60), (BIG, BIG - 60))):
        d.line([a_, b_], fill=grey(0.9), width=64)
    d.rectangle((0, 0, 44, BIG), fill=grey(0.95))
    c['Truss'] = img
    # Three panes of a noise barrier. The game blends faint pixels of a fence with what lies behind them, which makes these clear glass.
    img = Image.new('RGBA', (BIG, BIG), (196, 206, 210, 104))
    d = ImageDraw.Draw(img)
    for box in ((0, 0, BIG, 42), (0, BIG - 46, BIG, BIG), (0, 0, 34, BIG)):
        d.rectangle(box, fill=(212, 216, 216, 255))
    c['Screen'] = img
    # One field of the black railing beside ul. Prusa: a tube bent into a wide hoop, with thin bars inside.
    img, d, kx, ky = field(2.0, 1.1)
    d.rounded_rectangle((0.03 * kx, 0.0, 1.97 * kx, 1.6 * ky), 0.17 * kx, outline=grey(1.05), width=round(0.055 * kx))
    d.rectangle((0.05 * kx, 0.93 * ky, 1.95 * kx, 0.97 * ky), fill=grey(1.0))
    for k in range(1, 12):
        x = (0.03 + 1.94 * k / 12) * kx
        d.rectangle((x - 0.009 * kx, 0.04 * ky, x + 0.009 * kx, 0.95 * ky), fill=grey(0.95))
    c['Hoops'] = img
    # Steel bars in groups of four: a straight pair joined by small plates, and two that step aside at different heights.
    img, d, kx, ky = field(0.54, 1.3)
    for y, high in ((0.075, 0.055), (1.215, 0.035)):
        d.rectangle((0, y * ky, BIG, (y + high) * ky), fill=grey(0.92))
    for k in range(2):
        x0 = k * 0.27
        bars = [(0.028, 0), (0.028, 1.3)], [(0.084, 0), (0.084, 1.3)], [(0.164, 0), (0.164, 0.57), (0.124, 0.68), (0.124, 1.3)], [(0.24, 0), (0.24, 0.16), (0.202, 0.26), (0.202, 0.97), (0.168, 1.08), (0.168, 1.3)]
        for bar in bars:
            for (ax, ay), (bx, by) in zip(bar, bar[1:]):
                a, b, w = ((x0 + ax) * kx, ay * ky), ((x0 + bx) * kx, by * ky), 0.0075 * kx
                d.polygon([(a[0] - w, a[1] - 2), (a[0] + w, a[1] - 2), (b[0] + w, b[1] + 2), (b[0] - w, b[1] + 2)], fill=grey(1.0))
                d.polygon([(a[0] + w * 0.3, a[1] - 2), (a[0] + w, a[1] - 2), (b[0] + w, b[1] + 2), (b[0] + w * 0.3, b[1] + 2)], fill=grey(0.72))
        for left, right, y in ((0.028, 0.084, 0.285), (0.028, 0.084, 0.78), (0.164, 0.202, 0.525), (0.084, 0.124, 1.01)):
            d.rectangle(((x0 + left) * kx, (y - 0.021) * ky, (x0 + right) * kx, (y + 0.021) * ky), fill=grey(1.08))
    c['BentBars'] = img
    return c


def creeper():
    """Virginia creeper hanging over the top of a wall, 4 metres wide: dense at the top, below it strands of different length."""
    r = np.random.default_rng(31)
    img = blank()
    d = ImageDraw.Draw(img)

    def leaf(x, y, light):
        size, turn = 25 * r.uniform(0.75, 1.25), r.uniform(0, 6.28)
        green = r.random() < 0.35
        tone = [int(np.clip(168 * light * k, 0, 255)) for k in ((0.72, 1.3, 0.7) if green else (r.uniform(0.95, 1.1), r.uniform(0.85, 1.05), 0.95))]
        points = [(math.cos(turn + k * math.pi / 5) * size * (1 if k % 2 else 0.5), math.sin(turn + k * math.pi / 5) * size * (1 if k % 2 else 0.5)) for k in range(10)]
        for shift in (-BIG, 0, BIG):
            d.polygon([(x + shift + u, y + v) for u, v in points], fill=(*tone, 255))
    def top(x):
        t = x / BIG * 2 * math.pi
        return 62 + 34 * math.sin(3 * t) + 24 * math.sin(7 * t + 1)
    leaves = []
    for k in range(30):
        x0, long, wide = (k + r.uniform(0, 1)) / 30 * BIG, BIG * (0.24 + 0.74 * r.random() ** 1.6), r.uniform(20, 46)
        drift, y = r.uniform(-0.05, 0.05), top(x0)
        while y < long:
            spread = wide * (1 - 0.75 * y / long) + 6
            leaves.append((x0 + drift * y + 14 * math.sin(y / 90 + k) + r.normal(0, spread), y + r.uniform(-14, 14)))
            y += 9
    leaves += [(x, top(x) + abs(r.normal(0, 66))) for x in r.uniform(0, BIG, 640)]
    order = r.permutation(len(leaves))
    for n, k in enumerate(order):
        leaf(*leaves[k], 0.55 + 0.6 * n / len(order) + r.uniform(-0.1, 0.1))
    return img


def vine(red=True):
    """A bunch of Virginia creeper as it hangs from a fence in September: leaves of five pointed fingers, a few already red.
    Without red ones they hang closer, one over the other like shingles."""
    r = np.random.default_rng(52)
    img = blank()
    d = ImageDraw.Draw(img)
    places, count, apart = [], 34 if red else 58, 0.085 if red else 0.066
    while len(places) < count:          # spread evenly, or the middle would be one lump
        x, y = r.uniform(0.13, 0.87, 2)
        if math.hypot(x - 0.5, y - 0.5) < 0.37 and all(math.hypot(x - u, y - v) > apart for u, v in places):
            places.append((x, y))
    if not red:
        places.sort(key=lambda p: -p[1])
    for n, (x, y) in enumerate(places):
        size, turn = BIG * (r.uniform(0.105, 0.15) if red else r.uniform(0.095, 0.135)), math.pi / 2 + r.normal(0, 0.55 if red else 0.4)          # the middle finger hangs down
        light = 0.62 + 0.5 * (n / len(places) if red else r.random())
        hue = (1.4, 0.68, 0.55) if red and n % 12 == 5 else (r.uniform(0.78, 0.98), r.uniform(1.0, 1.1), r.uniform(0.6, 0.8))
        for k in (-2, 2, -1, 1, 0):
            a, long, wide = turn + k * (0.66 if red else 0.55), size * (1 - 0.14 * abs(k)), size * 0.21
            ux, uy, tone = math.cos(a), math.sin(a), light * (1 - 0.07 * abs(k)) * r.uniform(0.94, 1.06)
            outline = [(t, side * wide * math.sin(math.pi * t ** 0.8)) for side in (1, -1) for t in (np.linspace(0, 1, 9) if side > 0 else np.linspace(1, 0, 9))]
            fill = [int(np.clip(150 * tone * h, 0, 255)) for h in hue]
            d.polygon([(x * BIG + ux * long * t - uy * v, y * BIG + uy * long * t + ux * v) for t, v in outline], fill=(*fill, 255))
            d.line([(x * BIG, y * BIG), (x * BIG + ux * long * 0.8, y * BIG + uy * long * 0.8)], fill=(*[int(min(255, f * 1.22)) for f in fill], 255), width=7)
    return img


def spray():
    """A fan of feathery shoots that point upwards, for the outside of thujas, yews and junipers."""
    r = np.random.default_rng(61)
    img = blank()
    d = ImageDraw.Draw(img)
    shoots = 21
    for n in range(shoots):          # the long ones in the middle of the fan come last, in front of the others
        lean = (1 if n % 2 else -1) * 0.95 * (1 - n / (shoots - 1)) + r.uniform(-0.1, 0.1)
        long, light = BIG * (0.80 - 0.34 * abs(lean)) * r.uniform(0.72, 1.1), 0.58 + 0.42 * n / shoots
        x0, y0, bend, steps = BIG * (0.5 + lean * 0.2), BIG * r.uniform(0.86, 0.99), r.uniform(-0.25, 0.25), 30
        for j in range(1, steps + 1):
            t = j / steps
            a = lean * 0.8 + bend * t
            px, py = x0 + math.sin(a) * long * t, y0 - math.cos(a) * long * t
            for side in (-1, 1):
                b, reach = a + side * r.uniform(0.4, 0.75), BIG * (0.07 * (1 - t) ** 0.6 + 0.02) * r.uniform(0.7, 1.3)
                ux, uy, wide = math.sin(b), -math.cos(b), BIG * 0.0075
                tone = int(np.clip(172 * (light + 0.3 * t + r.uniform(-0.12, 0.12)), 0, 255))
                points = [(0, -1), (0.6, -1), (1, 0), (0.6, 1), (0, 1)]
                d.polygon([(px + ux * reach * u - uy * v * wide, py + uy * reach * u + ux * v * wide) for u, v in points], fill=(tone, tone, int(tone * 0.96), 255))
    return img


def strands():
    """Hanging twigs of a weeping willow with their narrow leaves, 1.2 metres wide and 2.4 long."""
    r = np.random.default_rng(83)
    img = blank()
    d = ImageDraw.Draw(img)
    kx, ky = BIG / 1.2, BIG / 2.4
    count = 21
    for n in r.permutation(count):
        x, edge = 1.2 * (n + 0.5 + r.uniform(-0.35, 0.35)) / count, 1 - abs(2 * (n + 0.5) / count - 1)          # the outer ones start lower and end higher
        y, end = 0.6 * (1 - edge) * r.uniform(0.3, 1.0), 2.38 * (0.5 + 0.5 * edge ** 0.7) * r.uniform(0.72, 1.0)
        light, sway, phase = r.uniform(0.62, 1.12), r.uniform(0.01, 0.035), r.uniform(0, 6.28)
        path = [(x + sway * math.sin(phase + t * 5) * t, t) for t in np.arange(y, end, 0.045)]
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            d.line((ax * kx, ay * ky, bx * kx, by * ky), fill=(*[int(150 * light * c) for c in (1.0, 0.92, 0.6)], 255), width=5)
        for k, (ax, ay) in enumerate(path):
            for side in (-1, 1):
                a, long, wide = side * r.uniform(0.18, 0.8), r.uniform(0.09, 0.15), r.uniform(0.0085, 0.0125)          # `a` is how far it stands off from hanging straight down
                ux, uy, tone = math.sin(a), math.cos(a), 175 * light * r.uniform(0.8, 1.25)
                fill = [int(np.clip(tone * c, 0, 255)) for c in (r.uniform(0.94, 1.04), 1.0, r.uniform(0.7, 0.9))]
                outline = [(0, 0), (0.3, 1), (0.65, 0.8), (1, 0), (0.65, -0.8), (0.3, -1)]
                d.polygon([((ax + ux * long * t - uy * v * wide) * kx, (ay + uy * long * t + ux * v * wide) * ky) for t, v in outline], fill=(*fill, 255))
    return img


def fringes():
    """A bough of a weeping cypress as one sees it from its tip, 1.2 metres wide and 1.5 long: an arched back with long fringes."""
    r = np.random.default_rng(97)
    img = blank()
    d = ImageDraw.Draw(img)
    kx, ky = BIG / 1.2, BIG / 1.5
    count = 30
    for n, k in enumerate(r.permutation(count)):
        x = 0.05 + 1.1 * (k + 0.5 + r.uniform(-0.4, 0.4)) / count
        side = x / 0.6 - 1          # -1 at the left end of the arch, 1 at the right one
        top, long = 0.05 + 0.5 * abs(side) ** 2.4 + r.uniform(0, 0.05), (0.32 + 0.98 * (1 - abs(side)) ** 0.6) * r.uniform(0.62, 1.04)
        light, sway, phase = 0.56 + 0.52 * n / count, r.uniform(0.004, 0.018), r.uniform(0, 6.28)
        steps = np.arange(0, 1.0001, 0.022 / long)
        for t in steps:
            px, py = x + side * 0.07 * t * long + sway * math.sin(phase + t * 7), top + long * t
            if py > 1.49:
                break
            for hand in (-1, 1):
                a, reach, wide = hand * r.uniform(0.16, 0.62), (0.085 - 0.045 * t) * r.uniform(0.7, 1.25), 0.0058
                ux, uy = math.sin(a), math.cos(a)
                tone = 172 * light * (1.12 - 0.2 * t) * r.uniform(0.84, 1.18)
                fill = [int(np.clip(tone * c, 0, 255)) for c in (r.uniform(0.92, 1.04), 1.0, r.uniform(0.68, 0.86))]
                outline = [(0, -1), (0.6, -1), (1, 0), (0.6, 1), (0, 1)]
                d.polygon([((px + ux * reach * u - uy * v * wide) * kx, (py + uy * reach * u + ux * v * wide) * ky) for u, v in outline], fill=(*fill, 255))
    return img


def shrub_leaves():
    """Twigs of a broad garden shrub: pointed oval leaves, folded along their light middle rib, with gaps between them."""
    r = np.random.default_rng(101)
    img = blank()
    d = ImageDraw.Draw(img)
    places = []
    for k in range(19):          # twigs from the middle outwards, with leaves left and right
        a, long, bend = k / 19 * 2 * math.pi + r.uniform(-0.15, 0.15), r.uniform(0.3, 0.43), r.uniform(-0.6, 0.6)
        for j in range(9):
            t = (j + 0.6) / 9
            b = a + bend * t
            places.append((0.5 + math.cos(b) * long * t, 0.5 + math.sin(b) * long * t, b + (1 if j % 2 else -1) * r.uniform(0.5, 1.0) * (1 - 0.6 * t)))
    for n, k in enumerate(r.permutation(len(places))):
        x, y, a = places[k]
        size, light = r.uniform(0.072, 0.108), 0.5 + 0.62 * n / len(places)
        ux, uy, hue = math.cos(a), math.sin(a), (r.uniform(0.86, 1.08), 1.0, r.uniform(0.6, 0.8))
        for half, shade in ((-1, 0.82), (1, 1.12)):
            outline = [(0.0, 0.0), *((t, half * 0.27 * math.sin(math.pi * t ** 0.82)) for t in np.linspace(0.08, 0.96, 8)), (1.0, 0.0)]
            fill = [int(np.clip(158 * light * shade * c, 0, 255)) for c in hue]
            d.polygon([((x + (ux * t - uy * v) * size) * BIG, (y + (uy * t + ux * v) * size) * BIG) for t, v in outline], fill=(*fill, 255))
        d.line([(x * BIG, y * BIG), ((x + ux * size * 0.9) * BIG, (y + uy * size * 0.9) * BIG)], fill=(*[int(np.clip(200 * light * c, 0, 255)) for c in hue], 255), width=5)
    return img


def graffiti():
    """Swollen letters without a meaning, as they are sprayed on walls and bridges: 4 metres wide and 1.2 high."""
    r = np.random.default_rng(77)
    img = blank()
    d = ImageDraw.Draw(img)
    strokes = []
    for k in range(6):
        x, y = (k + 0.5) / 6 * BIG, BIG * r.uniform(0.44, 0.56)
        for _ in range(4):
            ax, ay = x + r.uniform(-62, 62), y + r.uniform(-330, 330)
            bx, by = x + r.uniform(-62, 62), y + r.uniform(-330, 330)
            strokes.append((k, ax, ay, bx, by))
    for wide, tone in ((74, (30, 34, 62)), (44, None)):
        for k, ax, ay, bx, by in strokes:
            ink = tone or ((236, 240, 246), (150, 186, 232), (206, 222, 244))[k % 3]
            for t in np.linspace(0, 1, 40):
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                d.ellipse((x - wide, y - wide * 1.9, x + wide, y + wide * 1.9), fill=(*ink, 255))
    return img


def settle(img, size=SIZE):
    """Shrinks a cut-out, spreads its colour under the mask and evens out the average tone."""
    alpha = np.asarray(img.resize((size, size), Image.LANCZOS)).astype(float)[..., 3]
    solid = np.asarray(img).astype(float)
    drawn = 200 if solid[..., 3].min() == 0 else 0          # a picture without holes is glass, whose faint pixels have a colour of their own
    weight = (solid[..., 3:] > drawn).astype(float)
    small = [np.asarray(Image.fromarray((channel * 1.0).astype(np.float32)).resize((size, size), Image.BOX))
             for channel in (*(solid[..., i] * weight[..., 0] for i in range(3)), weight[..., 0])]
    colour, near = np.stack(small[:3], 2), small[3]
    known = near > 0.02
    colour = np.where(known[..., None], colour / np.maximum(near, 0.02)[..., None], 0)
    layers = Image.fromarray(np.where(known[..., None], colour, 0).clip(0, 255).astype(np.uint8))
    mask = Image.fromarray((known * 255).astype(np.uint8))
    for radius in (2, 4, 8, 16, 40):
        spread = np.asarray(layers.filter(ImageFilter.BoxBlur(radius))).astype(float)
        share = np.asarray(mask.filter(ImageFilter.BoxBlur(radius))).astype(float)[..., None] / 255
        fresh = (~known) & (share[..., 0] > 0.004)
        colour = np.where(fresh[..., None], spread / np.maximum(share, 0.004), colour)
        known = known | fresh
    linear = np.clip(colour / 255, 0, 1) ** 2.2
    inside = alpha > 128
    linear *= 0.5 / max(linear[inside].mean(), 1e-3)
    return (np.clip(linear, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), alpha.clip(0, 255).astype(np.uint8)


def cutouts():
    leaves = village.cutouts()
    c = {**fences(), 'Creeper': creeper(), 'Graffiti': graffiti(), 'VineLeaves': vine(), 'Spray': spray(), 'Strands': strands(), 'Fringes': fringes(), 'ShrubLeaves': shrub_leaves(), 'VineGreen': vine(False)}
    c.update({name: leaves[name] for name in CUTOUTS if name not in c})
    return c


def sheet(cells, columns=8):
    """Lays the pictures out in rows. The last row is filled up with black."""
    cells = cells + [np.zeros_like(cells[0])] * (-len(cells) % columns)
    return Image.fromarray(np.concatenate([np.concatenate(cells[i:i + columns], 1) for i in range(0, len(cells), columns)], 0))


def main():
    os.makedirs(OUT, exist_ok=True)
    repeated, shown = surfaces(), pictures()
    cells = []
    for name in SURFACES:
        if name in shown:
            cells.append(np.asarray(Image.fromarray(np.clip(shown[name], 0, 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS)))
        else:
            cells.append(village.neutral(np.asarray(repeated[name], float)))
    sheet(cells).save(os.path.join(OUT, 'surfaces.webp'), quality=88, method=5)
    drawn = cutouts()
    cells = []
    for name in CUTOUTS:
        rgb, alpha = settle(drawn[name])
        cells += [rgb, np.repeat(alpha[..., None], 3, 2)]
    sheet(cells).save(os.path.join(OUT, 'cutouts.webp'), quality=88, method=5)
    print(f'{len(SURFACES)} surfaces, {len(CUTOUTS)} cut-outs')


if __name__ == '__main__':
    main()
