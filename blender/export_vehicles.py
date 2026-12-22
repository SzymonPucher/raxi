"""Writes src/assets/models/vehicles.glb from vehicles.blend. Run it after editing the cars by hand:

    blender -b blender/vehicles.blend -P blender/export_vehicles.py
    python blender/export_vehicles.py                  (with `pip install bpy`)

Keep the object names, the `*_wheel_*` children and the material names: the game looks them up.
"""

import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, '..', 'src', 'assets', 'models', 'vehicles.glb')


def export_glb(path=None):
    bpy.ops.export_scene.gltf(
        filepath=os.path.normpath(path or GLB),
        export_format='GLB',
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_vertex_color='ACTIVE',
        export_all_vertex_colors=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
    )


if __name__ == '__main__':
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'vehicles.blend'))
    export_glb()
