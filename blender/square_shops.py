"""Shopfronts and house doors for the ground floors around the square and along its streets.

Models lie with the wall of the house at z = 0 and face -Z. A shopfront is two windows of the house
wide (WIDTH), a door one. The game puts them on every house wall that faces the pedestrian area, see
src/world/Shopfronts.ts.

What is behind the glass, and the lettering, is painted into one picture for all shops
(`shop_picture`). Shop names are plain Polish words for the trade, not real businesses.
"""

import math
import os
import random
from typing import NamedTuple

import bpy

import carkit
from carkit import Vehicle, lerp
from square_models import finish, two_sided

WIDTH, HEIGHT = 4.75, 3.1
# The glazing between the pillars, painted 1 : 1 from its lower left corner
GLASS_W, GLASS_Y, GLASS_H = 4.3, 0.1, 2.15
SIGN_W, SIGN_H = 4.2, 0.525

# Picture: six rows of signs, then a strip with boards, then three rows of windows. The two columns
# on the right repeat the signs with a second name for each shop; the game picks one of the two.
PICTURE_W, PICTURE_H = 2048, 1280
SIGN_PX, SHOW_PX, BOARD_PX = (512, 64), (512, 256), (80, 120)
BOARDS_TOP, SHOWS_TOP = 384, 512

COLOURS = {
    'ShopWood': (0x6B4630, 0.7, 0.0),
    'ShopDark': (0x34383C, 0.6, 0.0),
    'ShopWhite': (0xEDEAE2, 0.7, 0.0),
    'ShopGreen': (0x2F5E4A, 0.7, 0.0),
    'ShopBlue': (0x31536F, 0.7, 0.0),
    'ShopWine': (0x6E2A33, 0.7, 0.0),
    'ShopCream': (0xDCCFB2, 0.7, 0.0),
    'CanvasGreen': (0x3E7F57, 0.9, 0.0),
    'CanvasBlue': (0x3E76A8, 0.9, 0.0),
    'CanvasPink': (0xE58FA6, 0.9, 0.0),
    'Flower1': (0xE2465A, 0.9, 0.0),
    'Flower2': (0xF4C542, 0.9, 0.0),
    'Flower3': (0xF2EEF5, 0.9, 0.0),
    'Flower4': (0xA66BC4, 0.9, 0.0),
    'Zinc': (0x9BA3A7, 0.5, 0.4),
    # Faces that show the picture
    'Shop': (0xFFFFFF, 0.4, 0.0),
}
carkit.PALETTE.update(COLOURS)
carkit.MAT_INDEX.update({name: i for i, name in enumerate(carkit.PALETTE)})


class Shop(NamedTuple):
    name: str
    signs: tuple  # two of (lettering, board, letters)
    frame: str
    face: str
    door: float  # metres from the viewer's left edge of the glass
    awning: tuple = ()
    extra: str = ''


SHOPS = [
    Shop('Bakery', (('PIEKARNIA', '#5a3a22', '#f6dfb0'), ('CHLEB I BUŁKI', '#efe0c0', '#5a3a22')), 'ShopWood', 'serif', 3.2,
         ('Canvas', 'CanvasRed'), 'board'),
    Shop('Florist', (('KWIATY', '#26503d', '#f3f0e2'), ('KWIACIARNIA', '#f3f0e2', '#2f6b4d')), 'ShopGreen', 'serif', 0.1,
         ('Canvas', 'CanvasGreen'), 'buckets'),
    Shop('Pharmacy', (('APTEKA', '#f3f5f1', '#1f7a4a'), ('ZIELARNIA', '#1f7a4a', '#f3f5f1')), 'ShopWhite', 'sans', 1.65, (), 'cross'),
    Shop('Books', (('KSIĘGARNIA', '#24435c', '#efe3c4'), ('ANTYKWARIAT', '#4a2c22', '#e3c98d')), 'ShopBlue', 'serif', 3.2, (), 'lamps'),
    Shop('Boutique', (('BUTIK', '#2b2d30', '#f2f0ec'), ('MODA', '#efe9e1', '#2b2d30')), 'ShopDark', 'sans', 1.65),
    Shop('Cafe', (('KAWIARNIA', '#3a2b22', '#f4e6cb'), ('HERBACIARNIA', '#2f4a3a', '#f0dfae')), 'ShopDark', 'serif', 0.1,
         ('CanvasGreen', 'CanvasGreen'), 'board'),
    Shop('Optician', (('OPTYK', '#1f5f8f', '#ffffff'), ('OKULARY', '#f4f6f7', '#1f5f8f')), 'ShopWhite', 'sans', 3.2),
    Shop('IceCream', (('LODY', '#f7d9df', '#a33a5c'), ('LODY I GOFRY', '#fdf3d8', '#c0563f')), 'ShopCream', 'sans', 0.1,
         ('Canvas', 'CanvasPink'), 'board'),
    Shop('Shoes', (('OBUWIE', '#5b2029', '#f5ead8'), ('BUTY', '#efe4cf', '#5b2029')), 'ShopWine', 'serif', 1.65, (), 'lamps'),
    Shop('Watches', (('ZEGARMISTRZ', '#1f2a24', '#dcbf78'), ('JUBILER', '#3a2130', '#e6cf96')), 'ShopWood', 'serif', 3.2),
    Shop('Barber', (('FRYZJER', '#f1efe9', '#27405c'), ('SALON FRYZJERSKI', '#27405c', '#f1efe9')), 'ShopBlue', 'sans', 0.1,
         ('Canvas', 'CanvasBlue'), 'pole'),
    Shop('Pastry', (('CUKIERNIA', '#efe2c8', '#7a3b2e'), ('TORTY I CIASTA', '#7a3b2e', '#f6e7cd')), 'ShopCream', 'serif', 3.2,
         ('CanvasRed', 'CanvasRed'), 'lamps'),
]
DOOR_W = 1.0

