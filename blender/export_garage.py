"""Writes src/assets/models/garage.glb from garage.blend. Run it after editing by hand:

    blender -b blender/garage.blend -P blender/export_garage.py
    python blender/export_garage.py                       (with `pip install bpy`)

Keep the object names and the material names Paint and Tint: the game looks them up.
"""

import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, 'garage.blend')
GLB = os.path.join(HERE, '..', 'src', 'assets', 'models', 'garage.glb')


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
