"""Models everything the taxi's powers bolt on, stand on the roof or put on the road.

    python -m venv venv && venv/bin/pip install bpy
    venv/bin/python blender/build_powers.py

Writes blender/powers.blend and src/assets/models/powers.glb. To change something by hand, edit
powers.blend and run export_powers.py; running this script again replaces the .blend.

  powers_body.py   parts built into the bodywork, which is read from vehicles.blend
  powers_shelf.py  things that stand on the boot, the roof or the bonnet
  powers_combos.py parts of the powers that work together
  powers_police.py parts of the powers against the police
  powers_road.py   coins, gates, ducks, the ramp and the ball
  powerkit.py      shapes, colours and the baking of shade

render_power_cards.py draws the pictures on the cards from the same models.
"""

import os
import sys

import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import powers_body  # noqa: E402
import powers_combos  # noqa: E402
import powers_police  # noqa: E402
import powers_road  # noqa: E402
import powers_shelf  # noqa: E402
from export_powers import BLEND, export_glb  # noqa: E402
from powerkit import coarse, load_taxi, to_blender  # noqa: E402


# Fitted assemblies shrink towards their fastening on the bodywork, in game metres.
# Keep the full-size originals for the card photographer. None of these transforms
# apply to road props, tyre contact surfaces or collision bumpers.
MOUNTS = {
    'turbocharger': (0.66, (0, 0.94, -1.55)),
    'bison_horns': (0.61, (0, 0.72, -2.35)),
    'nitro_tank': (0.66, (0, 0.54, 2.46)),
    'rocket_booster': (0.56, (0, 1.11, 2.23)),
    'windsock': (0.53, (-0.55, 1.33, 1.42)),
    'glass_cannon': (0.61, (0.58, 1.38, 0.42)),
    'loud_horn': (0.62, (-0.58, 1.38, 0.3)),
    'five_star_rating': (0.64, (0, 1.36, 1.43)),
    'rush_hour_hero': (0.54, (0, 1.41, 1.38)),
    'wrecking_ball': (0.65, (0, 0.46, 2.48)),
    'duck_squad': (0.68, (0.36, 1.26, 1.75)),
    'golden_ticket': (0.68, (-0.36, 1.28, 1.71)),
}

# Each of these has its own hinge, even when there is a matching one opposite.
HINGES = {
    'air_freshener': 0.58, 'cb_radio': 0.48, 'lucky_charm': 0.62, 'foam_finger': 0.62,
    'quick_hands': 0.6, 'frequent_flyer': 0.56, 'vampire_cab': 0.51, 'wind_up_key': 0.56,
    'fuzzy_dice': 0.7, 'scrap_pile': 0.55, 'midas_meter': 0.56, 'mini_raxi': 0.7,
    'daredevil_license__tail': 0.56, 'lone_wolf__tail': 0.53, 'devils_tail__tail': 0.5,
    'spring_fist__glove': 0.68, 'drag_chute__canopy': 0.7,
}


def fit(piece):
    power = piece.name.split('__')[0]
    if power in MOUNTS:
        scale, anchor = MOUNTS[power]
        piece.location = to_blender(anchor).lerp(piece.location, scale)
    else:
        scale = HINGES.get(piece.name, HINGES.get(power))
        if scale is None:
            return
    # Bake the size into vertices. The GLB exporter reserves object scale for quantisation.
    piece.data.transform(Matrix.Scale(scale, 4))


def stand(name, x, y):
    """The empty a power's pieces hang from; it only spreads them out in the .blend."""
    empty = bpy.data.objects.new(f'stand_{name}', None)
    empty.empty_display_size = 0.2
    empty.location = (x, y, 0)
    bpy.context.scene.collection.objects.link(empty)
    return empty


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    taxi = load_taxi(os.path.join(HERE, 'vehicles.blend'))
    total = 0

    def place(builder, x, y, fitted=False):
        nonlocal total
        parent = stand(builder.__name__, x, y)
        tris = 0
        for piece in builder():
            if fitted:
                fit(piece)
            piece.parent = parent
            tris += sum(len(p.vertices) - 2 for p in piece.data.polygons)
        total += tris
        print(f'{builder.__name__:22}{tris:6} triangles')

    # These are half-size on the car. Keep their animation coordinates intact
    # (including the doughnut box that also gets thrown out at full size).
    with coarse(0.8):
        for i, builder in enumerate(powers_shelf.SHELF + powers_shelf.RACKS + powers_combos.STANDING + powers_police.STANDING):
            place(builder, (i % 9) * 1.6, -(i // 9) * 1.6)
    for i, builder in enumerate(powers_body.BODY + powers_combos.FITTED + powers_police.FITTED + powers_combos.SIGNS):
        place(builder, 18 + (i % 10) * 4, -(i // 10) * 7, fitted=True)
    for i, builder in enumerate(powers_road.ROAD + powers_combos.ON_ROAD):
        place(builder, (i % 6) * 9, 9 + (i // 6) * 9)
    print(f'{total} triangles in all')

    mesh = taxi.data
    bpy.data.objects.remove(taxi)
    bpy.data.meshes.remove(mesh)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export_glb()


if __name__ == '__main__':
    main()
