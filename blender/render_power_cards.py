"""Draws the pictures on the power cards from the same models that the taxi wears.

    venv/bin/python blender/render_power_cards.py                          all of them, about 10 minutes
    venv/bin/python blender/render_power_cards.py disco_ball nitro_tank    only these and the ones that are missing

Writes src/assets/powers/cards.webp, one sheet of square pictures, and cards.json, which says who is where.
Things that stand on the taxi are drawn by themselves, parts of the bodywork together with the taxi.
"""

import json
import math
import os
import sys
import tempfile
from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import powerkit  # noqa: E402
import powers_body  # noqa: E402
import powers_combos  # noqa: E402
import powers_police  # noqa: E402
import powers_road  # noqa: E402
import powers_shelf  # noqa: E402
from carkit import lerp, srgb_to_linear, to_blender  # noqa: E402
from powerkit import Part, load_taxi, rounded, star  # noqa: E402

OUT = os.path.join(HERE, '..', 'src', 'assets', 'powers')
SHEET = os.path.join(OUT, 'cards.webp')
INDEX = os.path.join(OUT, 'cards.json')
SIZE = 256
COLUMNS = 10
SAMPLES = 56
LENS = 80
WHEELS = [(side, z) for z in (-1.42, 1.42) for side in (1, -1)]


@dataclass
class Shot:
    """Where the camera stands. turn: 0 = behind the taxi, 90 = on its right, 180 = in front of it; tilt = how far
    above, both in degrees. centre is the point it looks at and width what it sees, in metres; when they are
    left out, the camera frames the whole part."""

    turn: float = 24
    tilt: float = 15
    centre: tuple = None
    width: float = None
    lift: float = 0  # how much higher the body stands on its wheels
    roll: float = 0  # the whole taxi leans over by this many degrees
    halo: tuple = ()  # colours of the light on the ground
    flames: tuple = ()  # (x, y, z, radius, length, hot colour, tip colour)
    alone: bool = False  # a part of the bodywork that says more without the taxi
    fill: float = 0.86  # how much of the picture it takes when it is framed automatically
    models: list = field(default_factory=list)  # other models instead of the part: (name, x, y, z, turn, scale)


BLUE_FIRE = ('9DF0FF', '2F6BFF')
RED_FIRE = ('FFE9A8', 'FF4A12')

