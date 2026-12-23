"""Writes src/assets/models/powers.glb from powers.blend. Run it after editing by hand:

    blender -b blender/powers.blend -P blender/export_powers.py
    python blender/export_powers.py                       (with `pip install bpy`)

Keep the names: the game finds every piece by its object name and turns it around its origin. The
empties the pieces hang from only spread them out in the .blend.
"""

import json
import os
import struct

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, 'powers.blend')
GLB = os.path.join(HERE, '..', 'src', 'assets', 'models', 'powers.glb')
STEP = 0.00025  # positions are stored as multiples of a quarter of a millimetre


def shrink(path):
    """Stores positions in 16 bits and normals and colours in 8 (KHR_mesh_quantization): half the size."""
    with open(path, 'rb') as f:
        data = f.read()
    length = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + length])
    blob = data[28 + length:]
    types = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    width = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}
    chunks, views, size = [], [], 0

    def store(array, target, stride=None):
        nonlocal size
        raw = array.tobytes()
        raw += b'\0' * (-len(raw) % 4)
        views.append({'buffer': 0, 'byteOffset': size, 'byteLength': len(raw), 'target': target, **({'byteStride': stride} if stride else {})})
        chunks.append(raw)
        size += len(raw)
        return len(views) - 1

    def padded(array):  # attributes start at multiples of 4 bytes
        return np.concatenate([array, np.zeros((len(array), 1), array.dtype)], axis=1)

    roles = {}
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            roles[primitive['indices']] = 'INDEX'
            roles.update({accessor: name for name, accessor in primitive['attributes'].items()})
    for i, accessor in enumerate(doc['accessors']):
        view = doc['bufferViews'][accessor['bufferView']]
        n = width[accessor['type']]
        start = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
        a = np.frombuffer(blob, types[accessor['componentType']], accessor['count'] * n, start).reshape(-1, n)
        role = roles[i]
        if role == 'POSITION':
            q = np.round(a / STEP).astype(np.int16)
            accessor.update(componentType=5122, min=q.min(axis=0).tolist(), max=q.max(axis=0).tolist())
            accessor['bufferView'] = store(padded(q), 34962, 8)
        elif role == 'NORMAL':
            accessor.update(componentType=5120, normalized=True)
            accessor['bufferView'] = store(padded(np.round(a * 127).astype(np.int8)), 34962, 4)
        elif role == 'COLOR_0':
            accessor.update(componentType=5121, normalized=True, type='VEC4')
            full = np.iinfo(a.dtype).max if a.dtype != np.float32 else 1
            a = a if n == 4 else np.concatenate([a, np.full((len(a), 1), full, a.dtype)], axis=1)
            accessor['bufferView'] = store(np.round(a / full * 255).astype(np.uint8), 34962, 4)
        else:
            accessor['bufferView'] = store(a, 34963)
        accessor.pop('byteOffset', None)
    for node in doc['nodes']:
        if 'mesh' in node:
            node['scale'] = [STEP] * 3
    doc['bufferViews'] = views
    doc['buffers'] = [{'byteLength': size}]
    for key in ('extensionsUsed', 'extensionsRequired'):
        doc[key] = sorted({*doc.get(key, []), 'KHR_mesh_quantization'})
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + size))
        f.write(struct.pack('<I4s', len(text), b'JSON') + text)
        f.write(struct.pack('<I4s', size, b'BIN\0') + b''.join(chunks))


def export_glb(path=None):
    path = os.path.normpath(path or GLB)
    bpy.ops.export_scene.gltf(
        filepath=path,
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
    shrink(path)


if __name__ == '__main__':
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
    export_glb()
