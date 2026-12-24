"""Writes the streets for the game: src/assets/mikolow/streets.pack from mikolow_streets.blend.

    python blender/mikolow_streets/export.py

Everything is read from the .blend file, so changes made by hand in Blender are exported too. Objects are
merged into square tiles, because one large mesh is much cheaper to draw than a hundred small ones. Copies
of kit parts (trees, lamps, cars) stay separate in the file and are merged by the game when it starts.

The file is gzipped: the length of a JSON header, the header, then the numbers of all meshes one after the
other. Each column of numbers is stored as differences from one vertex to the next, which packs well.
"""
import gzip
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pictures import CUTOUT_LAYER, CUTOUTS, FENCES, GLOSSY, LAYER, OUT, PAVINGS, SINGLE_LEAVES, SURFACES  # noqa: E402

BLEND = os.path.join(HERE, 'mikolow_streets.blend')
STEPS = 200           # positions are whole 5 mm steps from the middle of the tile
KIT_STEPS = 1000
UV_STEPS = 256
# Walls, hedges and guard rails among the things that are left out far away. Posts and plinths are too thin for the shadow map.
SHADY = ('Foliage', 'Brick', 'SplitStone', 'Boards', 'Slats', 'Plaster', 'Panel', 'Guardrail')
# Seen from as far away as a fence, because hardly anything stands behind them that could take their place.
FAR_LEAVES = ('Creeper', 'Corn', 'Graffiti', 'Strands', 'Fringes')
TILE = {'solid': 128, 'near': 128, 'mid': 128, 'far': 128, 'paint': 256, 'fence': 256, 'leaf': 64}          # edge of the map squares by kind