# Parts of the bodywork, and the few things that say more when they are drawn differently
SHOTS = {
    'turbocharger': Shot(148, 20, alone=True),
    'bulldozer_bumper': Shot(146, 16, (0, 0.6, -2.0), 3.5),
    'blast_shield': Shot(146, 16, (0, 0.6, -2.0), 3.5),
    'bison_horns': Shot(158, 13, (0, 0.88, -2.1), 3.1),
    'spring_fist': Shot(118, 14, (0, 0.98, -3.0), 2.25),
    'loan_shark': Shot(150, 11, (0, 0.62, -2.2), 3.0),
    'fake_mustache': Shot(160, 10, (0, 0.72, -2.2), 2.9),
    'celebrity_chauffeur': Shot(148, 15, (0, 1.05, -1.95), 2.5),
    'show_off': Shot(38, 14, (0, 0.62, 0.2), 5.9, halo=('FF3DB0', '35E0FF')),
    'air_freshener': Shot(24, 8, alone=True),
    'quick_hands': Shot(44, 10, (1.0, 0.98, 0.88), 1.6),
    'chain_reaction': Shot(30, 14, fill=0.7),
    'frequent_flyer': Shot(146, 8, (1.05, 0.55, -0.05), 2.5),
    'drift_king': Shot(68, 9, (0.6, 0.62, -0.55), 4.0),
    'duct_tape': Shot(38, 18, models=[('tape_roll', 0, 0, 0, 0, 1)]),
    'bubble_wrap': Shot(42, 18, (0, 0.75, 0.1), 5.5),
    'barrel_roll': Shot(24, 8, (0, 0.95, 0), 4.8, roll=-128,
                        flames=((-1.02, 0.24, -0.62, 0.15, 1.5, *BLUE_FIRE),)),
    'flint_tires': Shot(58, 8, (0.8, 0.42, 1.42), 1.9),
    'pinball_bumpers': Shot(40, 30, (0.93, 0.43, 2.28), 1.15),
    'wind_up_key': Shot(50, 22, alone=True),
    'loud_horn': Shot(150, 14, alone=True),
    'glass_cannon': Shot(140, 16, alone=True),
    'daredevil_license': Shot(32, 15, (0, 1.12, 1.25), 3.4),
    'lone_wolf': Shot(-32, 15, (-0.05, 1.15, 1.35), 3.4),
    'barn_door_spoiler': Shot(30, 14, (0, 1.2, 2.0), 3.3),
    'roll_cage': Shot(40, 20, (0, 1.12, 0.5), 3.9),
    'midas_meter': Shot(158, 16, alone=True),
    'stunt_show': Shot(58, 14, (0.72, 1.32, 1.05), 2.7),
    'roof_billboard': Shot(26, 10, alone=True),
    'foam_finger': Shot(16, 8, alone=True),
    'cb_radio': Shot(24, 18, models=[('cb_set', 0, 0, 0, 0, 1)]),
    'lucky_charm': Shot(14, 8, alone=True),
    'windsock': Shot(-60, 8, alone=True),
    'vampire_cab': Shot(24, 20, (0, 1.35, 0.9), 4.2),
    'borrowed_siren': Shot(24, 14, alone=True),
    'duck_squad': Shot(148, 14, (0.12, 0.34, 0.5), 2.1, models=[
        ('road_duck', 0, 0, 0, 0, 1.15), ('road_duck', 0.1, 0, 0.75, -6, 1), ('road_duck', -0.05, 0, 1.45, 8, 0.9)]),
    'golden_ticket': Shot(-14, 48, alone=True),
    'mini_raxi': Shot(148, 16, (0, 0.38, 0), 1.55, models=[('road_mini_raxi', 0, 0, 0, 0, 1)]),
    'five_star_rating': Shot(14, 10, models=[('five_stars', 0, 0, 0, 0, 1)]),
    'fuzzy_dice': Shot(20, 8, alone=True),
    'nitro_tank': Shot(30, 13, (0, 0.5, 2.6), 3.4,
                       flames=((-0.65, 0.322, 2.44, 0.14, 1.5, *BLUE_FIRE), (0.65, 0.322, 2.44, 0.14, 1.5, *BLUE_FIRE))),
    'drag_chute': Shot(52, 13, (0, 0.85, 2.9), 4.7),
    'rocket_booster': Shot(48, 14, (0, 1.12, 2.75), 4.1, flames=((0, 1.36, 2.96, 0.3, 2.0, *RED_FIRE),)),
    'monster_raxi': Shot(142, 9, (0, 1.25, 0), 6.0, lift=0.98),
    'sticky_tires': Shot(58, 9, alone=True),
    'rainbow_tires': Shot(58, 9, alone=True),
    'hydraulics': Shot(138, 10, (0, 0.88, 0), 5.7, lift=0.42),
    'moon_springs': Shot(22, 12, models=[('moon_on_spring', 0, 0, 0, 0, 1)]),
    'rush_hour_hero': Shot(40, 17, (0, 1.05, 1.7), 4.6),
    'burnt_rubber': Shot(58, 9, alone=True),
    'hot_rims': Shot(58, 9, alone=True),
    'meltdown': Shot(152, 28, (0, 0.8, -1.7), 2.9),
    'trampoline_tires': Shot(58, 9, alone=True),
    'bullet_dodge': Shot(154, 14, (0, 1.12, -0.9), 2.3),
    'wrecking_ball': Shot(38, 16, (0, 0.6, 2.6), 1.7),
    'sound_barrier': Shot(48, 13, (0, 0.9, 0.2), 5.6),
    'static_cling': Shot(74, 9, (0.9, 0.72, 0.2), 2.3),
    'party_bus': Shot(40, 20, (0, 1.2, 0.5), 3.6),
    'devils_tail': Shot(28, 14, (0.45, 1.0, 2.4), 2.9),
    'photo_finish': Shot(34, 14, (0, 1.15, 2.2), 3.7),
    'fake_plates': Shot(28, 12, (0, 0.85, 2.4), 1.35),
    'breaking_news': Shot(128, 12),
    'doughnut_box': Shot(18, 28),
    'coin_trail': Shot(20, 32),
    'time_gates': Shot(18, 9, (0, 2.9, 0), 9.2, models=[
        ('road_gate_post', -3.2, 0, 0, 0, 1), ('road_gate_post', 3.2, 0, 0, 0, 1), ('road_gate_banner', 0, 0, 0, 0, (3.2, 1, 1)),
        ('road_gate_clock', 0, 0, 0, 0, 1)]),
    'pocket_ramp': Shot(32, 20, (0, 0.6, -3.1), 7.6, models=[('road_ramp', 0, 0, 0, 0, 1)]),
}

