"""Models the repeatable parts and the landmarks of Czernica in Blender.

    blender -b -P blender/czernica/build_kit.py             (Blender 5.x, needs numpy and shapely)
    /path/to/venv/bin/python blender/czernica/build_kit.py  (with `pip install bpy shapely`)
    ... build_kit.py --export-only                          (after editing kit.blend by hand)

Writes blender/czernica/kit.blend, laid out in rows to look at, and src/assets/czernica/kit.pack, a gzipped glTF.
The game finds a part by its object name and its surfaces by material name. A material ending in
`.tint` takes the colour of each placed copy, so one window or fence serves every house. Where the
copies stand comes from build_town.py.
"""
import gzip
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy
from shapely.geometry import Polygon

from kit import ASSETS, build
from landmarks import MODELS, Landmark, bell_tower
from places import PLACES, all_places
from textures import OUT

BLEND = os.path.join(HERE, 'kit.blend')
DETAILED = 4000           # models with more triangles than this get a plainer one for a distance


def landmark_models():
    for model in unique_models():
        yield model
        if len(model.arrays()['tris']) > DETAILED:
            yield model.from_afar(0.12)


def unique_models():
    from corrections import load
    from ground import Ground
    from houses import plan_buildings
    from streets import Streets
    data, survey = load()
    ground = Ground(data)
    for b in plan_buildings(data, survey, Streets(data, ground), ground):
        if b.landmark:
            model = Landmark(b.landmark, Polygon(b.poly), b.floor).m
            model.name = 'lm_' + b.landmark
            yield model
    tower = bell_tower()
    tower.name = 'lm_bell_tower'
    yield tower
    for place in all_places(ground):
        yield place.m


def lay_out(objects, gap, width):
    """Rows of parts on the floor of the .blend, so that every one can be seen."""
    x, y, row = 0.0, lay_out.y, 0.0
    for obj in objects:
        xs, ys = [c[0] for c in obj.bound_box], [c[1] for c in obj.bound_box]
        if x > width:
            x, y, row = 0.0, y - row - gap, 0.0
        obj.location = (x - min(xs), y - max(ys), 0)
        x += max(xs) - min(xs) + gap
        row = max(row, max(ys) - min(ys))
    lay_out.y = y - row - gap * 3


lay_out.y = 0.0


def export():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, 'kit.glb')
        bpy.ops.export_scene.gltf(
            filepath=path, export_format='GLB', export_yup=True, export_materials='EXPORT', export_image_format='NONE',
            export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False, export_skins=False, export_morph=False, export_tangents=False)
        with open(path, 'rb') as model, open(os.path.join(OUT, 'kit.pack'), 'wb') as raw, gzip.GzipFile('', 'wb', 9, raw, mtime=0) as packed:
            shutil.copyfileobj(model, packed)


def main():
    if '--export-only' in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
        return export()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    groups = [('Parts', [build(name) for name in ASSETS], 1.0, 60), ('Landmarks', list(landmark_models()), 8.0, 160)]
    for title, models, gap, width in groups:
        collection = bpy.data.collections.new(title)
        scene.collection.children.link(collection)
        lay_out([m.to_blender(collection) for m in models], gap, width)
    missing = {*MODELS, *PLACES} - {o.name[3:] for o in scene.objects}
    if missing:
        raise SystemExit(f'no building on the map for {sorted(missing)}')
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export()


if __name__ == '__main__':
    main()
