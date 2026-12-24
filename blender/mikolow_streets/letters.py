"""Block letters as shapes, for signs and road markings that have to stay sharp close up.

Every letter is drawn with a pen of even width inside a box one unit high.
"""
import math

import shapely
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union


def _arc(cx, cy, rx, ry, a0, a1, steps=6):
    return [(cx + math.cos(math.radians(a0 + (a1 - a0) * k / steps)) * rx, cy + math.sin(math.radians(a0 + (a1 - a0) * k / steps)) * ry) for k in range(steps + 1)]


# Strokes of each letter and its width; y runs upwards.
STROKES = {
    'A': (0.72, [[(0, 0), (0.36, 1), (0.72, 0)], [(0.13, 0.33), (0.59, 0.33)]]),
    'B': (0.58, [[(0, 0), (0, 1), (0.28, 1), *_arc(0.28, 0.76, 0.26, 0.24, 90, -90, 5)[1:-1], (0.28, 0.52), (0, 0.52)], [(0.28, 0.52), *_arc(0.3, 0.26, 0.28, 0.26, 90, -90, 5)[1:-1], (0.3, 0), (0, 0)]]),
    'C': (0.66, [_arc(0.36, 0.5, 0.36, 0.5, 48, 312, 9)]),
    'D': (0.66, [[(0, 0), (0, 1), (0.28, 1), *_arc(0.28, 0.5, 0.38, 0.5, 90, -90, 7)[1:-1], (0.28, 0), (0, 0)]]),
    'E': (0.54, [[(0.54, 1), (0, 1), (0, 0), (0.54, 0)], [(0, 0.52), (0.46, 0.52)]]),
    'I': (0.0, [[(0, 0), (0, 1)]]),
    'K': (0.62, [[(0, 0), (0, 1)], [(0.58, 1), (0, 0.42)], [(0.2, 0.6), (0.62, 0)]]),
    'L': (0.5, [[(0, 1), (0, 0), (0.5, 0)]]),
    'M': (0.8, [[(0, 0), (0, 1), (0.4, 0.35), (0.8, 1), (0.8, 0)]]),
    'N': (0.64, [[(0, 0), (0, 1), (0.64, 0), (0.64, 1)]]),
    'O': (0.74, [_arc(0.37, 0.5, 0.37, 0.5, 0, 360, 14)]),
    'P': (0.58, [[(0, 0), (0, 1), (0.3, 1), *_arc(0.3, 0.74, 0.28, 0.26, 90, -90, 5)[1:-1], (0.3, 0.48), (0, 0.48)]]),
    'R': (0.6, [[(0, 0), (0, 1), (0.3, 1), *_arc(0.3, 0.74, 0.28, 0.26, 90, -90, 5)[1:-1], (0.3, 0.48), (0, 0.48)], [(0.28, 0.48), (0.6, 0)]]),
    'S': (0.6, [[*_arc(0.31, 0.75, 0.27, 0.25, 35, 270, 7), *_arc(0.29, 0.25, 0.3, 0.25, 90, -145, 7)]]),
    'T': (0.62, [[(0.31, 0), (0.31, 1)], [(0, 1), (0.62, 1)]]),
    'U': (0.64, [[(0, 1), (0, 0.32), *_arc(0.32, 0.32, 0.32, 0.32, 180, 360, 6)[1:-1], (0.64, 0.32), (0.64, 1)]]),
    'V': (0.68, [[(0, 1), (0.34, 0), (0.68, 1)]]),
    'W': (0.98, [[(0, 1), (0.24, 0), (0.49, 0.9), (0.74, 0), (0.98, 1)]]),
    'X': (0.62, [[(0, 0), (0.62, 1)], [(0, 1), (0.62, 0)]]),
    'Z': (0.58, [[(0, 1), (0.58, 1), (0, 0), (0.58, 0)]]),
    'Ł': (0.5, [[(0, 1), (0, 0), (0.5, 0)], [(-0.12, 0.36), (0.3, 0.64)]]),
    'Ó': (0.74, [_arc(0.37, 0.5, 0.37, 0.5, 0, 360, 14), [(0.34, 1.1), (0.5, 1.28)]]),
    '+': (0.5, [[(0.25, 0.22), (0.25, 0.78)], [(-0.03, 0.5), (0.53, 0.5)]]),
    '1': (0.3, [[(0.16, 0), (0.16, 1), (0, 0.86)], [(0, 0), (0.32, 0)]]),
    '3': (0.54, [[*_arc(0.26, 0.75, 0.24, 0.25, 150, -75, 8), *_arc(0.26, 0.26, 0.28, 0.26, 75, -150, 8)]]),
    '5': (0.54, [[(0.5, 1), (0.06, 1), (0.02, 0.52), *_arc(0.25, 0.31, 0.29, 0.31, 118, -150, 9)]]),
    '6': (0.54, [_arc(0.27, 0.3, 0.27, 0.3, 0, 360, 12), [*_arc(0.46, 0.34, 0.46, 0.66, 88, 172, 6)]]),
}


def word(text, pen=0.17, gap=0.2):
    """The outline of a word in the plane, one unit high and beginning at x = 0. Returns the shape and its length."""
    shapes, x = [], pen / 2
    for letter in text:
        if letter == ' ':
            x += 0.5
            continue
        wide, strokes = STROKES[letter]
        inner = 1 - pen          # the pen reaches as far as the edge of the box
        for points in strokes:
            line = LineString([(x + u, pen / 2 + v * inner) for u, v in points])
            closed = math.dist(line.coords[0], line.coords[-1]) < 1e-6
            shapes.append(Polygon(line).exterior.buffer(pen / 2, join_style='mitre', mitre_limit=1.6) if closed
                          else line.buffer(pen / 2, cap_style='flat' if letter not in 'ILTE+' else 'square', join_style='mitre', mitre_limit=1.6))
        x += wide + pen + gap
    return unary_union(shapes).intersection(shapely.box(-1, 0, x + 1, 1.35)), x - gap - pen / 2


def triangles(shape):
    """The shape cut into triangles, each a list of three points."""
    return [list(t.exterior.coords)[:3] for part in shapely.get_parts(shape) if part.geom_type == 'Polygon'
            for t in shapely.get_parts(shapely.constrained_delaunay_triangles(part.simplify(0.006)))]


def put(m, text, high, origin, right, up, pen=0.17, middle=False, gap=0.2):
    """Lays a word on a plane: `origin` is its lower left corner, or with `middle` the middle of its foot."""
    shape, long = word(text, pen, gap)
    start = -long / 2 if middle else 0.0
    n = (right[1] * up[2] - right[2] * up[1], right[2] * up[0] - right[0] * up[2], right[0] * up[1] - right[1] * up[0])
    for corners in triangles(shape):
        m.towards([tuple(origin[i] + right[i] * (start + u) * high + up[i] * v * high for i in range(3)) for u, v in corners], n)
    return long * high