# Pieces that show another state of the same part
HIDDEN = {'storm_umbrella__closed', 'pinball_bumpers__lit', 'coin_trail__empty', 'chain_reaction__glow'}
# Pieces that are drawn somewhere else than at rest: (right, up, back)
MOVED = {
    'spring_fist__glove': (0, 0, -0.75),
    'snooze_button__z1': (0.16, 0.47, 0),
    'snooze_button__z2': (0.26, 0.6, 0),
    'snooze_button__z3': (0.4, 0.77, 0),
}
STRETCHED = {'spring_fist__arm': (1, 1, 0.75), 'moon_springs__spring': (1, 0.62, 1), **{f'snooze_button__z{i}': (0.75,) * 3 for i in (1, 2, 3)}}
TILTED = {'coin_trail__lid': -69}  # degrees, front end up when negative


def material(name, build):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        build(mat.node_tree.nodes, mat.node_tree.links)
    return mat


def colour(hex_text):
    return (*srgb_to_linear(int(hex_text, 16)), 1)


def paint(nodes, links):
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = colour('FFC400')
    bsdf.inputs['Roughness'].default_value = 0.32
    bsdf.inputs['Coat Weight'].default_value = 0.6
    bsdf.inputs['Coat Roughness'].default_value = 0.08


def checker(nodes, links):
    """The chequered band along the doors: two rows of squares between thin black lines."""
    pixels = np.zeros((32, 128, 4), np.float32)
    pixels[...] = colour('F9C718')
    black, white = np.array(colour('111111')), np.array(colour('FFFFFF'))
    pixels[4:6] = pixels[26:28] = black
    for x in range(16):
        for row in range(2):
            pixels[8 + row * 8:16 + row * 8, x * 8:x * 8 + 8] = black if (x + row) % 2 == 0 else white
    image = bpy.data.images.new('checker', 128, 32, float_buffer=True)
    image.pixels.foreach_set(pixels.ravel())
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    links.new(texture.outputs['Color'], nodes['Principled BSDF'].inputs['Base Color'])


def glass(nodes, links):
    """Clear plastic. Real refraction would only show the dark inside of the film."""
    see_through, gloss, mix = nodes.new('ShaderNodeBsdfTransparent'), nodes['Principled BSDF'], nodes.new('ShaderNodeMixShader')
    tint = nodes.new('ShaderNodeVertexColor')
    tint.layer_name = 'Color'
    links.new(tint.outputs['Color'], gloss.inputs['Base Color'])
    links.new(tint.outputs['Color'], see_through.inputs['Color'])
    gloss.inputs['Roughness'].default_value = 0.06
    facing = nodes.new('ShaderNodeLayerWeight')
    facing.inputs['Blend'].default_value = 0.35
    share = nodes.new('ShaderNodeMath')
    share.operation, share.use_clamp = 'ADD', True
    share.inputs[1].default_value = 0.22
    links.new(facing.outputs['Facing'], share.inputs[0])
    links.new(share.outputs[0], mix.inputs[0])
    links.new(see_through.outputs[0], mix.inputs[1])
    links.new(gloss.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes['Material Output'].inputs['Surface'])


def light(hot, tip, strength, axis):
    """Something that shines and fades out along its length (axis 0) or away from its middle (axis None)."""

    def build(nodes, links):
        nodes.remove(nodes['Principled BSDF'])
        where, split = nodes.new('ShaderNodeTexCoord'), nodes.new('ShaderNodeSeparateXYZ')
        ramp, fade = nodes.new('ShaderNodeValToRGB'), nodes.new('ShaderNodeValToRGB')
        shine, clear, mix = nodes.new('ShaderNodeEmission'), nodes.new('ShaderNodeBsdfTransparent'), nodes.new('ShaderNodeMixShader')
        links.new(where.outputs['UV'], split.inputs[0])
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = colour(hot), colour(tip)
        ramp.color_ramp.elements[1].position = 0.7
        fade.color_ramp.elements[0].color, fade.color_ramp.elements[1].color = (0.95,) * 3 + (1,), (0, 0, 0, 1)
        fade.color_ramp.interpolation = 'EASE'
        for r in (ramp, fade):
            links.new(split.outputs[axis], r.inputs[0])
        links.new(ramp.outputs[0], shine.inputs[0])
        shine.inputs[1].default_value = strength
        links.new(fade.outputs[0], mix.inputs[0])
        links.new(clear.outputs[0], mix.inputs[1])
        links.new(shine.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes['Material Output'].inputs['Surface'])

    return material(f'light_{hot}_{tip}_{axis}', build)


