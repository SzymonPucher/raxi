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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import powers_body  # noqa: E402
import powers_combos  # noqa: E402
import powers_police  # noqa: E402
import powers_road  # noqa: E402
import powers_shelf  # noqa: E402
from export_powers import BLEND, export_glb  # noqa: E402
from powerkit import load_taxi  # noqa: E402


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

    def place(builder, x, y):
        nonlocal total
        parent = stand(builder.__name__, x, y)
        tris = 0
        for piece in builder():
            piece.parent = parent
            tris += sum(len(p.vertices) - 2 for p in piece.data.polygons)
        total += tris
        print(f'{builder.__name__:22}{tris:6} triangles')

    for i, builder in enumerate(powers_shelf.SHELF + powers_shelf.RACKS + powers_combos.STANDING + powers_police.STANDING):
        place(builder, (i % 9) * 1.6, -(i // 9) * 1.6)
    for i, builder in enumerate(powers_body.BODY + powers_combos.FITTED + powers_police.FITTED + powers_combos.SIGNS):
        place(builder, 18 + (i % 10) * 4, -(i // 10) * 7)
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
