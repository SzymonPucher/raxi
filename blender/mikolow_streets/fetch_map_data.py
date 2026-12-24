"""Downloads the open map data along the modelled streets and around the station again and writes it as map_data.json.

Source: Overture Maps (OpenStreetMap contributors, ODbL). The download itself is done by the script for Czernica; this one tells it
where Mikołów is and keeps what lies near the streets, whose courses come from game_map.json.

    python blender/mikolow_streets/fetch_map_data.py [release]      needs: requests pyarrow shapely numpy pillow
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).parent
STREETS = ('Stolarska', 'Dąbrowskiego', 'Okrzei', 'Krótka', 'Kwietna', 'Cieszyńska', 'Beskidzka')
REACH = 130          # metres on both sides of a street
STATION = box(-430, -430, -140, -95)          # the railway station, the bus station and what surrounds them
ORIGIN = (50.1704, 18.9039)          # the zero point of the game map, on the Rynek
THEMES = (('transportation', 'segment'), ('buildings', 'building'), ('addresses', 'address'),
          ('base', 'land_use'), ('base', 'land'), ('base', 'water'), ('base', 'infrastructure'))


def downloader():
    """The script for Czernica, set to Mikołów."""
    folder = HERE.parent / 'czernica'
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location('czernica_map_data', folder / 'fetch_map_data.py')
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    source.WEST, source.SOUTH, source.EAST, source.NORTH = 18.874, 50.158, 18.924, 50.183
    source.ORIGIN, source.KX = ORIGIN, source.KZ * math.cos(math.radians(ORIGIN[0]))
    source.EXTENT = box(-1960, -1310, 1360, 1160)
    return source


def main():
    roads = json.loads((HERE / 'game_map.json').read_text())['roads']
    near = unary_union([LineString([r['a'], r['b']]) for r in roads if any(name in r['name'] for name in STREETS)]).buffer(REACH).union(STATION)
    shapely.prepare(near)

    def picked(rows, *keys, shape=lambda row: row['shape'], points='pts'):
        for row in rows:
            pts, kind = row[points], shape(row)
            form = Point(pts[0]) if kind == 'at' else Polygon(pts).buffer(0) if kind == 'poly' and len(pts) > 2 else LineString(pts)
            if near.intersects(form):
                yield {**{key: row[key] for key in keys}, points: pts}

    source = downloader()
    data = source.convert({kind: source.fetch(theme, kind) for theme, kind in THEMES})
    kept = {
        'source': data['source'], 'origin': data['origin'],
        'buildings': [{**b, 'id': b['id'][:8]} for b in picked(data['buildings'], 'id', 'cls', 'name', 'floors', 'height', shape=lambda _: 'poly', points='poly')],
        'addresses': [{key: a[key] for key in ('street', 'number', 'at')} for a in data['addresses'] if near.contains(Point(a['at']))],
        'ways': list(picked(data['ways'], 'name', 'kind', 'cls', 'sub', shape=lambda _: 'line')),
        'areas': list(picked(data['areas'], 'layer', 'cls', 'shape')),
        'infra': list(picked(data['infra'], 'cls', 'shape')),
    }
    (HERE / 'map_data.json').write_text(json.dumps(kept, ensure_ascii=False, separators=(',', ':')))
    print({key: len(rows) for key, rows in kept.items()})


if __name__ == '__main__':
    main()