def mesh_object(name, verts, faces, mat, uvs=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([to_blender(v) for v in verts], [], faces)
    mesh.materials.append(mat)
    if uvs:
        layer = mesh.uv_layers.new()
        for loop in mesh.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
    if smooth:
        mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def flame(x, y, z, radius, length, hot, tip):
    """Points backwards from the nozzle at (x, y, z)."""
    profile = [(0.8, 0), (1.05, 0.12), (0.95, 0.34), (0.66, 0.6), (0.34, 0.82), (0.02, 1)]
    verts, faces, uvs, segs = [], [], [], 20
    for r, t in profile:
        for i in range(segs):
            a = 2 * math.pi * i / segs
            verts.append((x + radius * r * math.cos(a), y + radius * r * math.sin(a), z + length * t))
            uvs.append((t, 0))
    for j in range(len(profile) - 1):
        for i in range(segs):
            k = (i + 1) % segs
            faces.append((j * segs + i, j * segs + k, (j + 1) * segs + k, (j + 1) * segs + i))
    return mesh_object('flame', verts, faces, light(hot, tip, 5, 0), uvs)


def halo(colours):
    """Neon light on the ground around the taxi, a different colour on each side."""
    out = []
    for side, tint in zip((-1, 1), colours):
        verts, uvs, faces, segs = [(side * 0.5, 0.012, 0)], [(0, 0)], [], 40
        for i in range(segs):
            a = 2 * math.pi * i / segs
            verts.append((side * 0.5 + 1.5 * math.cos(a), 0.012, 3.2 * math.sin(a)))
            uvs.append((1, 0))
        faces = [(0, i + 1, (i + 1) % segs + 1) for i in range(segs)]
        out.append(mesh_object('halo', verts, faces, light(tint, tint, 3, 0), uvs))
    return out


def cape():
    """The game moves the hero's cape itself (src/vehicle/parts/Cape.ts); this is one moment of it."""
    n, m = 64, 72
    bolt = [(0.57, 0.27), (0.36, 0.53), (0.49, 0.53), (0.42, 0.75), (0.65, 0.46), (0.51, 0.46)]

    def inside(u, v):
        odd = False
        for (ax, ay), (bx, by) in zip(bolt, bolt[-1:] + bolt[:-1]):
            if (ay > v) != (by > v) and u < (bx - ax) * (v - ay) / (by - ay) + ax:
                odd = not odd
        return odd

    y, z, rows = 1.44, 1.38, []
    for j in range(m + 1):
        t = j / m
        half = lerp(0.5, 0.74, t)
        rows.append([(lerp(-half, half, i / n), y + 0.05 * t * math.sin(i / n * 9 + t * 3), z) for i in range(n + 1)])
        angle = 0.42 - t * 0.75 + 0.55 * math.sin(3.6 - t * 7.4) * min(1, t * 2)
        y += math.sin(angle) * 1.35 / m
        z += math.cos(angle) * 1.35 / m
    verts = [p for row in rows for p in row]
    pieces = {}
    for j in range(m):
        for i in range(n):
            u, v = (i + 0.5) / n, (j + 0.5) / m
            ring = math.hypot(u - 0.5, v - 0.51)
            name = ('Gold' if v > 0.94 or 0.3 < ring < 0.335 else 'Yellow' if inside(u, v) else 'Snow' if ring < 0.3 else 'Red')
            a = j * (n + 1) + i
            pieces.setdefault(name, []).append((a, a + 1, a + n + 2, a + n + 1))
    out = []
    for name, faces in pieces.items():
        def cloth(nodes, links, tint=powerkit.COLOURS[name][0]):
            nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb_to_linear(tint), 1)
            nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6

        out.append(mesh_object('cape', verts, faces, material(f'cape_{name}', cloth)))
    return out


def tape_roll():
    """On the taxi the tape is already stuck down; a card shows the roll."""
    p = Part('tape_roll')
    p.lathe([(0.1, -0.055), (0.155, -0.055), (0.155, 0.055), (0.1, 0.055), (0.1, -0.055)], ['Silver', 'Silver', 'Silver', 'Wood'],
            centre=(0, 0.156, 0), axis='x', segs=40)
    p.torus((0, 0.156, 0), 0.13, 0.0035, 'Grey', axis='x', segs=40, sides=4)
    p.lathe([(0.097, -0.058), (0.106, -0.058), (0.106, 0.058), (0.097, 0.058), (0.097, -0.058)], 'Wood', centre=(0, 0.156, 0), axis='x', segs=40)
    torn = [(-0.055, 0), (0.055, 0), (0.055, 0.3), (0.036, 0.318), (0.018, 0.3), (0, 0.322), (-0.02, 0.298), (-0.038, 0.316), (-0.055, 0.302)]
    p.extrude(torn, 0.004, 'Silver', (0, 0.003, 0), rot=(90, 0, 0), bevel=0)
    return [p.done()]