FONTS = {
    'serif': ['DejaVuSerif-Bold.ttf', 'georgiab.ttf', 'Georgia Bold.ttf'],
    'sans': ['Inter-Bold.otf', 'Inter-Bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf'],
}


def font(face, size):
    from PIL import ImageFont
    for name in FONTS[face] + [os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts', 'Inter.woff2')]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


# -- the picture ---------------------------------------------------------------------------------


class Show:
    """A shop window to paint in metres, y up from the lower edge of the glass."""
    FINE = 3

    def __init__(self, back, floor):
        from PIL import Image, ImageDraw
        self.w, self.h = SHOW_PX[0] * self.FINE, SHOW_PX[1] * self.FINE
        self.image = Image.new('RGB', (self.w, self.h), back)
        self.draw = ImageDraw.Draw(self.image)
        self.rect(0, 0, GLASS_W, 0.5, floor)

    def px(self, x, y):
        return x / GLASS_W * self.w, (1 - y / GLASS_H) * self.h

    def rect(self, x, y, w, h, colour):
        (x0, y0), (x1, y1) = self.px(x, y + h), self.px(x + w, y)
        self.draw.rectangle((x0, y0, x1, y1), fill=colour)

    def oval(self, x, y, rx, ry, colour):
        (x0, y0), (x1, y1) = self.px(x - rx, y + ry), self.px(x + rx, y - ry)
        self.draw.ellipse((x0, y0, x1, y1), fill=colour)

    def poly(self, points, colour):
        self.draw.polygon([self.px(*p) for p in points], fill=colour)

    def line(self, points, width, colour):
        self.draw.line([self.px(*p) for p in points], fill=colour, width=max(1, round(width / GLASS_W * self.w)), joint='curve')

    def text(self, x, y, body, size, colour, face='sans'):
        self.draw.text(self.px(x, y), body, font=font(face, round(size / GLASS_H * self.h)), fill=colour, anchor='mm')

    def shelf(self, x, y, w, colour='#8a6a4a'):
        self.rect(x, y - 0.04, w, 0.04, colour)
        self.rect(x, y - 0.07, w, 0.03, '#2a2019')

    def done(self, door):
        """Depth, light from the ceiling and reflections in the glass."""
        import numpy as np
        from PIL import Image
        a = np.asarray(self.image, np.float32) / 255
        yy, xx = np.meshgrid(np.linspace(1, 0, self.h), np.linspace(0, GLASS_W, self.w), indexing='ij')
        a = a * (0.62 + 0.42 * yy ** 1.5)[..., None]
        # The door leads into the shop, where it is darker
        a[(xx > door) & (xx < door + DOOR_W)] *= 0.62
        streak = np.clip(1 - np.abs((xx + yy * 1.1) % 2.3 - 1.1) / 0.32, 0, 1) * 0.5 + np.clip(1 - np.abs((xx + yy * 1.1) % 2.3 - 1.65) / 0.09, 0, 1) * 0.5
        a = a * 0.93 + np.array([0.6, 0.74, 0.86]) * (0.035 + 0.075 * streak * (0.4 + 0.6 * yy))[..., None]
        out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        return out.resize(SHOW_PX, Image.LANCZOS)


def bakery(s, x0, x1, rng):
    crust = ['#b8732f', '#c98a3f', '#a8622a', '#d39a50']
    for y in (0.52, 0.98, 1.42):
        s.shelf(x0, y, x1 - x0, '#a87c4f')
        x = x0 + 0.16
        while x < x1 - 0.3:
            r = rng.uniform(0.1, 0.16)
            c = rng.choice(crust)
            s.oval(x + r, y + r * 0.55, r, r * 0.62, c)
            for k in (-0.4, 0, 0.4):
                s.line([(x + r + k * r - 0.02, y + r * 0.5), (x + r + k * r + 0.03, y + r * 0.95)], 0.014, '#edd09a')
            x += 2 * r + rng.uniform(0.02, 0.06)
    for i in range(7):
        x = x0 + 0.3 + i * 0.07
        s.line([(x, 0.2), (x + 0.1 - i * 0.02, 0.95)], 0.055, rng.choice(crust))
    s.poly([(x0 + 0.18, 0.5), (x0 + 0.9, 0.5), (x0 + 0.82, 0.15), (x0 + 0.26, 0.15)], '#7d5a38')
    s.text((x0 + x1) / 2, 1.88, 'świeży chleb', 0.17, '#f5e3bd', 'serif')


def florist(s, x0, x1, rng):
    blooms = ['#e2465a', '#f4c542', '#f3eef6', '#a66bc4', '#f08a3c', '#e98bb0', '#ffffff']
    for y, n, size in ((1.12, 6, 0.2), (0.5, 5, 0.27)):
        s.shelf(x0, y, x1 - x0, '#6b7a5a')
        for i in range(n):
            x = lerp(x0 + 0.28, x1 - 0.28, i / (n - 1))
            c = rng.sample(blooms, 2)
            for _ in range(26):
                a, r = rng.uniform(0, math.pi), rng.uniform(0.2, 1.1) * size
                s.line([(x, y + 0.16), (x + r * math.cos(a), y + 0.24 + r * math.sin(a))], 0.018, rng.choice(['#3f7a3a', '#2f6330', '#5a9447']))
            for _ in range(24):
                a, r = rng.uniform(0, math.pi), rng.uniform(0.3, 1.1) * size
                q = rng.uniform(0.03, 0.055)
                s.oval(x + r * math.cos(a), y + 0.26 + r * math.sin(a), q, q, rng.choice(c))
            s.poly([(x - 0.13, y + 0.24), (x + 0.13, y + 0.24), (x + 0.1, y), (x - 0.1, y)], rng.choice(['#aab2b5', '#c8b79a', '#8c5a3e']))
    for x in (x0 + 0.5, (x0 + x1) / 2, x1 - 0.5):
        for _ in range(40):
            s.oval(x + rng.gauss(0, 0.16), 1.98 - abs(rng.gauss(0, 0.12)), 0.035, 0.04, rng.choice(['#3f7a3a', '#5a9447', '#6da553', '#e98bb0']))


def pharmacy(s, x0, x1, rng):
    for a, b in ((x0, x0 + 1.5), (x0 + 1.65 + DOOR_W, x1)):
        for y in (0.55, 0.92, 1.29, 1.66):
            s.shelf(a + 0.05, y, b - a - 0.1, '#d9dedb')
            x = a + 0.08
            while x < b - 0.22:
                w, h = rng.uniform(0.07, 0.16), rng.uniform(0.13, 0.25)
                s.rect(x, y, w, h, '#fafafa')
                s.rect(x, y + h * rng.uniform(0.2, 0.55), w, h * 0.25, rng.choice(['#2d8a57', '#3a7fc1', '#d9534a', '#e8a53a', '#5fb7b0']))
                x += w + rng.uniform(0.01, 0.04)


def books(s, x0, x1, rng):
    spines = ['#a33a34', '#2f5d86', '#d8b45a', '#3f7355', '#ece2cc', '#5a4776', '#c8713a', '#2b2f36', '#86a9b8']
    for y in (0.98, 1.36, 1.74):
        s.shelf(x0, y, x1 - x0, '#6e4c33')
        x = x0 + 0.05
        while x < x1 - 0.08:
            w, h = rng.uniform(0.03, 0.065), rng.uniform(0.2, 0.3)
            c = rng.choice(spines)
            s.rect(x, y, w, h, c)
            s.rect(x, y + h * 0.7, w, 0.02, '#e9d9a8' if c != '#ece2cc' else '#8a3a30')
            x += w + 0.004
    s.rect(x0, 0.12, x1 - x0, 0.42, '#5b3d29')
    x = x0 + 0.15
    while x < x1 - 0.35:
        c, w = rng.choice(spines), rng.uniform(0.2, 0.28)
        s.poly([(x, 0.54), (x + w, 0.54), (x + w + 0.03, 0.88), (x + 0.03, 0.88)], c)
        s.rect(x + 0.06, 0.74, w - 0.09, 0.03, '#f3ead2')
        s.rect(x + 0.06, 0.68, w - 0.13, 0.02, '#f3ead2')
        x += w + rng.uniform(0.07, 0.14)


def mannequin(s, x, dress, rng, coat=False):
    s.rect(x - 0.012, 0.45, 0.024, 0.4, '#8d9296')
    s.oval(x, 0.45, 0.16, 0.03, '#6d7276')
    s.poly([(x - 0.09, 1.52), (x + 0.09, 1.52), (x + 0.2, 1.46), (x + 0.24, 1.02), (x + 0.18, 1.0), (x + 0.13, 1.3), (x + 0.11, 1.12),
            (x + (0.2 if coat else 0.27), 0.66), (x - (0.2 if coat else 0.27), 0.66), (x - 0.11, 1.12), (x - 0.13, 1.3), (x - 0.18, 1.0), (x - 0.24, 1.02),
            (x - 0.2, 1.46)], dress)
    if coat:
        s.line([(x, 1.5), (x, 0.68)], 0.015, '#1f1f22')
    s.rect(x - 0.12, 1.1, 0.24, 0.035, '#2a2522')
    s.rect(x - 0.03, 1.5, 0.06, 0.1, '#e7d8c8')
    s.oval(x, 1.68, 0.075, 0.105, '#e7d8c8')


def boutique(s, x0, x1, rng):
    dresses = rng.sample(['#b8344a', '#2f6f86', '#e0b04a', '#e9e4da', '#6d4a86', '#3b6b4c'], 2)
    s.rect(x0, 0.5, x1 - x0, 1.6, '#cfc6ba')
    mannequin(s, x0 + 0.38, dresses[0], rng)
    mannequin(s, x0 + 0.98, dresses[1], rng, coat=True)
    s.rect(x0 + 1.24, 0.5, 0.26, 0.28, '#f1eee8')
    s.poly([(x0 + 1.27, 0.78), (x0 + 1.47, 0.78), (x0 + 1.44, 0.95), (x0 + 1.3, 0.95)], '#8a3b2f')
    # Right of the door: a rail of clothes and bags
    r = x0 + 1.65 + DOOR_W + 0.1
    s.line([(r, 1.72), (r + 1.35, 1.72)], 0.025, '#4a4d50')
    x = r + 0.06
    while x < r + 1.25:
        w = rng.uniform(0.07, 0.12)
        s.poly([(x, 1.66), (x + w, 1.66), (x + w + 0.02, rng.uniform(0.85, 1.05)), (x - 0.02, 0.92)],
               rng.choice(['#b8344a', '#2f6f86', '#e0b04a', '#e9e4da', '#6d4a86', '#3b6b4c', '#2c3038', '#c98f6a']))
        x += w + 0.015
    for i, c in enumerate(('#c79a5b', '#2c3038', '#9c3d46')):
        bx = r + 0.25 + i * 0.42
        s.poly([(bx - 0.13, 0.52), (bx + 0.13, 0.52), (bx + 0.1, 0.72), (bx - 0.1, 0.72)], c)
        s.line([(bx - 0.06, 0.72), (bx - 0.03, 0.82), (bx + 0.03, 0.82), (bx + 0.06, 0.72)], 0.016, c)


def cafe(s, x0, x1, rng):
    s.rect(x0, 0.5, x1 - x0, 1.65, '#6b4a35')
    s.rect(x0 + 1.75, 1.05, 1.25, 0.75, '#22262a')
    for i in range(5):
        s.rect(x0 + 1.84, 1.65 - i * 0.12, rng.uniform(0.45, 0.7), 0.025, '#e8e2d2')
        s.rect(x0 + 2.78, 1.65 - i * 0.12, 0.13, 0.025, '#e8e2d2')
    s.rect(x0 + 1.65, 0.3, 1.45, 0.58, '#8a5e3c')
    s.rect(x0 + 1.65, 0.86, 1.45, 0.05, '#d9c7a5')
    s.rect(x0 + 1.85, 0.91, 0.36, 0.26, '#b9c0c4')
    s.rect(x0 + 1.9, 0.98, 0.26, 0.05, '#3a3f43')
    for x, c, h in ((x0 + 0.42, '#355c7d', '#3b2a20'), (x0 + 1.22, '#b04a4f', '#c69a5a')):
        s.poly([(x - 0.2, 0.5), (x + 0.2, 0.5), (x + 0.17, 1.06), (x + 0.06, 1.13), (x - 0.06, 1.13), (x - 0.17, 1.06)], c)
        s.oval(x, 1.24, 0.095, 0.12, '#e2b391')
        s.oval(x, 1.3, 0.105, 0.08, h)
    s.rect(x0 + 0.55, 0.78, 0.52, 0.04, '#d9c7a5')
    s.rect(x0 + 0.79, 0.4, 0.04, 0.4, '#2a2d30')
    for x in (x0 + 0.68, x0 + 0.93):
        s.rect(x - 0.035, 0.82, 0.07, 0.06, '#f4f1ea')
    for x in (x0 + 0.35, x0 + 0.95, x0 + 1.55, x0 + 2.25):
        s.line([(x, 2.15), (x, 1.9)], 0.012, '#1c1c1c')
        s.oval(x, 1.86, 0.1, 0.07, '#ffdf9a')


def optician(s, x0, x1, rng):
    s.rect(x0, 0.5, x1 - x0, 1.6, '#dfe8ec')
    s.rect(x0 + 0.12, 0.72, 0.62, 1.12, '#ffffff')
    for i, (body, size) in enumerate((('E', 0.26), ('F P', 0.18), ('T O Z', 0.13), ('L P E D', 0.1), ('P E C F D', 0.07))):
        s.text(x0 + 0.43, 1.66 - (0, 0.27, 0.49, 0.66, 0.79)[i], body, size, '#22262a')
    for y in (0.62, 0.95, 1.28, 1.61):
        s.shelf(x0 + 0.95, y, x1 - x0 - 1.1, '#aab8c0')
        for i in range(6):
            x, c = x0 + 1.12 + i * 0.32, rng.choice(['#1f2326', '#7a3b2e', '#2f5d86', '#a88540', '#5a2f4f'])
            for d in (-0.06, 0.06):
                s.oval(x + d, y + 0.1, 0.052, 0.042, c)
                s.oval(x + d, y + 0.1, 0.036, 0.027, '#cfe3ec')
            s.line([(x - 0.02, y + 0.115), (x + 0.02, y + 0.115)], 0.013, c)


def ice_cream(s, x0, x1, rng):
    s.rect(x0, 0.5, x1 - x0, 1.65, '#f6e3e2')
    for i in range(12):
        if i % 2:
            s.rect(x0 + (x1 - x0) * i / 12, 0.9, (x1 - x0) / 12, 1.25, '#f3cfd6')
    flavours = ['#f6efdc', '#7a4a30', '#e9808f', '#9fcf9a', '#f0c45e', '#b98ac9', '#f4a36c', '#fbfbf7']
    s.rect(x0 + 0.1, 0.12, x1 - x0 - 0.2, 0.62, '#ffffff')
    s.rect(x0 + 0.1, 0.42, x1 - x0 - 0.2, 0.06, '#e58fa6')
    for i, c in enumerate(flavours):
        x = lerp(x0 + 0.32, x1 - 0.32, i / 7)
        s.oval(x, 0.78, 0.15, 0.1, c)
        s.oval(x + 0.04, 0.84, 0.09, 0.06, c)
        s.rect(x - 0.16, 0.7, 0.32, 0.05, '#c3cacd')
    for x, tones in ((x0 + 0.6, ('#e9808f', '#f6efdc', '#7a4a30')), (x1 - 0.6, ('#9fcf9a', '#f0c45e', '#e9808f'))):
        s.poly([(x - 0.15, 1.4), (x + 0.15, 1.4), (x, 0.98)], '#d9a45e')
        for (dx, dy), c in zip(((-0.09, 1.47), (0.09, 1.47), (0, 1.62)), tones):
            s.oval(x + dx, dy, 0.12, 0.115, c)
    s.text((x0 + x1) / 2, 1.42, '8 smaków', 0.2, '#a33a5c', 'serif')


def shoes(s, x0, x1, rng):
    tones = ['#7a3f24', '#1f2023', '#a8342f', '#c79a5b', '#e8e4da', '#355c7d', '#4a5b3a']
    for a, b in ((x0, x0 + 1.5), (x0 + 1.65 + DOOR_W, x1)):
        s.rect(a, 0.5, b - a, 1.6, '#d8c8ae')
        for k, y in enumerate((0.52, 0.86, 1.2, 1.54)):
            s.shelf(a + 0.05, y, b - a - 0.1, '#8b6a48')
            for i in range(4):
                x, c, tall = a + 0.12 + i * 0.35, rng.choice(tones), rng.random() < 0.35
                top = 0.24 if tall else 0.12
                s.poly([(x, y + 0.02), (x + 0.25, y + 0.02), (x + 0.26, y + 0.055), (x + 0.2, y + 0.085), (x + 0.1, y + 0.1), (x + 0.085, y + top),
                        (x, y + top)], c)
                s.rect(x, y, 0.26, 0.022, '#1a1714')


def watches(s, x0, x1, rng):
    s.rect(x0, 0.5, x1 - x0, 1.6, '#3f4f45')
    dials = [(0.42, 1.52, 0.26), (1.02, 1.66, 0.17), (1.5, 1.44, 0.22), (2.02, 1.68, 0.16), (2.55, 1.48, 0.25), (0.98, 1.24, 0.13), (2.02, 1.28, 0.14)]
    for dx, y, r in dials:
        x = x0 + dx
        s.oval(x, y, r, r, rng.choice(['#6e4a2c', '#b48a3f', '#2a2523', '#8d9296']))
        s.oval(x, y, r * 0.84, r * 0.84, '#f7f3e6')
        for k in range(12):
            a = math.tau * k / 12
            s.line([(x + r * 0.66 * math.sin(a), y + r * 0.66 * math.cos(a)), (x + r * 0.78 * math.sin(a), y + r * 0.78 * math.cos(a))], 0.012, '#2a2523')
        for a, l in ((rng.uniform(0, math.tau), 0.42), (rng.uniform(0, math.tau), 0.64)):
            s.line([(x, y), (x + r * l * math.sin(a), y + r * l * math.cos(a))], 0.018, '#1a1816')
    s.rect(x0, 0.3, x1 - x0, 0.42, '#23362d')
    for i in range(9):
        x = lerp(x0 + 0.2, x1 - 0.2, i / 8)
        s.rect(x - 0.09, 0.72, 0.18, 0.12, '#e8dfc8')
        s.line([(x, 0.74), (x, 0.92)], 0.035, rng.choice(['#5a3a26', '#1f2023', '#c9b06a']))
        s.oval(x, 0.84, 0.045, 0.045, '#d7b960')
        s.oval(x, 0.84, 0.03, 0.03, '#fbf8ee')


def barber(s, x0, x1, rng):
    s.rect(x0, 0.5, x1 - x0, 1.65, '#b9c6cc')
    for i in range(3):
        x = x0 + 0.52 + i * 1.02
        s.rect(x - 0.33, 0.95, 0.66, 0.85, '#f2f2ee')
        s.rect(x - 0.28, 1.0, 0.56, 0.75, '#dcecf3')
        s.poly([(x - 0.28, 1.35), (x + 0.06, 1.75), (x + 0.2, 1.75), (x - 0.28, 1.18)], '#f3fafc')
        s.oval(x, 1.9, 0.2, 0.05, '#fff1c4')
        s.rect(x - 0.2, 0.62, 0.4, 0.4, '#27313a')
        s.rect(x - 0.25, 0.52, 0.5, 0.13, '#36434e')
        s.rect(x - 0.03, 0.2, 0.06, 0.34, '#9aa3a8')
        s.oval(x, 0.2, 0.18, 0.035, '#7e878c')
        for k in range(3):
            s.rect(x + 0.24 + k * 0.05, 0.95, 0.035, rng.uniform(0.1, 0.17), rng.choice(['#c0563f', '#3a7fc1', '#e8d9a0', '#4c8a63']))


def pastry(s, x0, x1, rng):
    s.rect(x0, 0.5, x1 - x0, 1.65, '#f3e4cf')
    icing = ['#f7efe4', '#e98bb0', '#7a4a30', '#f3d27a', '#b9d9a4', '#c94f5a']
    for y, xs in ((0.52, (0.45, 1.5, 2.55)), (1.22, (0.4, 1.12, 1.85, 2.6))):
        s.shelf(x0, y, x1 - x0, '#c9a77e')
        for dx in xs:
            x = x0 + dx
            s.rect(x - 0.02, y, 0.04, 0.12, '#d9dde0')
            s.oval(x, y + 0.12, 0.27, 0.025, '#eef1f2')
            tiers, top = (3 if y < 1 else 1), y + 0.13
            for t in range(tiers):
                r, h, c = 0.22 - t * 0.065, 0.13 if tiers > 1 else 0.17, rng.choice(icing)
                s.rect(x - r, top, 2 * r, h, c)
                for k in range(7):
                    s.oval(x - r + 2 * r * (k + 0.5) / 7, top + h, r / 7, 0.022, '#fffaf0')
                top += h
            for k in range(3):
                s.oval(x + (k - 1) * 0.05, top + 0.035, 0.028, 0.028, '#b3202c')
    s.text((x0 + x1) / 2, 1.93, 'torty · ciasta', 0.16, '#7a3b2e', 'serif')


WINDOWS = {'Bakery': (bakery, '#8a5a34', '#4a2f1c'), 'Florist': (florist, '#93a585', '#4d5a42'), 'Pharmacy': (pharmacy, '#d5e4dc', '#a9bdb2'),
           'Books': (books, '#4a3427', '#36241a'), 'Boutique': (boutique, '#cfc6ba', '#8d8478'), 'Cafe': (cafe, '#6b4a35', '#3b281c'),
           'Optician': (optician, '#dfe8ec', '#a7b6be'), 'IceCream': (ice_cream, '#f6e3e2', '#d9b7ba'), 'Shoes': (shoes, '#a8977c', '#6b5842'),
           'Watches': (watches, '#3f4f45', '#22302a'), 'Barber': (barber, '#b9c6cc', '#77858c'), 'Pastry': (pastry, '#f3e4cf', '#c2a582')}
BOARDS = {'Bakery': ('Chleb', 'na', 'zakwasie'), 'Cafe': ('Kawa', '+', 'ciasto'), 'IceCream': ('Lody', 'i', 'gofry')}


def paint_sign(sign, face):
    from PIL import Image, ImageDraw
    lettering, board, letters = sign
    fine = 4
    w, h = SIGN_PX[0] * fine, SIGN_PX[1] * fine
    img = Image.new('RGB', (w, h), board)
    draw = ImageDraw.Draw(img)
    draw.rectangle((10, 10, w - 11, h - 11), outline=letters, width=5)
    size = round(h * 0.62)
    if face == 'sans':
        lettering = '\u200a'.join(lettering)
    while draw.textlength(lettering, font=font(face, size)) > w * 0.8:
        size -= 4
    draw.text((w / 2, h * 0.5), lettering, font=font(face, size), fill=letters, anchor='mm')
    x = draw.textlength(lettering, font=font(face, size)) / 2 + h * 0.45
    for side in (1, -1):
        cx, r = w / 2 + side * x, h * 0.09
        draw.polygon([(cx - r, h / 2), (cx, h / 2 - r), (cx + r, h / 2), (cx, h / 2 + r)], fill=letters)
    return img.resize(SIGN_PX, Image.LANCZOS)


def paint_board(lines):
    from PIL import Image, ImageDraw
    fine = 4
    w, h = BOARD_PX[0] * fine, BOARD_PX[1] * fine
    img = Image.new('RGB', (w, h), '#23292b')
    draw = ImageDraw.Draw(img)
    for k, line in enumerate(lines):
        size = 84
        while draw.textlength(line, font=font('serif', size)) > w * 0.84:
            size -= 4
        draw.text((w / 2, h * (0.2 + 0.2 * k)), line, font=font('serif', size), fill=('#f4e6cb', '#e9a9b8', '#cfe6d2')[k], anchor='mm')
    draw.line((w * 0.2, h * 0.76, w * 0.8, h * 0.76), fill='#f4e6cb', width=5)
    draw.ellipse((w * 0.4, h * 0.81, w * 0.6, h * 0.93), outline='#e9a9b8', width=6)
    return img.resize(BOARD_PX, Image.LANCZOS)


def paint_window(shop, rng):
    paint, back, floor = WINDOWS[shop.name]
    show, door = Show(back, floor), shop.door
    left, right = (door + DOOR_W + 0.05, GLASS_W - 0.05) if door < 1 else (0.05, door - 0.05) if door > 2 else (0.1, GLASS_W - 0.1)
    # Through the door: the shop floor and a counter
    show.rect(door, 0, DOOR_W, GLASS_H, back)
    show.poly([(door, 0), (door + DOOR_W, 0), (door + DOOR_W * 0.8, 0.8), (door + DOOR_W * 0.2, 0.8)], floor)
    show.rect(door + 0.2, 0.8, 0.6, 0.35, '#7a6350')
    paint(show, left, right, rng)
    show.rect(door + 0.33, 1.36, 0.34, 0.14, '#f7f3e6')
    show.text(door + DOOR_W / 2, 1.43, 'otwarte', 0.085, '#1f7a4a')
    return show.done(door)


def shop_picture(path):
    """All signs, boards and windows in one picture."""
    from PIL import Image
    sheet = Image.new('RGB', (PICTURE_W, PICTURE_H), '#ffffff')
    for i, shop in enumerate(SHOPS):
        x, y, _, _ = sign_place(i)
        for k, sign in enumerate(shop.signs):
            sheet.paste(paint_sign(sign, shop.face), (x + k * PICTURE_W // 2, y))
        sheet.paste(paint_window(shop, random.Random(100 + i)), show_place(i)[:2])
    for name, lines in BOARDS.items():
        sheet.paste(paint_board(lines), board_place(name)[:2])
    sheet.save(path, quality=84, method=6)


def sign_place(i):
    return (i % 2) * SIGN_PX[0], (i // 2) * SIGN_PX[1], *SIGN_PX


def show_place(i):
    return (i % 4) * SHOW_PX[0], SHOWS_TOP + (i // 4) * SHOW_PX[1], *SHOW_PX


def board_place(name):
    return 8 + list(BOARDS).index(name) * (BOARD_PX[0] + 8), BOARDS_TOP + 4, *BOARD_PX


# -- the models ----------------------------------------------------------------------------------


def block(v, x0, x1, y0, y1, z0, z1, mat, bottom=False):
    """Box against the wall: front, sides and top, without the back that nobody sees. z1 is the front."""
    verts = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    faces = [[4, 6, 7, 5], [0, 2, 6, 4], [5, 7, 3, 1], [6, 2, 3, 7]] + ([[0, 4, 5, 1]] if bottom else [])
    v.add(verts, faces, mat, angle=20)


def picture(v, x0, x1, y0, y1, z, place, part=(0, 0, 1, 1), slant=0.0):
    """Upright quad with part (left, bottom, right, top) of one place in the picture. x0 is the
    viewer's left, which is the larger x."""
    px, py, w, h = place
    left, bottom, right, top = part
    u0, u1 = (px + w * left) / PICTURE_W, (px + w * right) / PICTURE_W
    v0, v1 = 1 - (py + h * (1 - bottom)) / PICTURE_H, 1 - (py + h * (1 - top)) / PICTURE_H
    v.add([(x0, y0, z), (x1, y0, z), (x1, y1, z + slant), (x0, y1, z + slant)], [[0, 1, 2, 3]], 'Shop', uvs=[[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])


def awning(v, colours):
    """Striped canvas on two arms, with a short valance."""
    stripes, half = 14, 2.12
    for i in range(stripes):
        x0, x1 = lerp(-half, half, i / stripes), lerp(-half, half, (i + 1) / stripes)
        pts = [(x0, 2.33, -0.27), (x1, 2.33, -0.27), (x1, 2.03, -1.25), (x0, 2.03, -1.25), (x1, 1.86, -1.26), (x0, 1.86, -1.26)]
        two_sided(v, pts, [[0, 1, 2, 3], [3, 2, 4, 5]], colours[i % 2])
    for x in (half - 0.05, -half + 0.05):
        v.tube([(x, 2.1, -0.25), (x, 2.0, -1.24)], 0.012, 'Zinc', segs=4)


def shopfront(index):
    shop = SHOPS[index]
    frame, door, extra = shop.frame, shop.door, shop.extra
    v = Vehicle(f'Shop{shop.name}')
    half = WIDTH / 2
    light = 'ShopWhite' if frame not in ('ShopWhite', 'ShopCream') else 'StoneShade'
    # The foot of everything goes well below the ground, because the streets slope
    for x in (half - 0.115, -half + 0.115):
        block(v, x - 0.115, x + 0.115, -0.9, 2.3, 0, -0.26, frame)
        block(v, x - 0.135, x + 0.135, -0.9, 0.34, 0, -0.29, frame)
        block(v, x - 0.135, x + 0.135, 2.16, 2.3, 0, -0.29, light, bottom=True)
    block(v, -half, half, 2.3, 2.94, 0, -0.28, frame, bottom=True)
    block(v, -half, half, 2.94, 3.02, 0, -0.34, light, bottom=True)
    block(v, -half, half, 3.02, HEIGHT, 0, -0.41, light, bottom=True)
    picture(v, SIGN_W / 2, -SIGN_W / 2, 2.36, 2.36 + SIGN_H, -0.287, sign_place(index))

    def at(x):
        """Metres from the viewer's left edge of the glass, as in the picture."""
        return GLASS_W / 2 - x

    def pane(x0, x1, y0, y1, z=-0.15):
        picture(v, at(x0), at(x1), y0, y1, z, show_place(index),
                (x0 / GLASS_W, (y0 - GLASS_Y) / GLASS_H, x1 / GLASS_W, (y1 - GLASS_Y) / GLASS_H))

    top = GLASS_Y + GLASS_H + 0.05
    for x0, x1 in ((0, door), (door + DOOR_W, GLASS_W)):
        if x1 - x0 < 0.3:
            block(v, at(x1), at(x0), -0.9, top, 0, -0.2, frame)
            continue
        block(v, at(x1), at(x0), -0.9, 0.5, 0, -0.2, frame)
        block(v, at(x1) + 0.12, at(x0) - 0.12, 0.14, 0.42, 0, -0.215, light if frame == 'ShopDark' else frame)
        block(v, at(x1), at(x0), 0.5, 0.56, 0, -0.25, light)
        pane(x0, x1, 0.56, top - 0.05)
        block(v, at(x1), at(x0), top - 0.06, top, 0, -0.2, frame, bottom=True)
        parts = max(1, round((x1 - x0) / 1.4))
        for k in range(parts + 1):
            x = at(lerp(x0 + 0.03, x1 - 0.03, k / parts))
            block(v, x - 0.03, x + 0.03, 0.56, top - 0.06, 0, -0.2, frame)
    # Door: glass in a frame, set back a little, behind a stone step
    d0, d1 = at(door + DOOR_W), at(door)
    pane(door, door + DOOR_W, 0.12, top - 0.05, -0.135)
    for x in (d0, d1 - 0.09):
        block(v, x, x + 0.09, 0.03, top - 0.06, 0, -0.175, frame)
    block(v, d0, d1, 0.03, 0.3, 0, -0.17, frame)
    block(v, d0, d1, 1.98, 2.05, 0, -0.17, frame, bottom=True)
    block(v, d0, d1, top - 0.06, top, 0, -0.2, frame, bottom=True)
    block(v, d0 - 0.05, d1 + 0.05, -0.9, 0.05, 0, -0.46, 'StoneShade')
    v.tube([(d0 + 0.14, 0.95, -0.17), (d0 + 0.14, 0.97, -0.22), (d0 + 0.14, 1.28, -0.22), (d0 + 0.14, 1.3, -0.17)], 0.014, 'Brass', segs=4)

    if shop.awning:
        awning(v, shop.awning)
    if extra == 'lamps':
        for x in (-1.5, 0, 1.5):
            v.tube([(x, 3.0, -0.3), (x, 3.16, -0.5), (x, 3.12, -0.66), (x, 3.03, -0.68)], 0.012, 'Iron', segs=4)
            v.lathe([(0.02, 3.05), (0.09, 2.96), (0.075, 2.965), (0, 3.03)], ['Iron', 'Iron', 'Canvas'], centre=(x, 0, -0.68), axis='y', segs=8)
    elif extra == 'board':
        x, z = at(door + (1.75 if door < 1 else -0.75)), -0.85
        lean = math.degrees(math.atan2(0.2, 0.9))
        for side in (1, -1):
            v.box((x, 0.47, z + 0.1 * side), (0.6, 0.92, 0.025), 'ShopWood', bevel=0, rot=(-lean * side, 0, 0))
        picture(v, x + 0.265, x - 0.265, 0.1, 0.88, z - 0.2 * 0.91 - 0.02, board_place(shop.name), slant=0.2 * 0.867)
    elif extra == 'buckets':
        rng = random.Random(6)
        for i in range(5):
            x, z = at(1.5 + i * 0.52), -0.62 - 0.22 * (i % 2)
            v.lathe([(0.0, 0.02), (0.1, 0.0), (0.135, 0.3), (0.115, 0.3), (0, 0.24)], ['Zinc', 'Zinc', 'Zinc', 'Soil'], centre=(x, 0, z), axis='y', segs=9)
            colour = f'Flower{i % 4 + 1}'
            for k in range(6):
                a, r = k * 2.4, 0.05 + 0.13 * math.sqrt(k / 6)
                px, pz, py = x + r * math.cos(a), z + r * math.sin(a), 0.52 - 0.6 * r + rng.uniform(-0.03, 0.03)
                v.tube([(x + 0.3 * (px - x), 0.26, z + 0.3 * (pz - z)), (px, py, pz)], 0.012, 'Juniper', segs=3)
                v.lathe([(0, py - 0.03), (0.055, py + 0.01), (0.03, py + 0.045), (0, py + 0.05)], colour, centre=(px, 0, pz), axis='y', segs=5)
    elif extra == 'cross':
        x, z = half - 0.1, -0.75
        v.tube([(x, 2.62, -0.2), (x, 2.62, -0.8)], 0.018, 'Iron', segs=4)
        for size in ((0.09, 0.62, 0.2), (0.09, 0.2, 0.62)):
            v.box((x, 2.55, z), size, 'CanvasGreen', bevel=0)
    elif extra == 'pole':
        x, z = half - 0.1, -0.42
        v.tube([(x, 1.65, -0.2), (x, 1.65, z), (x, 1.7, z)], 0.02, 'Iron', segs=4)
        segs, rows = 8, 8
        verts = [(x + 0.06 * math.cos(math.tau * i / segs), 1.7 + 0.5 * r / rows, z + 0.06 * math.sin(math.tau * i / segs))
                 for r in range(rows + 1) for i in range(segs)]
        faces, mats = [], []
        for r in range(rows):
            for i in range(segs):
                k = (i + 1) % segs
                faces.append([r * segs + i, (r + 1) * segs + i, (r + 1) * segs + k, r * segs + k])
                mats.append(('CanvasRed', 'Canvas', 'CanvasBlue', 'Canvas')[(i + r) // 2 % 4])
        v.add(verts, faces, mats, angle=60)
        for y in (1.68, 2.2):
            v.lathe([(0, y), (0.07, y), (0.07, y + 0.05), (0, y + 0.08)], 'Zinc', centre=(x, 0, z), axis='y', segs=8)
    return finish(v, own=('Shop',), ao=0.55, samples=24)


def house_door(name, leaf, surround='Stone'):
    """Front door of a tenement: two panelled leaves under a fanlight, stone surround and a step."""
    v = Vehicle(name)
    for x in (0.86, -0.86):
        block(v, x - 0.16, x + 0.16, -0.9, 2.62, 0, -0.24, surround)
        block(v, x - 0.18, x + 0.18, -0.9, 0.4, 0, -0.28, surround)
    block(v, -1.02, 1.02, 2.62, 2.88, 0, -0.26, surround, bottom=True)
    block(v, -1.12, 1.12, 2.88, 3.0, 0, -0.36, surround, bottom=True)
    block(v, -0.14, 0.14, 2.56, 2.94, 0, -0.33, surround, bottom=True)
    block(v, -0.95, 0.95, -0.9, 0.12, 0, -0.55, 'StoneShade')
    block(v, -0.7, 0.7, 0.12, 2.62, 0, -0.13, leaf)
    for side in (1, -1):
        for y0, y1 in ((0.3, 0.95), (1.1, 1.95)):
            block(v, side * 0.36 - 0.24, side * 0.36 + 0.24, y0, y1, 0, -0.155, leaf, bottom=True)
            block(v, side * 0.36 - 0.16, side * 0.36 + 0.16, y0 + 0.09, y1 - 0.09, 0, -0.17, leaf, bottom=True)
        block(v, side * 0.34 - 0.29, side * 0.34 + 0.29, 2.18, 2.54, 0, -0.14, 'Glass')
    block(v, -0.7, 0.7, 2.06, 2.14, 0, -0.18, leaf, bottom=True)
    block(v, -0.03, 0.03, 0.12, 2.06, 0, -0.17, leaf)
    v.tube([(-0.09, 1.02, -0.13), (-0.09, 1.02, -0.2), (-0.17, 1.02, -0.2)], 0.013, 'Brass', segs=4)
    # Bells and a lamp
    block(v, 1.03, 1.11, 1.25, 1.5, 0, -0.15, 'Zinc', bottom=True)
    v.tube([(-1.09, 2.3, -0.02), (-1.09, 2.34, -0.24)], 0.014, 'Iron', segs=4)
    v.lathe([(0, 2.1), (0.06, 2.12), (0.08, 2.3), (0.1, 2.31), (0, 2.42)], ['Iron', 'Canvas', 'Iron', 'Iron'], centre=(-1.09, 0, -0.24), axis='y', segs=6)
    return finish(v, own=('Shop',), ao=0.6, samples=24)


HOUSE_DOORS = {'DoorBrown': 'ShopWood', 'DoorGreen': 'ShopGreen', 'DoorWine': 'ShopWine'}
