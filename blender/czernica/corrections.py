"""What stands in Jeszkowice today but is missing from the map data, and the other way round.

Read off the 2026 state aerial photo and Street View. Applied when the generator loads map_data.json,
so that a fresh download of the map data does not lose it.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# Torn down, or never a building at all (one is a sand court); beginnings of the ids.
GONE = ('462391b7', '390120a7', 'b908d953', '4a13a5ae')


def turned(x, z, width, depth, degrees):
    """Corners of a rectangle around (x, z), its width running `degrees` clockwise from east."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(round(x + a * width / 2 * c - b * depth / 2 * s, 2), round(z + a * width / 2 * s + b * depth / 2 * c, 2))
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


# id (told apart by its first eight letters): (corners, roof type and colour as in survey.json, storeys, class)
ADDED = {
    'jelcz_25': ([(-1572.85, -539.2), (-1564.6, -537.25), (-1571.75, -507.55), (-1581.4, -509.75)], ('G', 'orange'), 2, 'house'),
    'jelcz_13': (turned(-1417.8, -505.6, 11.6, 10.4, 15), ('G', 'red'), 2, 'house'),
    'hall_wht': ([(-1307.2, -554.85), (-1277.5, -544.1), (-1281.35, -532.85), (-1302.25, -540.8)], ('F', 'white'), 1, 'commercial'),
    'hall_gry': ([(-1309.1, -546.9), (-1302.25, -544.1), (-1309.1, -526.25), (-1317.65, -529.55)], ('F', 'light'), 1, 'commercial'),
    'wiejs_04': (turned(-1425.2, -735.9, 8.4, 11.2, 12), ('F', 'white'), 1, 'house'),
    'orzec_04': (turned(-1738.5, -697, 14.6, 9.6, 14), ('G', 'maroon'), 1, 'house'),
    'greenhs1': (turned(-1544.2, -690.6, 6.2, 11.4, 14), ('F', 'white'), 1, 'greenhouse'),
    'glown_24': ([(-1263.75, -918.7), (-1252.75, -922.5), (-1249.2, -909.0), (-1260.2, -904.4)], ('G', 'redbrown'), 2, 'house'),
    'glown_17': (turned(-1261.7, -839.2, 10.6, 9.4, 20), ('G', 'grey'), 1, 'house'),
    'wspol_21': ([(-1164.75, -850.75), (-1156.5, -868.6), (-1148.8, -865.9), (-1157.0, -845.8)], ('G', 'anthracite'), 1, 'house'),
    'wspol_29': (turned(-1102.4, -989, 9.6, 13.4, 22), ('G', 'anthracite'), 1, 'house'),
    'wspol_27': (turned(-1110.4, -970.6, 7.4, 12.4, 22), ('G', 'grey'), 1, 'house'),
    'sezam_15': (turned(-1705.8, -868.7, 10.4, 13.8, 9), ('G', 'anthracite'), 2, 'house'),
    'sezam_17': (turned(-1708.6, -847.5, 10.4, 13.8, 9), ('G', 'anthracite'), 2, 'house'),
}


def load():
    """The map data and the survey with these corrections."""
    data = json.load(open(os.path.join(HERE, 'map_data.json')))
    survey = json.load(open(os.path.join(HERE, 'survey.json')))
    data['buildings'] = [b for b in data['buildings'] if not b['id'].startswith(GONE)]
    for key, (corners, roof, floors, cls) in ADDED.items():
        data['buildings'].append(dict(id=key, cls=cls, name=None, floors=floors, height=None, poly=[list(p) for p in corners]))
        survey['roofs'][key] = list(roof)
    return data, survey
