"""Writes src/assets/models/main_square.glb from main_square.blend. Run it after editing by hand:

    blender -b blender/main_square.blend -P blender/export_main_square.py
    python blender/export_main_square.py                  (with `pip install bpy`)

Things may be moved, copied and deleted freely. Copy with Alt+D: linked copies are drawn together, so
they cost next to nothing. Keep the start of the names (Lamp, Bench, Tree, ...) and the material
names: the game looks them up. Textures are read from src/assets/textures, not from the .glb.
"""

import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, 'main_square.blend')
GLB = os.path.join(HERE, '..', 'src', 'assets', 'models', 'main_square.glb')


def export_glb(path=None):
    bpy.ops.export_scene.gltf(
        filepath=os.path.normpath(path or GLB),
        export_format='GLB',
        export_apply=False,
        export_yup=True,
        export_materials='EXPORT',
        export_image_format='NONE',
        export_vertex_color='ACTIVE',
        export_all_vertex_colors=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
    )


if __name__ == '__main__':
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
    export_glb()
