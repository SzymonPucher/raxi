"""Builds the modelled streets of Mikołów, with the surroundings of its station, and writes them for the game.

    python blender/mikolow_streets/build.py                 all streets
    python blender/mikolow_streets/build.py krotka          only some, for a quick look

Writes mikolow_streets.blend, which can be changed by hand, and then exports it (export.py). Building again
overwrites hand edits in the .blend file.
"""
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

STREETS = ['krotka', 'stolarska', 'dabrowskiego', 'okrzei', 'cieszynska', 'beskidzka', 'dworzec']


def main(wanted):
    from export import BLEND, export
    from land import Land
    from scene import Scene
    start = time.time()
    scene = Scene(Land())
    for name in STREETS:
        if not wanted or name in wanted:
            importlib.import_module(name).build(scene)
            print(f'{time.time() - start:5.1f} s  {name}')
    scene.build_houses()
    print(f'{time.time() - start:5.1f} s  {len(scene.houses)} houses, {sum(m.triangles() for _, m in scene.models)} triangles, {len(scene.copies)} plants and furniture')
    scene.to_blender(BLEND)
    print(f'{time.time() - start:5.1f} s  saved')
    export()
    print(f'{time.time() - start:5.1f} s  exported')


if __name__ == '__main__':
    main(sys.argv[1:])
