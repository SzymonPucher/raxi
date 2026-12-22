"""Writes src/assets/models/people.glb from people.blend. Run it after editing the people by hand:

    blender -b blender/people.blend -P blender/export_people.py
    python blender/export_people.py                  (with `pip install bpy`)

Keep the names of the objects, bones, NLA tracks (one per movement) and of the materials Skin, Hair,
Top, Bottom, Shaved and Accent, which the game gives other colours. Everyone has a second, simple
model called *_far.
"""

import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, 'people.blend')
GLB = os.path.join(HERE, '..', 'src', 'assets', 'models', 'people.glb')


def export_glb(path=None):
    for armature in (o for o in bpy.data.objects if o.type == 'ARMATURE' and o.animation_data):
        for track in armature.animation_data.nla_tracks:
            track.mute = False
    bpy.ops.export_scene.gltf(
        filepath=os.path.normpath(path or GLB),
        export_format='GLB',
        export_apply=False,
        export_yup=True,
        export_extras=True,
        export_materials='EXPORT',
        export_texcoords=False,
        export_vertex_color='ACTIVE',
        export_all_vertex_colors=False,
        export_animations=True,
        export_animation_mode='NLA_TRACKS',
        export_force_sampling=False,
        export_optimize_animation_size=True,
        export_skins=True,
        export_influence_nb=4,
        export_morph=False,
    )


if __name__ == '__main__':
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
    export_glb()