def cb_set():
    """The set itself sits inside the cab, where nobody sees it."""
    p = Part('cb_set')
    p.box((0, 0.075, 0), (0.36, 0.13, 0.26), 'Coal', bevel=0.012, segs=2)
    p.box((0, 0.075, 0.128), (0.34, 0.11, 0.02), 'Chrome', bevel=0.006)
    p.box((0, 0.075, 0.136), (0.32, 0.092, 0.012), 'Ink', bevel=0.004)
    for x in (-0.12, 0.12):
        p.cylinder((x, 0.062, 0.155), 0.028, 0.03, 'Chrome', axis='z', segs=20, bevel=0.005)
        p.box((x, 0.08, 0.171), (0.005, 0.016, 0.003), 'Red', bevel=0)
    p.box((0.0, 0.092, 0.142), (0.1, 0.044, 0.006), 'DarkRed', bevel=0.002)
    p.letters('19', 0.034, 0.004, 'GlowRed', (0, 0.092, 0.147))
    for i, tint in enumerate(('GlowGreen', 'GlowGreen', 'GlowAmber', 'GlowRed')):
        p.box((-0.036 + i * 0.024, 0.048, 0.143), (0.017, 0.012, 0.006), tint, bevel=0)
    # The microphone on its curly cable
    with p.at((0.3, 0.115, 0.1), (-14, -16, 8)):
        p.extrude(rounded(0.12, 0.19, 0.04), 0.055, 'Coal', bevel=0.012)
        p.extrude(rounded(0.09, 0.085, 0.02), 0.012, 'Grey', (0, 0.035, 0.026), bevel=0.004)
        for i in range(5):
            p.box((0, 0.005 + i * 0.015, 0.034), (0.07, 0.005, 0.004), 'Ink', bevel=0)
        p.box((-0.066, 0.02, 0), (0.016, 0.07, 0.03), 'Orange', bevel=0.004)
    cable, turns = [], 15
    for i in range(turns * 10 + 1):
        t = i / (turns * 10)
        along = Vector((lerp(0.13, 0.3, t), 0.03 - 0.02 * math.sin(math.pi * t), 0.17 + 0.1 * math.sin(math.pi * t)))
        a = 2 * math.pi * turns * t
        cable.append(tuple(along + Vector((0.004 * math.cos(a), 0.013 * math.sin(a), 0.013 * math.cos(a)))))
    p.limb(cable, 0.0042, 'Gum', segs=6, ends=False)
    return [p.done()]


def five_stars():
    """On the taxi they stand in a row on a rail, which leaves each one tiny on a card."""
    p = Part('five_stars')
    for i in range(5):
        a = math.radians((i - 2) * 38)
        size = 0.17 - 0.026 * abs(i - 2)
        p.extrude(star(5, size, size * 0.48), 0.08, 'Yellow', (0.36 * math.sin(a), 0.36 * math.cos(a) + 0.1, 0),
                  rot=(0, 0, -math.degrees(a) * 0.55), bevel=0.02)
    return [p.done()]


def moon_on_spring():
    """The springs hide in the wheel arches, so the card shows what they feel like."""
    p = Part('moon_on_spring')
    p.cylinder((0, 0.02, 0), 0.17, 0.04, 'Chrome', segs=36, bevel=0.012)
    p.spring((0, 0.05, 0), (0, 0.42, 0), 0.115, 0.021, 4, 'PurpleMetal', per_turn=16, segs=8)
    p.cylinder((0, 0.43, 0), 0.14, 0.03, 'Chrome', segs=36, bevel=0.01)
    # A crescent: strips from the outer circle to the inner one, thick in the middle and thin at the horns
    tips, n, front, back = (52.6, 77.1), 28, [], []
    for i in range(n + 1):
        t = i / n
        a, b = (math.radians(lerp(tip, 360 - tip, t)) for tip in tips)
        outside, inside = (0.2 * math.cos(a), 0.2 * math.sin(a)), (0.085 + 0.163 * math.cos(b), 0.163 * math.sin(b))
        thick = 0.006 + 0.05 * math.sin(math.pi * t)
        front.append([(*outside, 0), (*[(q + r) / 2 for q, r in zip(outside, inside)], thick), (*inside, 0)])
        back.append([(x, y, -z) for x, y, z in front[-1]])
    verts, faces = [], []
    for side in (front, back):
        base = len(verts)
        verts += [q for row in side for q in row]
        faces += [[base + 3 * i + k, base + 3 * i + k + 1, base + 3 * i + k + 4, base + 3 * i + k + 3] for i in range(n) for k in (0, 1)]
    with p.at((0.02, 0.64, 0), (0, 0, -16)):
        p.add(verts, faces, 'Yellow', angle=50, fix_normals=True)
    return [p.done()]


