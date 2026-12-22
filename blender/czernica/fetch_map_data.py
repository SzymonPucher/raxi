"""Downloads the open map data for Czernica and writes it as map_data.json.

Source: Overture Maps (OpenStreetMap and Microsoft building footprints, ODbL / CC-BY), read straight
from the public bucket with ranged requests, so only the few row groups that touch the village are
transferred. Ground heights come from the public terrain tiles (terrarium). Coordinates are converted to game metres: +x east, +z south, origin at ORIGIN.

    python fetch_map_data.py [release]      needs: requests pyarrow shapely numpy pillow
"""
import concurrent.futures as cf
import io
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq
import requests
from PIL import Image
from shapely import wkb
from shapely.geometry import box
from shapely.ops import transform

from ground import COARSE, X0, X1, Z0, Z1

RELEASE = sys.argv[1] if len(sys.argv) > 1 else '2026-12-16.0'
BUCKET = 'https://overturemaps-us-west-2.s3.amazonaws.com/'
WEST, SOUTH, EAST, NORTH = 17.214, 51.030, 17.285, 51.066
ORIGIN = (51.0478, 17.2415)
KX, KZ = 111320 * math.cos(math.radians(ORIGIN[0])), 111320
EXTENT = box(X0 - 60, Z0 - 60, X1 + 60, Z1 + 60)
OUT = Path(__file__).with_name('map_data.json')
FOOTER = 600_000

http = requests.Session()
http.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=48, max_retries=4))


class RangedFile(io.RawIOBase):
    """A bucket object that reads like a local file; the parquet footer is fetched up front."""

    def __init__(self, key, size):
        self.key, self.size, self.pos = key, size, 0
        self.tail_at = max(0, size - FOOTER)
        self.tail = self._get(self.tail_at, size - self.tail_at)

    def _get(self, start, count):
        rng = {'Range': f'bytes={start}-{start + count - 1}'}
        return http.get(BUCKET + self.key, headers=rng, timeout=60).content

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        return self.pos

    def readinto(self, buffer):
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)

    def read(self, count=-1):
        left = self.size - self.pos
        count = left if count < 0 else min(count, left)
        if count <= 0:
            return b''
        if self.pos >= self.tail_at:
            start = self.pos - self.tail_at
            data = self.tail[start:start + count]
        else:
            data = self._get(self.pos, count)
        self.pos += count
        return data


def list_files(theme, kind):
    prefix, token, files = f'release/{RELEASE}/theme={theme}/type={kind}/', None, []
    while True:
        query = {'list-type': '2', 'prefix': prefix}
        if token:
            query['continuation-token'] = token
        page = http.get(BUCKET, params=query).text
        files += [(k, int(s)) for k, s in re.findall(r'<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>', page)]
        more = re.search(r'<NextContinuationToken>([^<]*)', page)
        if not more:
            return files
        token = more.group(1)


def groups_in_box(file):
    meta = pq.ParquetFile(RangedFile(*file)).metadata
    column = {meta.schema.column(i).path: i for i in range(meta.num_columns)}
    hits = []
    for g in range(meta.num_row_groups):
        def stat(name):
            return meta.row_group(g).column(column[f'bbox.{name}']).statistics
        if (stat('xmin').min <= EAST and stat('xmax').max >= WEST
                and stat('ymin').min <= NORTH and stat('ymax').max >= SOUTH):
            hits.append((file, g))
    return hits


def read_group(job):
    file, group = job
    table = pq.ParquetFile(RangedFile(*file)).read_row_group(group)
    def side(name):
        return pc.struct_field(table['bbox'], name)
    inside = pc.and_(
        pc.and_(pc.less_equal(side('xmin'), EAST), pc.greater_equal(side('xmax'), WEST)),
        pc.and_(pc.less_equal(side('ymin'), NORTH), pc.greater_equal(side('ymax'), SOUTH)))
    return table.filter(inside).to_pylist()


def fetch(theme, kind):
    with cf.ThreadPoolExecutor(40) as pool:
        jobs = [j for hits in pool.map(groups_in_box, list_files(theme, kind)) for j in hits]
    with cf.ThreadPoolExecutor(12) as pool:
        rows = [r for part in pool.map(read_group, jobs) for r in part]
    print(kind, len(rows))
    for r in rows:
        r['geometry'] = wkb.loads(r['geometry'])
    return rows


def to_game(geometry):
    return transform(lambda x, y, z=None: ((x - ORIGIN[1]) * KX, -(y - ORIGIN[0]) * KZ), geometry)


def rounded(coords):
    return [[round(x, 2), round(z, 2)] for x, z in coords]


def primary_name(row):
    return (row.get('names') or {}).get('primary')


def parts(geometry, kind):
    if geometry.geom_type == kind:
        return [geometry]
    return [g for g in getattr(geometry, 'geoms', []) if g.geom_type == kind]