def read(obj):
    """All triangles of an object in the game's axes, one row per corner."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    if n == 0:
        return None
    corners, slots = np.empty(n * 3, np.int32), np.empty(n, np.int32)
    mesh.loop_triangles.foreach_get('loops', corners)
    mesh.loop_triangles.foreach_get('material_index', slots)
    loops = len(mesh.loops)
    vertex, points = np.empty(loops, np.int32), np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.loops.foreach_get('vertex_index', vertex)
    mesh.vertices.foreach_get('co', points)
    normals, uv, colour = np.empty(loops * 3, np.float32), np.empty(loops * 2, np.float32), np.empty(loops * 4, np.float32)
    mesh.corner_normals.foreach_get('vector', normals)
    mesh.uv_layers[0].data.foreach_get('uv', uv)
    mesh.color_attributes[0].data.foreach_get('color', colour)
    world = np.array(obj.matrix_world)
    p = points.reshape(-1, 3)[vertex] @ world[:3, :3].T + world[:3, 3]
    q = normals.reshape(-1, 3) @ np.linalg.inv(world[:3, :3])
    q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    names = [m.name for m in mesh.materials]
    kinds = []
    for name in names:
        picture, *flags = name.split('.')
        if picture in CUTOUTS:
            far = CUTOUT_LAYER[picture] < FENCES or picture in FAR_LEAVES
            kinds.append(('fence' if far else 'leaf', CUTOUT_LAYER[picture], 'tint' in flags, False))
        else:
            kinds.append((next((f for f in flags if f != 'tint'), 'solid'), LAYER[picture], 'tint' in flags, picture in SHADY))
    return dict(pos=np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1), nrm=np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1),
                uv=np.stack([uv[0::2], 1 - uv[1::2]], 1), rgb=colour.reshape(-1, 4)[:, :3], tris=corners.reshape(-1, 3), slot=slots, kinds=kinds)


class Bundle:
    """Triangles for one mesh of the game. Those that throw shadows are kept in front, so that the game can tell them apart."""

    def __init__(self):
        self.parts = {True: [], False: []}

    def add(self, data, tris, layer, tint, shadow):
        if len(tris):
            corner = tris.ravel()
            n = len(corner)
            self.parts[shadow].append(np.column_stack([data['pos'][corner], data['nrm'][corner], data['uv'][corner], data['rgb'][corner],
                                                       np.full(n, layer, float), np.full(n, float(tint))]))

    def pack(self, origin, steps, tinted=False):
        rows = np.concatenate([*self.parts[True], *self.parts[False]])
        split = sum(len(p) for p in self.parts[True])
        q = np.column_stack([np.round((rows[:, :3] - origin) * steps), np.round(rows[:, 3:6] * 127), np.round(rows[:, 6:8] * UV_STEPS),
                             np.round(np.sqrt(rows[:, 8:11].clip(0, 1)) * 255), rows[:, 11:]]).astype(np.int64)
        assert abs(q[:, :3]).max() < 32768, f'a mesh is too large for its tile: {abs(q[:, :3]).max() / steps:.0f} m'
        assert abs(q[:, 6:8]).max() < 32768, 'a texture repeats too often on one face'
        _, first, back = np.unique(q, axis=0, return_index=True, return_inverse=True)
        order = np.argsort(first)
        place = np.empty(len(order), np.int64)
        place[order] = np.arange(len(order))
        q, index = q[first[order]], place[back.ravel()]
        out = []
        for i in range(3):
            out.append(differences(q[:, i], np.int16))
        for i in range(3, 6):
            out.append(differences(q[:, i], np.int8))
        for i in (6, 7):
            out.append(differences(q[:, i], np.int16))
        for i in range(8, 12):
            out.append(differences(q[:, i], np.uint8))
        if tinted:
            out.append(differences(q[:, 12], np.uint8))
        out.append(differences(index, np.uint16 if len(q) < 65536 else np.uint32))
        return dict(vertices=len(q), indices=len(index), split=split), out


def differences(values, kind):
    bits = np.dtype(kind).itemsize * 8
    delta = np.diff(values, prepend=0) & ((1 << bits) - 1)
    data = delta.astype(f'<u{bits // 8}').tobytes()
    return data + b'\0' * (-len(data) % 4)


def export(blend=BLEND, target=os.path.join(OUT, 'streets.pack')):
    import bpy
    if bpy.data.filepath != blend:
        bpy.ops.wm.open_mainfile(filepath=blend)
    bpy.context.view_layer.update()
    tiles, kit, copies, wires = {}, {}, [], []
    kit_names = [o.name for o in bpy.data.collections['Kit'].objects] if 'Kit' in bpy.data.collections else []
    counts = {}
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        if 'copy' in obj:
            m = np.array(obj.matrix_world)
            name = obj.data.name
            yaw = math.atan2(m[1, 0], m[0, 0])
            size = math.hypot(m[0, 0], m[1, 0])
            tint = [round(math.sqrt(min(1, max(0, c))) * 255) for c in obj.color[:3]]
            copies.append((name, m[0, 3], m[2, 3], -m[1, 3], yaw, size, m[2, 2] / size, tint))
            continue
        tier = obj.get('tier', 'solid')
        if tier == 'wire':
            w = np.array(obj.matrix_world)
            pts = [w[:3, :3] @ np.array(v.co) + w[:3, 3] for v in obj.data.vertices]
            wires.append([[round(float(p[0]), 2), round(float(p[2]), 2), round(float(-p[1]), 2)] for p in pts])
            continue
        data = read(obj)
        if data is None:
            continue
        if obj.name in kit_names:
            parts = kit.setdefault(obj.data.name, {})
            data['pos'] = data['pos'] - np.array([obj.location[0], obj.location[2], -obj.location[1]])
        low, high = data['pos'].min(0), data['pos'].max(0)
        # Long things such as verges are divided among the tiles, everything else stays in one piece.
        middles = data['pos'][data['tris']].mean(1) if max(high - low) > 48 else None
        stand_in = any(kind == 'far' for kind, *_ in data['kinds'])
        for k, (kind, layer, tint, shady) in enumerate(data['kinds']):
            tris = data['tris'][data['slot'] == k]
            if obj.name in kit_names:
                # Where there is a simple shape for far away, its shadow will do close up, too.
                parts.setdefault(kind, Bundle()).add(data, tris, layer, tint, kind in ('solid', 'far') or kind == 'mid' and not stand_in)
                continue
            if tier == 'paint':
                kind = 'paint'
            side = TILE[kind]
            at = middles[data['slot'] == k] if middles is not None else np.tile((low + high) / 2, (len(tris), 1))
            cells = np.floor(at[:, [0, 2]] / side).astype(int)
            for cell in np.unique(cells, axis=0):
                bundle = tiles.setdefault((kind, *cell.tolist()), Bundle())
                bundle.add(data, tris[(cells == cell).all(1)], layer, False, tier != 'ground' and (kind == 'solid' or kind == 'mid' and shady))
            counts[kind] = counts.get(kind, 0) + len(tris)
    blob, meshes = [], []
    for (kind, ix, iz), bundle in sorted(tiles.items()):
        side = TILE[kind]
        heights = np.concatenate([p[:, 1] for part in bundle.parts.values() for p in part])
        origin = np.array([(ix + 0.5) * side, float(round((heights.min() + heights.max()) / 2)), (iz + 0.5) * side])
        info, data = bundle.pack(origin, STEPS)
        meshes.append(dict(kind=kind, at=origin.tolist(), **info))
        blob += data
    parts = []
    for name, kinds in kit.items():
        for kind, bundle in kinds.items():
            info, data = bundle.pack(np.zeros(3), KIT_STEPS, True)
            parts.append(dict(name=name, kind=kind, **info))
            blob += data
    names = sorted({c[0] for c in copies})
    if copies:
        blob.append(np.array([[c[1], c[2], c[3], c[4], c[5], c[6]] for c in copies], '<f4').tobytes())
        blob.append(np.array([[names.index(c[0]), *c[7]] for c in copies], np.uint8).tobytes())
    notes = json.loads(bpy.data.texts['for the game'].as_string())
    header = json.dumps(dict(steps=STEPS, kitSteps=KIT_STEPS, tiles=TILE, meshes=meshes, parts=parts,
                             names=names, copies=len(copies), wires=wires, **notes), separators=(',', ':')).encode()
    header += b' ' * (-len(header) % 4)
    raw = struct.pack('<I', len(header)) + header + b''.join(blob)
    with open(target, 'wb') as file:
        file.write(gzip.compress(raw, 9, mtime=0))
    write_layers()
    print(f'{len(meshes)} meshes, {counts} triangles, {len(copies)} copies of {len(names)} parts, '
          f'{len(raw) / 1e6:.1f} MB, packed {os.path.getsize(target) / 1e6:.2f} MB')


def write_layers():
    """The numbers that the game has to know about the texture sheets."""
    first_shown = next(i for i, size in enumerate(SURFACES.values()) if size == 0)
    with open(os.path.join(OUT, 'streetLayers.json'), 'w', encoding='utf-8') as file:
        json.dump(dict(surfaces=len(SURFACES), cutouts=len(CUTOUTS), firstShown=first_shown, glossy=min(GLOSSY.values()), fences=FENCES, twigs=SINGLE_LEAVES,
                       pavings=[LAYER[name] for name in PAVINGS]), file)
        file.write('\n')


if __name__ == '__main__':
    export()