def set_up_scene():
    scene = bpy.context.scene
    render = scene.render
    render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 12
    scene.view_settings.view_transform = 'Standard'
    render.film_transparent = True
    render.resolution_x = render.resolution_y = SIZE
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'

    # A bright studio for the metal to mirror: warm floor, white horizon, a lamp the size of the ceiling
    world = bpy.data.worlds.new('studio')
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    where, split, ramp = nodes.new('ShaderNodeTexCoord'), nodes.new('ShaderNodeSeparateXYZ'), nodes.new('ShaderNodeValToRGB')
    lift = nodes.new('ShaderNodeMapRange')
    lift.inputs['From Min'].default_value = -1
    links.new(where.outputs['Generated'], split.inputs[0])
    links.new(split.outputs[2], lift.inputs[0])
    links.new(lift.outputs[0], ramp.inputs[0])
    stops = [(0, '4A443C'), (0.45, '6A6258'), (0.51, 'FFFFFF'), (0.62, 'FFF4E2'), (0.74, '8FA6C4'), (0.88, 'DCE4EE'), (1, 'FFFFFF')]
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i, (at, tint) in enumerate(stops):
        stop = ramp.color_ramp.elements[0] if i == 0 else ramp.color_ramp.elements.new(at)
        stop.position, stop.color = at, colour(tint)
    links.new(ramp.outputs[0], nodes['Background'].inputs[0])
    nodes['Background'].inputs[1].default_value = 0.58

    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.lens = LENS
    scene.collection.objects.link(camera)
    scene.camera = camera
    lamps = []
    for name, power, size, tint in (('key', 3.4, 0.18, 'FFF3DF'), ('rim', 2.2, 0.1, 'CFE4FF')):
        lamp = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        lamp.data.energy, lamp.data.angle, lamp.data.color = power, size, colour(tint)[:3]
        scene.collection.objects.link(lamp)
        lamps.append(lamp)
    bpy.ops.mesh.primitive_plane_add(size=60)
    ground = bpy.context.object
    ground.is_shadow_catcher = True
    return camera, lamps, ground


def load_car():
    """The taxi with its wheels, in the colours of the game."""
    path = os.path.join(HERE, 'vehicles.blend')
    load_taxi(path)
    with bpy.data.libraries.load(path) as (source, target):
        target.objects = [n for n in source.objects if n == 'taxi' or n.startswith('taxi_wheel')]
    looks = {'Paint': paint, 'Checker': checker}
    car = {}
    for obj in target.objects:
        for i, mat in enumerate(obj.data.materials):
            name = mat.name.split('.')[0] if mat else ''
            if name in looks:
                obj.data.materials[i] = material(f'card_{name}', looks[name])
        obj.use_fake_user = True  # survives the clean-up after every picture
        car['wheel' if 'wheel' in obj.name else 'body'] = obj
        if obj.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(obj)
    letters = Part('letters')
    for turn in (0, 180):
        with letters.at((0, 1.563, 0.42), (0, turn, 0)):
            letters.letters('TAXI', 0.1, 0.012, 'Ink', (0, 0, 0.083), rot=(-15, 0, 0), bold=0.05)
    sign = letters.done(shade=0)
    sign.use_fake_user = True
    bpy.context.scene.collection.objects.unlink(sign)
    return car, sign


def spin(degrees):
    """Around the upright axis, seen from above against the clock."""
    return Matrix.Rotation(math.radians(degrees), 4, 'Z')