def convert(rows_of):
    data = {'source': f'Overture Maps {RELEASE} (OpenStreetMap contributors, ODbL)', 'origin': ORIGIN}

    def near(row):
        row['g'] = to_game(row['geometry'])
        return row['g'].intersects(EXTENT)

    data['ways'] = [{
        'name': primary_name(r), 'kind': r['subtype'], 'cls': r['class'], 'sub': r['subclass'],
        'pts': rounded(r['g'].coords),
        'joints': [[c['connector_id'][:13], round(c['at'], 6)] for c in r['connectors'] or []],
        'surface': [[s['value'], s['between']] for s in r['road_surface'] or []],
        'flags': [[f['values'], f['between']] for f in (r['road_flags'] or r['rail_flags'] or [])],
    } for r in rows_of['segment'] if near(r)]
    data['buildings'] = [{
        'id': r['id'], 'cls': r['class'], 'name': primary_name(r), 'floors': r['num_floors'],
        'height': r['height'],
        'poly': rounded(max(parts(r['g'], 'Polygon'), key=lambda p: p.area).exterior.coords[:-1]),
    } for r in rows_of['building'] if near(r)]
    data['addresses'] = [{
        'street': r['street'], 'number': r['number'], 'at': rounded(r['g'].coords)[0],
        'town': (r['address_levels'] or [{}])[-1].get('value'),
    } for r in rows_of['address'] if near(r)]
    for key, theme_rows in (('areas', ['land_use', 'land', 'water']), ('infra', ['infrastructure'])):
        data[key] = []
        for kind in theme_rows:
            for r in rows_of[kind]:
                if not near(r):
                    continue
                for shape, tag in (('Polygon', 'poly'), ('LineString', 'line'), ('Point', 'at')):
                    for g in parts(r['g'], shape):
                        if shape == 'Polygon':
                            g = g.intersection(EXTENT.buffer(200))
                        for piece in parts(g, shape):
                            coords = piece.exterior.coords[:-1] if shape == 'Polygon' else piece.coords
                            data[key].append({
                                'layer': kind, 'sub': r['subtype'], 'cls': r.get('class'),
                                'name': primary_name(r), 'shape': tag, 'pts': rounded(coords),
                                **({'holes': [rounded(h.coords[:-1]) for h in piece.interiors]}
                                   if shape == 'Polygon' and piece.interiors else {})})
    return data


def fetch_heights(zoom=14, blur=95.0):
    """Ground heights in metres on a coarse grid, smoothed because the source includes tree crowns."""
    n = 2 ** zoom
    metres = 40075016.7 * math.cos(math.radians(ORIGIN[0])) / n / 256

    def pixel(x, z):
        lat, lon = ORIGIN[0] - z / KZ, ORIGIN[1] + x / KX
        row = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2
        return (lon + 180) / 360 * n * 256, row * n * 256

    reach = 3 * blur
    (left, top), (right, bottom) = pixel(X0 - reach, Z0 - reach), pixel(X1 + reach, Z1 + reach)
    tx, ty = int(left // 256), int(top // 256)
    rows = []
    for row in range(ty, int(bottom // 256) + 1):
        tiles = []
        for col in range(tx, int(right // 256) + 1):
            url = f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{col}/{row}.png'
            rgb = np.asarray(Image.open(io.BytesIO(http.get(url, timeout=60).content)).convert('RGB'), float)
            tiles.append(rgb[..., 0] * 256 + rgb[..., 1] + rgb[..., 2] / 256 - 32768)
        rows.append(np.hstack(tiles))
    heights = np.vstack(rows)
    reach_px = int(2.5 * blur / metres)
    kernel = np.exp(-0.5 * (np.arange(-reach_px, reach_px + 1) * metres / blur) ** 2)
    kernel /= kernel.sum()
    grid = []
    for z in np.arange(Z0, Z1 + 1, COARSE):
        line = []
        for x in np.arange(X0, X1 + 1, COARSE):
            u, v = pixel(x, z)
            u, v = int(u - tx * 256), int(v - ty * 256)
            patch = heights[v - reach_px:v + reach_px + 1, u - reach_px:u + reach_px + 1]
            line.append(round(float(kernel @ patch @ kernel), 2))
        grid.append(line)
    return {'step': COARSE, 'rows': grid}


if __name__ == '__main__':
    rows = {kind: fetch(theme, kind) for theme, kind in (
        ('transportation', 'segment'), ('buildings', 'building'), ('addresses', 'address'),
        ('base', 'land_use'), ('base', 'land'), ('base', 'water'), ('base', 'infrastructure'))}
    data = convert(rows)
    data['heights'] = fetch_heights()
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    print(OUT, OUT.stat().st_size)