class Studio:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        powerkit.detail = 2.0
        powerkit.occlusion = lambda *_: 1.0  # the real light in these pictures throws its own shade
        self.car, self.sign = load_car()
        self.camera, self.lamps, self.ground = set_up_scene()
        self.scene = bpy.context.scene
        self.builders = {}
        standing = [*powers_shelf.SHELF, *powers_combos.STANDING, *powers_police.STANDING]
        for builder in [*standing, *powers_body.BODY, *powers_combos.FITTED, *powers_police.FITTED]:
            self.builders[builder.__name__] = builder
        self.models = {f'road_{b.__name__}': b for b in powers_road.ROAD} | {b.__name__: b for b in (tape_roll, cb_set, five_stars, moon_on_spring)}
        self.standing = {b.__name__ for b in standing} | {name for name, shot in SHOTS.items() if shot.alone}

    def put(self, source, matrix):
        """One more copy of an object for this picture."""
        copy = bpy.data.objects.new(source.name, source.data)
        copy.matrix_world = matrix
        self.scene.collection.objects.link(copy)
        return copy

    def on_wheels(self, piece, lift, big):
        """The game hangs these pieces on the wheels, turned round on the left, and stretches springs and rams."""
        kind = piece.name.split('__')[-1]
        out = []
        for side, z in WHEELS:
            x, y = side * (0.8 + (0.27 if big else 0)), 0.78 if big else 0.36
            m = Matrix.Translation(to_blender((x, y, z))) @ spin(180 if side < 0 else 0)
            if kind in ('ram', 'spring'):
                m = m @ Matrix.Diagonal((1.5 if big else 1, 1.5 if big else 1, 0.9 + lift - y, 1))
            out.append(self.put(piece, m))
        bpy.data.objects.remove(piece)
        return out

    def dress(self, name, shot):
        """Builds the part and puts it on the taxi, or by itself on the ground."""
        subject, scenery = [], []
        if shot.models:
            built = {}
            for model, x, y, z, turn, scale in shot.models:
                if model not in built:
                    built[model] = self.models[model]()
                size = scale if isinstance(scale, tuple) else (scale,) * 3
                for piece in built[model]:
                    m = Matrix.Translation(to_blender((x, y, z))) @ spin(turn) @ Matrix.Diagonal((size[0], size[2], size[1], 1))
                    subject.append(self.put(piece, m @ Matrix.Translation(piece.location)))
            for pieces in built.values():
                for piece in pieces:
                    bpy.data.objects.remove(piece)
            return subject, scenery

        big = name == 'monster_raxi'
        for piece in self.builders[name]():
            label = piece.name.split('.')[0]
            if '__2' in label or '__3' in label or label in HIDDEN:
                bpy.data.objects.remove(piece)
                continue
            if label.split('__')[-1] in ('wheel', 'spokes', 'ram', 'spring'):
                if name not in self.standing:
                    subject += self.on_wheels(piece, shot.lift, big)
                    continue
                subject.append(self.put(self.car['wheel'], Matrix()))
            if label in MOVED:
                piece.location += to_blender(MOVED[label])
            if label in STRETCHED:
                x, y, z = STRETCHED[label]
                piece.scale = (x, z, y)
            if label in TILTED:
                piece.rotation_euler.x = math.radians(TILTED[label])
            if name not in self.standing:
                piece.location.z += shot.lift
            subject.append(piece)
        if big:
            for builder, part in ((powers_body.moon_springs, 'spring'), (powers_body.hydraulics, 'ram')):
                for piece in builder():
                    if piece.name.split('.')[0].endswith(f'__{part}'):
                        scenery += self.on_wheels(piece, shot.lift, big)
                    else:
                        bpy.data.objects.remove(piece)
        if name == 'rush_hour_hero':
            subject += cape()
        if name in self.standing:
            return subject, scenery

        up = Matrix.Translation((0, 0, shot.lift))
        scenery += [self.put(self.car['body'], up), self.put(self.sign, up)]
        if name != 'monster_raxi':
            for side, z in WHEELS:
                place = Matrix.Translation(to_blender((side * 0.8, 0.36, z)))
                scenery.append(self.put(self.car['wheel'], place @ spin(180 if side < 0 else 0)))
        scenery += [flame(*f) for f in shot.flames]
        if shot.halo:
            scenery += halo(shot.halo)
        if shot.roll:
            axis = Matrix.Translation((0, 0, 0.75))
            turn = Matrix.Translation((0, 0, 0.35)) @ axis @ Matrix.Rotation(math.radians(shot.roll), 4, 'Y') @ axis.inverted()
            bpy.context.view_layer.update()
            for obj in subject + scenery:
                obj.matrix_world = turn @ obj.matrix_world
        return subject, scenery

    def aim(self, shot, subject):
        bpy.context.view_layer.update()
        turn, tilt = math.radians(shot.turn), math.radians(shot.tilt)
        back = to_blender((math.sin(turn) * math.cos(tilt), math.sin(tilt), math.cos(turn) * math.cos(tilt)))
        rotation = back.to_track_quat('Z', 'Y')
        reach = 18 / LENS  # half the picture, one metre in front of the camera
        points = np.concatenate([points_of(o) for o in subject])
        if shot.width:
            at = to_blender(shot.centre) + back * (shot.width / 2 / reach)
        else:
            # Step back and sideways until all of it fits, with some air around it
            seen = points @ np.array(rotation.to_matrix())  # right, up, towards the camera
            x, y, z = (seen.min(0) + seen.max(0)) / 2
            z += 3
            for _ in range(12):
                away = z - seen[:, 2]
                left, right = (seen[:, 0] - x) / away, (seen[:, 1] - y) / away
                x += (left.min() + left.max()) / 2 * away.mean()
                y += (right.min() + right.max()) / 2 * away.mean()
                z += (max(np.ptp(left), np.ptp(right)) / 2 / reach / shot.fill - 1) * away.mean()
            at = rotation @ Vector((x, y, z))
        self.camera.rotation_mode = 'QUATERNION'
        self.camera.rotation_quaternion = rotation
        self.camera.location = at
        # The light always comes over the photographer's left shoulder, with a cold edge from behind
        for lamp, (across, up, towards) in zip(self.lamps, ((-0.75, 0.95, 0.8), (0.9, 0.55, -0.9))):
            lamp.rotation_mode = 'QUATERNION'
            lamp.rotation_quaternion = (rotation @ Vector((across, up, towards))).to_track_quat('Z', 'Y')
        return points[:, 2].min()

    def shoot(self, name, path):
        shot = SHOTS.get(name, Shot())
        before = set(bpy.data.objects)
        subject, scenery = self.dress(name, shot)
        alone = name in self.standing or bool(shot.models)
        for obj in subject + scenery:
            for i, mat in enumerate(obj.data.materials):
                if mat and mat.name.split('.')[0] == 'Glass' and obj.data is not self.car['body'].data:
                    obj.data.materials[i] = material('card_Glass', glass)
        lowest = self.aim(shot, subject)
        self.ground.location.z = lowest - 0.002 if alone and not shot.models else 0
        self.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj)
        bpy.ops.outliner.orphans_purge(do_recursive=True)


def points_of(obj):
    """Where the corners of an object are in the scene."""
    mesh = obj.data
    out = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get('co', out)
    matrix = np.array(obj.matrix_world)
    return out.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]


def pixels_of(path):
    image = bpy.data.images.load(path)
    out = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(out)
    out = out.reshape(image.size[1], image.size[0], 4)
    bpy.data.images.remove(image)
    return out


def soften_edges(picture):
    """Nothing ends at a cut: shadows fade at the very edge, a taxi too long for the picture further in."""
    rim = np.concatenate([picture[0, :, 3], picture[-1, :, 3], picture[:, 0, 3], picture[:, -1, 3]])
    x = np.abs(np.linspace(-1, 1, SIZE))
    if rim.max() < 0.35:
        t = (1 - np.maximum(x[None, :], x[:, None])) / 0.13
    else:
        t = (1 - (x[None, :] ** 4 + x[:, None] ** 4) ** 0.25) / 0.3
    t = np.clip(t, 0, 1)
    out = picture.copy()
    out[..., 3] *= t * t * (3 - 2 * t)
    return out


def place(i, rows):
    """The corner of a picture in the sheet; images start at the bottom."""
    return i % COLUMNS * SIZE, (rows - 1 - i // COLUMNS) * SIZE


def main():
    studio = Studio()
    names = sorted(studio.builders)
    chosen = sys.argv[1:] or names
    unknown = [n for n in chosen if n not in studio.builders]
    if unknown:
        sys.exit(f'No such power: {", ".join(unknown)}')
    rows = -(-len(names) // COLUMNS)
    sheet = np.zeros((rows * SIZE, COLUMNS * SIZE, 4), np.float32)
    if len(chosen) < len(names):
        # Every picture that is there already moves to its place among the new names
        with open(INDEX) as f:
            old = json.load(f)
        drawn, pages = pixels_of(SHEET), old['rows']
        for i, name in enumerate(old['powers']):
            if name in names and name not in chosen:
                (to_x, to_y), (x, y) = place(names.index(name), rows), place(i, pages)
                sheet[to_y:to_y + SIZE, to_x:to_x + SIZE] = drawn[y:y + SIZE, x:x + SIZE]
        chosen = chosen + [n for n in names if n not in old['powers'] and n not in chosen]
    with tempfile.TemporaryDirectory() as folder:
        for i, name in enumerate(chosen):
            path = os.path.join(folder, f'{name}.png')
            studio.shoot(name, path)
            x, y = place(names.index(name), rows)
            sheet[y:y + SIZE, x:x + SIZE] = soften_edges(pixels_of(path))
            print(f'{i + 1}/{len(chosen)} {name}')

    os.makedirs(OUT, exist_ok=True)
    image = bpy.data.images.new('cards', COLUMNS * SIZE, rows * SIZE, alpha=True)
    image.pixels.foreach_set(sheet.ravel())
    image.filepath_raw, image.file_format = SHEET, 'WEBP'
    image.save(quality=86)
    with open(INDEX, 'w') as f:
        json.dump({'columns': COLUMNS, 'rows': rows, 'powers': names}, f, indent=1)
        f.write('\n')
    print(f'{os.path.getsize(SHEET) / 1024:.0f} KB')


if __name__ == '__main__':
    main()
