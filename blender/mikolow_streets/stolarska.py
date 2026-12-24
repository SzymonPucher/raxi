"""ul. Stolarska: a housing estate of low blocks and terraces around a loop, with rows of garages south of it.

Colours, fences and parking bays were noted down in Street View (December 2026); outlines come from OpenStreetMap.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from houses import dots, outer_stairs, ribbon_sections
from land import Street
from quarter import Quarter, typical

CLARET = 'panel=PicketsArch:6e2027 high=1.5 post=Concrete:d6d3ca step=2.4 wide=0.16 tall=1.5 base=Concrete:cfccc3 low=0.28'
RED_PICKETS = 'panel=Pickets:8c3b33 high=1.2 post=Concrete:bdbab2 step=2.8 wide=0.34 tall=1.36 cap=d2cfc7 base=Concrete:b5b2aa low=0.3'
GREEN_MESH = 'panel=Mesh:2f5a40 high=1.15 post=Plain:2f5a40 step=2.5'
BALUSTERS = 'panel=Lattice:d9d6cc high=1.15 post=Concrete:cfccc2 step=2.2 wide=0.24 tall=1.25 cap=dedbd2 base=Concrete:cfccc2 low=0.3'
BRICK_ARCHED = 'panel=PicketsArch:5e2724 high=1.4 post=Brick:9a4e3a step=2.6 wide=0.4 tall=1.5 cap=4a3a36 base=Brick:9a4e3a low=0.4'
BRICK_IRON = 'panel=Bars:1f2226 high=1.3 post=Brick:a4553f step=2.8 wide=0.42 tall=1.45 cap=4a3a36 base=Brick:a4553f low=0.75'
DARK_PICKETS = 'panel=Pickets:4a3028 high=1.35 post=Brick:a8503a step=2.6 wide=0.4 tall=1.5 cap=b0603f base=Brick:a8503a low=0.35'
REEDS = 'panel=Slats:a58c62 high=1.5 post=Plain:5f5040 step=2.4 green=4c6b38'
GUARD_RAIL = 'panel=Guardrail:bcc1c4 foot=0.46 high=0.78 post=Plain:8d9396 step=3 wide=0.1 tall=0.72'

BLUE_BLOCK = dict(floors=3, storey=2.7, wall='a3b1b7', win='W', roof='gable', pitch=13, roof_look='RoofSheet:4c3d34', soffit='4a3c33', edge='43362e', over=1.0, over_end=0.7, plinth=0.75,
                  plinth_look='Concrete:5f6264', front='wswdwsw/wswzwsw/wswzwsw', back='wwbwbww/wwbwbww/wwbwbww', side='w.w/w.w/w.w', stripes=('7f97a8', 2.5, 21), striped=('front',), door='steel',
                  canopy='5b6468', corners='Plaster:c9ced0', chimneys=2, chimney='Brick:8a4a38', fence=GREEN_MESH, fence_side='none', sides='none', drive='none', plants='spruce@0.9 thuja@1.6*2 cone*2 bush*2 shrub*4 birch',
                  row='thuja:0.75:0.55')
PINK_BLOCK = dict(floors=3, storey=2.65, wall='Brick:c98f7c', win='W', roof='gable', pitch=10, roof_look='RoofSheet:4b3f39', soffit='54453b', edge='3f3630', over=0.55, over_end=0.5, plinth=0.7, face=90,
                  front='wwdww/wbbww/wbbww', back='wwwww/wwbbw/wwbbw', side='w..w/w..w/w..w', rail_look='Boards:7a4436', chimneys=2, chimney='Brick:9a5a48',
                  extras=[outer_stairs('left'), outer_stairs('right', colour='dfe6ec')], fence=RED_PICKETS, sides='none', drive='none', row='cone:3.0:1.15:1.2 ball:3.0:1.1:1.5',
                  plants='birch thuja@1.8*2 shrub*4 fruit*2 bush', apron=1.7)
OCHRE_BLOCK = dict(floors=3, storey=2.65, wall='cbb98e', win='W', roof='mono', pitch=7, fall='back', roof_look='RoofSheet:54443a', soffit='5c4a3e', edge='4a3a30', over=0.6, over_end=0.5, plinth=0.7,
                   front='wwdww/wbbww/wbbww', back='wwwww/wwbbw/wwbbw', side='w..w/w..w/w..w', rail_look='Boards:6a4a38', chimneys=2, fence=CLARET, sides=GREEN_MESH, drive='none',
                   row='tall_thuja:1.9:0.85:1.3', plants='spruce@1.15*3 birch thuja@1.7*2 bush*2 shrub*3', apron=1.7)
OLD_BLOCK = dict(floors=4, storey=2.75, wall='Plaster:b3aea2', win='W', edge='6d6a65', over=0.1, plinth=0.9, front='wwzww/wwzww/wwzww/wwzww', back='wwwww/wwwww/wwwww/wwwww', side='.w./.w./.w./.w.', chimneys=2,
                 fence='none', sides='none', drive='none', plants='fruit*3 bush*2 shrub*3')

LOOKS = {
    '365616cd': dict(name='Stolarska 21', floors=3, storey=2.95, wall='e9e7e1', win='A', edge='4d5054', over=0.04, edge_height=0.35, plinth=0.35, plinth_look='Plaster:55585c', stripes=('5d6065', 4.2, 8.6), striped=('back',),
                     fronts=[''] * 8, back='wwwwwwwdwwwwwww/wwwwwwwwwwwwwww/wwwwwwwwwwwwwww', side='w.w/w.w/w.w', extras=[ribbon_sections()],
                     chimneys=3, chimney='Plaster:d9d8d3', fence=GREEN_MESH + ' hedge=48672f:1.55', sides='none', drive='none', border=0, plants='young*4 shrub*3'),
    'b0e24655': dict(name='Stolarska transformer', floors=1, storey=2.7, wall='c9cac6', front='D.D', side='', back='', door='steel', canopy=None, edge='9da09e', plinth=0.12, plinth_look='Concrete:6a6b69', chimneys=0,
                     hatch=False, plot=False),
    '5e2f50a7': dict(name='Stolarska kiosk', floors=1, storey=2.6, wall='d3cfc3', front='D.', side='', back='', door='steel', canopy=None, edge='7d7a74', plinth=0.12, chimneys=0, hatch=False, plot=False),
    '7a1a1b39': dict(name='Stolarska 16 garage', floors=1, storey=2.5, wall='edd9bd', roof='gable', pitch=32, roof_look='RoofTile:6e2426', front='g', side='', back='', garage='7a4a34', garage_wide=True, canopy=None, plinth=0.05,
                     chimneys=0, plot=False, over=0.35),
    '70af8399': dict(name='Stolarska 16', floors=1.5, wall='e8cf9a', roof='gable', pitch=38, roof_look='RoofTile:a2453a', win='B', front='wwdww', side='ww', back='wbw', roof_front='D.k.D', roof_back='pp.k', chimneys=2,
                     chimney='Brick:9a4e3a', rail_look='Boards:5a3a2a', fence=DARK_PICKETS, drive='Pavers:a39a90', plants='roses*4 ball*3 shrub*4 fruit*3 spruce', plinth=0.4),
    '88d4670b': dict(name='Stolarska 14', floors=2.5, wall='d8a985', win='W', roof='flat', knee=1.1, front='wdw/wbw/sss', side='w.w/w.w/s.s', back='www/wbw', edge='43302a', over=0.35, plinth=0.7, plinth_look='Plaster:6b2c2e',
                     rail_look='RailingOrnate:2a2c2e', fence=BALUSTERS, sides='panel=Pickets:6a4636 high=1.3 post=Plain:5a3c30 step=2.4', drive='Pavers:a29a8f', plants='roses*5 ball*2 shrub*3 fruit*2 spruce'),
    '9fc78b0f': dict(name='Stolarska 12', floors=3, storey=2.75, wall='e9e4d4', win='B', roof='gable', pitch=16, roof_look='RoofSheet:5a4032', soffit='6a4a36', edge='4c382d', over=1.0, over_end=0.9, plinth=0.6, face=270,
                     front='wbwbw/wbwbw/wbwbw', back='wwdww/wwwww/wwwww', side='w.w.w/w.w.w/w.w.w', rail_look='Boards:8a6240', slab='Plain:2f7f7c', chimneys=2, chimney='Brick:9a5a42', fence=GREEN_MESH, sides='none',
                     drive='none', row='thuja:0.95:0.8', plants='birch*2 cone*3 shrub*3'),
    '045a10d7': dict(name='Stolarska 12a', floors=4, storey=2.7, wall='ece4d0', win='B', roof='mono', pitch=9, fall='back', roof_look='RoofSheet:5a4032', soffit='6a4a36', edge='4c382d', over=0.8, over_end=0.7, plinth=0.5, face=270,
                     bands=[(8.2, 10.9, 'd9a868')], front='wbw/wbw/wbw/wbw', back='wdw/www/www/www', side='w.w/w.w/w.w/w.w', rail_look='Boards:8a6240', slab='Plain:2f7f7c', gutter='2f7f7c', chimneys=1,
                     fence=REEDS, sides='none', drive='none', row='thuja:0.95:0.95', plants='birch cone*2 shrub*3'),
    'b22ac9a2': dict(name='Stolarska 17', floors=1.5, wall='Pebble:b9b4aa', roof='gable', pitch=42, roof_look='RoofTile:6b3a34', win='W', front='wdw', side='ww', back='ww', fence=BALUSTERS, row='tall_thuja:1.3:0.95:1.2',
                     drive='Slabs:a7a399', plants='fruit*3 bush*3 shrub*3'),
    '03846cdd': dict(name='Stolarska 15', floors=1.5, wall='Brick:b8705a', roof='gable', pitch=46, roof_look='RoofTile:45474a', win='B', front='wdw', side='ww', back='wb', fence='panel=Mesh:3e6b4c high=1.3 post=Plain:3e6b4c step=2.5',
                     drive='Gravel:aca79d', plants='bush*3 shrub*4 fruit*3 thicket'),
    'e89611ba': dict(name='Stolarska 20', floors=4, storey=2.75, wall='8b968a', win='W', edge='54423a', over=0.45, soffit='5a483e', plinth=0.5, stripes=('c39d92', 5.2, 10.4), face=270, front='wfwwfwwfwwfww/wfwwfwwfwwfww/wfwwfwwfwwfww/wfwwfwwfwwfww',
                     back='wwfwwdwwfwwww/wwfwwzwwfwwww/wwfwwzwwfwwww/wwfwwzwwfwwww', side='w.ww.w/w.ww.w/w.ww.w/w.ww.w', rail_look='Railing:232527', chimneys=3, chimney='Plaster:b0aaa0',
                     extras=[outer_stairs('right', colour='8a2f34', rail='8a2f34', roof='54423a'), outer_stairs('left', colour='8a2f34', rail='8a2f34', roof='54423a')], fence=REEDS, sides='none', drive='none',
                     plants='birch*2 young*3 shrub*5 bush*3 thuja@1.6*3', apron=1.7),
    '5e5dc844': {**BLUE_BLOCK, 'name': 'Stolarska 2', 'wall': 'b4b8b8'},
    'd633768e': {**BLUE_BLOCK, 'name': 'Stolarska 4', 'fence': 'hedge=4a6b34:1.0', 'row': None},
    'a7f270d7': {**BLUE_BLOCK, 'name': 'Stolarska 6'},
    'e083ff42': {**PINK_BLOCK, 'name': 'Stolarska 8'},
    '09824879': {**PINK_BLOCK, 'name': 'Stolarska 10', 'wall': 'Brick:c78a76'},
    '892d6292': {**PINK_BLOCK, 'name': 'Stolarska 22'},
    '3d9a99e6': {**PINK_BLOCK, 'name': 'Stolarska 24', 'wall': 'Brick:cc9682'},
    'b8cb7b2b': {**PINK_BLOCK, 'name': 'Stolarska 26', 'wall': 'Brick:c58874'},
    '83421206': {**OCHRE_BLOCK, 'name': 'Stolarska 11', 'wall': 'd6c9a6', 'extras': [outer_stairs('left'), outer_stairs('right')], 'fall': 'back'},
    '11fecea6': {**OCHRE_BLOCK, 'name': 'Stolarska 13'},
    '97242465': dict(name='Stolarska barn', floors=1, storey=4.1, wall='Brick:9a5442', roof='gable', pitch=30, roof_look='RoofTile:5e3a32', front='n.G.n', side='n.n', back='n.n.n', win='A', garage='4a3028', garage_boards=True, garage_wide=True,
                     plinth=0.25, canopy=None, chimneys=0, fence='none', sides='none', drive='Pavers:9c9890', plants='bush*3 thicket*2'),
    '68f1bfbe': dict(name='Stolarska 9', floors=2, wall='d9cfb4', roof='hip', pitch=26, roof_look='RoofTile:6a3a32', win='B', front='wdw/www', side='w.w/w.w', fence='none', plants='fruit*4 bush*3 spruce shrub*3'),
    '52c22191': dict(name='Stolarska 9 shed', floors=1, storey=2.7, wall='Brick:96604a', roof='mono', pitch=8, roof_look='Felt:5f5d5a', front='g.dn', side='', back='', garage='5a3c2c', garage_boards=True, canopy=None, plinth=0.08, chimneys=0, plot=False),
    '73cd7dc1': dict(name='Rybnicka 27', floors=1, storey=4.0, wall='d9b26a', roof='gable', pitch=14, roof_look='RoofSheet:5c4032', front='S.G', side='S.S', back='S.S.S', garage='6a4a36', garage_wide=True, plinth=0.3, canopy=None,
                     chimneys=0, yard='Gravel:bab5aa', fence='panel=Slatted:3a3432 high=1.5 post=Plain:332e2c step=2.4', plants='bush thicket*2'),
    '5efa2f60': {**OLD_BLOCK, 'name': 'Fabryczna 11', 'floors': 3}, 'e5d8ca5b': {**OLD_BLOCK, 'name': 'Fabryczna 13', 'floors': 3}, '46923c94': {**OLD_BLOCK, 'name': 'Fabryczna 15', 'floors': 3},
    '36e9d38e': {**OLD_BLOCK, 'name': 'Fabryczna 19', 'floors': 3, 'wall': 'Plaster:bdb7a8'},
    '32959810': dict(name='Mefta store', floors=1, storey=6.2, wall='Corrugated:dfe2e2', front='G..S..S..G', side='S..S', back='S..S..S', bands=[(4.9, 6.4, 'Corrugated:5a7fa6')], garage='8d9496', garage_wide=True, edge='6f7f8c', over=0.1,
                     chimneys=0, plot=False, plinth=0.3, roof_look='Felt:7b7d7d', hatch=False),
    '50c3e852': dict(name='Mefta hall', floors=1, storey=7.2, wall='Corrugated:d6d9da', front='S..S..S..G..S..S..S', side='S..G..S', back='S..S..S..S..S..S', bands=[(5.6, 7.4, 'Corrugated:5a7fa6')], garage='8d9496', garage_wide=True,
                     edge='6f7f8c', over=0.1, chimneys=0, plot=False, plinth=0.3, roof_look='Felt:7b7d7d', hatch=False),
}

GARAGE_POSTS = {'a6116dea': 'd8c9a4', 'c064b642': 'c98a78', '700e434e': '9fb8b0', 'ef37532e': 'b5b46a', '2bb293f1': '5e6a5c', '6433951b': 'd3c7a8', 'f08f366f': 'c4b79a'}
TERRACES = {'1/': ('Plaster:a9a88e', 'a5a68c'), '3/': ('e2ded2', 'e2ded2'), '5/': ('dcd6c6', 'dcd6c6'), '7/': ('a9a78f', 'a9a78f'), '28': ('d5cdb8', 'cfc8b4'), '30': ('dad3c2', 'c8c2ae'), '32': ('b5b39a', 'd2cbb8')}


def terrace_numbers(land):
    """House number of every building of the terraces, for instance '3/7'."""
    found = {}
    for a in land.osm['addresses']:
        if 'Stolarska' in a['street'] and '/' in a['number']:
            p = Point(a['at'])
            b = min(land.osm['buildings'], key=lambda q: Polygon(q['poly']).distance(p))
            found[b['id']] = a['number']
    return found


def build(scene):
    main = Street('Stolarska', [(-1160.2, -34.3), (-1235.2, -31.8), (-1306.4, -34.1), (-1375.1, -23.4), (-1447.4, -24.8), (-1515.5, -15.2), (-1542.5, -59.7), (-1559.1, -117.5)])
    loop = Street('Stolarska loop', [(-1447.4, -24.8), (-1444.3, -67.0), (-1405.7, -110.4), (-1355.0, -117.8), (-1303.3, -114.0)])
    north = Street('Stolarska north', [(-1306.4, -34.1), (-1303.3, -114.0), (-1297.2, -177.0)])
    east = Street('Stolarska east', [(-1235.2, -31.8), (-1231.2, -83.2), (-1252.2, -137.3), (-1283.2, -177.7)])
    out = Street('Stolarska to Rybnicka', [(-1293.0, -198.2), (-1283.0, -245.9)])
    streets = [main, loop, north, east, out]
    halls = [Polygon(b['poly']).buffer(6) for b in scene.land.osm['buildings'] if b['id'] in ('32959810', '50c3e852')]
    area = unary_union([unary_union([s.line.buffer(60) for s in streets]).intersection(box(-1640, -241, -1164.5, 30)), *halls])

    # In the game the sidewalks lie right beside the road, so the bays start behind them where there is one.
    setts, grid, pavers = 'Setts:a2a19c', 'GridPavers:9ea38f', 'Pavers:a5a199'
    forecourts = [
        (main.strip(9, 63, 5.4, 10.6), setts), (main.strip(9, 66, 10.6, 12.6), pavers), (main.strip(12, 72, -10.6, -5.4), setts),
        (north.strip(14, 78, 5.4, 8.6), 'Pavers:9d9992'), (north.strip(84, 128, 3.7, 8.7), grid), (north.strip(82, 136, -7.9, -5.2), grid),
        (loop.strip(142, 194, -8.1, -5.4), grid), (loop.strip(112, 138, -10.2, -5.4), 'Pavers:9b978f'), (loop.strip(152, 188, 3.7, 8.7), 'Pavers:9b978f'), (loop.strip(188, 197, 3.7, 6), pavers),
        (main.strip(111, 137, 5.4, 10.4), 'Pavers:9d9992'),
        (main.strip(152, 183, -13.5, -3.7), 'Asphalt:8b8a86'), (main.strip(183, 199, -12.0, -3.7), 'Pavers:a09b92'), (main.strip(199, 231, -13.5, -3.7), 'GridPavers:9aa089'),
        (main.strip(231, 249, -14, -3.7), 'Pavers:9c8f86'), (main.strip(249, 281, -14.5, -3.7), 'Asphalt:8f8e8a'), (main.strip(300, 334, -16, -3.7), 'Gravel:aaa69c'),
        (Polygon([(-1222, -127), (-1204, -127), (-1204, -72), (-1213, -72), (-1213, -98), (-1222, -98)]), 'Gravel:a9a59b'), (Polygon([(-1222, -170), (-1190, -168), (-1190, -159), (-1222, -161)]), 'Gravel:a9a59b'),
    ]
    lanes = [
        ([(-1541.5, -60.5), (-1606, -41.5)], 4.6, 'Pavers:9b978f'), ([(-1429.5, -88.5), (-1480, -136)], 4.8, 'Pavers:9d9890'), ([(-1445, -66.5), (-1456, -70), (-1490, -75.5), (-1513, -64)], 4.0, 'Pavers:9b978f'),
        ([(-1406, -111), (-1424, -155)], 3.2, 'Pavers:9b978f'), ([(-1375, -115.5), (-1373.5, -153)], 3.4, 'Gravel:aca89e'), ([(-1371, -116), (-1374, -25)], 4.0, 'Pavers:9d9890'),
    ]
    # The terraces look at the lane they stand on; those of number 32 look at the street.
    ways = {'28': LineString(lanes[0][0]), '30': LineString(lanes[0][0]), '3/': LineString(lanes[1][0]), '5/': LineString(lanes[1][0]), '1/': LineString(lanes[2][0]), '7/': LineString(lanes[4][0]), '32': main.line}
    numbers = terrace_numbers(scene.land)

    def look_of(source, poly, rng):
        """Terraces and garages look alike within a row."""
        if source['id'] in GARAGE_POSTS:
            return dict(floors=1, storey=2.5, wall=GARAGE_POSTS[source['id']], plinth=0.03, garage='5a4638', edge='4a4440', over=0.15, front='g' * max(2, round(poly.area / 6.0 / 3.05)), side='', back='', canopy=None, chimneys=0,
                        face=0, hatch=False, plot=False)
        number = numbers.get(source['id'], '')
        if number and poly.area < 100:
            row = '7/' if number.startswith('7/') else number[:2]
            wall = TERRACES.get(row, TERRACES['1/'])[int(number[-1]) % 2 if number[-1].isdigit() else 0]
            wide = poly.area > 75
            c = poly.centroid
            q = ways[row].interpolate(ways[row].project(c))
            return dict(name='Stolarska ' + number, floors=2, storey=2.75, wall=wall, win='W', roof='mono', axis='along', pitch=13, fall='front', roof_look='RoofSheet:54402f' if row != '7/' else 'RoofSheet:4e3c34', soffit='5f4636',
                        edge='46362c', face=math.degrees(math.atan2(q.x - c.x, c.y - q.y)), over=0.75, over_end=0.03, plinth=0.35, front='gd/ww' if wide else 'dw/bb' if row != '7/' else 'dw/ww', side='', back='ww/bb', garage='6a4632', rail_look='Boards:5a4034',
                        chimneys=1, chimney='Brick:9a5442' if row == '7/' else 'Plaster:c9c3b4', reach=9, fence='hedge=5b7a34:1.0' if row in ('3/', '5/') else 'none', sides='none', drive='none', path='Pavers:a29d94',
                        plants='shrub*2 roses', corners='Brick:a4553f' if row == '7/' else None, canopy='5f4a3c')
        return typical(source, poly, rng)

    quarter = Quarter(scene, 'Stolarska', streets, LOOKS, area=area, lanes=lanes, forecourts=forecourts, verge=1.4)
    quarter.raise_houses(look_of)
    quarter.lay_out(defaults=lambda h: 'none', reach=16)

    verges = scene.model('Stolarska verges', 'ground')
    quarter.edge_strips(verges, [(main.strip(140, 292, 0, 9), pavers), (north.strip(0, 82, -8, 0), pavers), (loop.strip(100, 160, -8, 0), pavers)])
    quarter.kerbs()
    fork(scene, quarter)

    quarter.bays(main, 9, 63, 5.5, 10.5, fill=0.45, blue=(2, 3), line='4b4a48')
    quarter.bays(main, 12, 72, -10.5, -5.5, fill=0.5, line='4b4a48')
    quarter.bays(main, 111, 137, 5.5, 10.3, fill=0.6, line='6b6964')
    quarter.bays(north, 84, 128, 3.8, 8.6, fill=0.6, line='a05040')
    quarter.bays(loop, 112, 138, -10.1, -5.5, fill=0.5, line='a05040')
    quarter.bays(loop, 152, 188, 3.8, 8.6, fill=0.5, blue=(1,), line='a05040')
    rng = random.Random('stolarska')
    for s in (20, 27, 41, 48, 62):
        x, z, ux, uz = north.at(s, 7.1)
        quarter.stand(x, z, ux, uz, rng)
    for street, off, places in ((north, -6.6, (90, 103, 109, 126)), (loop, -6.8, (146, 153, 166, 173, 187))):
        for s in places:
            x, z, ux, uz = street.at(s, off)
            quarter.stand(x, z, ux, uz, rng)

    quarter.lamps('lamp_ball', main, (8, 37, 65), 13.0)
    quarter.lamps('lamp_ball', main, (100, 128, 160, 190, 222, 254, 284), 6.1)
    quarter.lamps('lamp_ball', main, (312, 340, 372, 404, 436), 4.9)
    quarter.lamps('lamp_ball', loop, (22, 50, 78, 104, 130, 200), 6.3)
    quarter.lamps('lamp_ball', loop, (142, 172), -8.6)
    quarter.lamps('lamp_ball', north, (10, 38, 66, 96, 124), -8.4)
    quarter.lamps('lamp_ball', east, (16, 44, 74, 104, 134), 5.4)
    for street, s, off in ((main, 8, 6.0), (main, 73, -6.0), (north, 83, 4.6), (loop, 151, 4.6)):
        x, z, *_ = street.at(s, off)
        scene.put('sign_parking', x, z, {main: 1.57, north: 3.14, loop: -1.57}[street])
    x, z, *_ = main.at(79, 6.0)
    scene.put('sign_crossing', x, z, 1.57)

    for s in (73, 168):
        quarter.hump(main, s, 3.5)
    # The playground between the blocks, with its hedge and the two clothes bins of the Red Cross.
    garden = scene.model('Stolarska playground', 'ground')
    scene.pave(garden, Point(-1262, -48).buffer(6.5), 'Gravel:cdbb94', 0.05)
    scene.put('swings', -1262, -51, 0.2)
    scene.put('slide', -1258, -45.5, 1.4)
    scene.put('bench', -1268.5, -46, 1.57)
    scene.put('bench', -1254, -51, -1.57)
    for x in (-1249, -1247.4):
        scene.put('clothes_bin', x, -38.6, 0.0, 1.0, 'eceae4')
    scene.fence(scene.model('Stolarska playground fence'), LineString([(-1242, -58.5), (-1287, -58.5)]), 'panel=Pickets:6a4a38 high=1.1 post=Plain:5a4032 step=2.4 hedge=5b7a34:1.3')
    for x, z in ((-1244, -44), (-1246, -52), (-1271, -47), (-1281, -47.5), (-1286, -52), (-1276, -54)):
        scene.plant('young', x, z, 1.0, 0.3)
    for x, z, n in ((-1356, -45.5, 3), (-1410, -40.5, 3)):          # wheeled bins and glass containers
        for k in range(n):
            scene.put('recycling', x + k * 1.7, z, 0.0, 1.0, ('3f7a4c', 'd8b23c', '3a5f94')[k % 3])

    quarter.loose_bins((-1329.9, -35.5, '3f6a4c'), (-1310.5, -56.2, '3a3e42'), (-1411.3, -96.6, '6a4a36'))

    # Guard rails where the road crosses the stream, and the thicket along it.
    rails = scene.model('Stolarska guard rails')
    for off in (-4.6, 5.9):
        a, b = out.at(3, off), out.at(26, off)
        scene.fence(rails, LineString([a[:2], b[:2]]), GUARD_RAIL)
    quarter.trees(('willow@0.9', -1277, -208), ('ash', -1279, -222), ('thicket@1.3', -1281, -214), ('thicket@1.2', -1280, -229), ('thicket@1.4', -1301, -213), ('ash@1.1', -1305, -221), ('willow', -1312, -210),
                  ('maple@1.1', -1322, -206), ('thicket@1.2', -1318, -218), ('acacia@1.2', -1276, -196), ('maple', -1336, -214), ('ash', -1346, -205), ('thicket@1.3', -1330, -198))
    # Trees on the open lawns of the estate.
    quarter.trees(('birch', -1340, -78), ('birch@0.9', -1343, -74), ('pine', -1338, -100), ('spruce@1.1', -1372, -82), ('birch', -1377, -76), ('acacia@1.1', -1376, -94), ('maple', -1408, -58), ('birch', -1412, -50),
                  ('spruce', -1405, -76), ('acacia', -1340, -48), ('fruit', -1345, -44), ('birch@1.1', -1432, -40), ('pine@1.1', -1425, -42), ('spruce@0.9', -1378, -44), ('maple', -1309, -100), ('acacia', -1207, -20),
                  ('acacia@0.9', -1192, -19), ('acacia@1.1', -1218, -17), ('acacia', -1180, -19), ('birch', -1168, -20), ('maple', -1240, -18), ('birch', -1254, -14), ('ash', -1268, -12), ('spruce', -1460, -38),
                  ('spruce@1.15', -1465, -36), ('spruce@1.05', -1470, -38), ('young', -1482, -36), ('young', -1490, -35), ('young', -1498, -34), ('fruit', -1506, -36), ('birch', -1518, -40), ('maple@0.9', -1528, -34),
                  ('pine', -1452, -110), ('pine@1.1', -1456, -115), ('birch', -1447, -118), ('spruce', -1467, -124), ('willow@0.9', -1500, -100), ('oak@0.9', -1508, -112), ('thicket@1.2', -1496, -92), ('ash', -1515, -96),
                  ('maple', -1522, -112), ('thicket@1.3', -1512, -84), ('oak', -1498, -122), ('birch', -1332, -146), ('spruce', -1338, -164), ('birch@0.9', -1344, -168), ('maple', -1372, -168), ('ash', -1386, -166),
                  ('oak', -1404, -160), ('willow', -1414, -168), ('thicket@1.2', -1396, -172), ('thicket@1.2', -1366, -178), ('oak@0.9', -1560, -20), ('maple', -1546, -30), ('birch', -1532, -4), ('ash', -1500, 0), ('fruit', -1552, -50))
    # A mesh fence under creepers and tall thujas between the loop and the terraces west of it.
    hedge = scene.model('Stolarska west hedge')
    for s0, s1 in ((5, 37), (72, 78)):
        scene.fence(hedge, loop.beside(s0, s1, -5.2), 'panel=Mesh:4c5a50 high=1.4 post=Plain:7d8480 step=2.5 green=6a5a34')
        for s in range(s0 + 1, s1, 2):
            x, z, *_ = loop.at(s, -6.6)
            scene.plant('tall_thuja', x, z, 1.0, 0.1, spacing=0.05)
    bushes = loop.beside(46, 64, -5.6)
    scene.fences.hedge(hedge, bushes, '55783a', 2.1, 1.5, loose=0.15)
    scene.taken.add(bushes.buffer(0.8))
    # Where cars park along the loop, a dashed line marks their lane.
    lines = scene.model('Stolarska parking line', 'paint')
    for k in range(18):
        scene.pave(lines, loop.strip(56 + k * 2, 57 + k * 2, 1.35, 1.47), 'Plain:d8d8d2', 0.07)
    greens(scene, quarter, main, loop, east, lanes)
    # Slim columnar trees in the strip in front of number 7, and a screen of thujas along the western edge.
    for k in range(7):
        x, z, *_ = loop.at(116 + k * 3.6, -11.4)
        scene.plant('column', x, z, 0.75, 0.2, spacing=0.2)
    line = LineString([(-1449, -132), (-1444, -146)])
    for k in range(9):
        p = line.interpolate(k * 1.6)
        scene.plant('tall_thuja', p.x, p.y, 1.35, 0.1, spacing=0.1)


def fork(scene, quarter):
    """The lawn where the street parts in two, around which the game draws the road as a ring: a kerb, a young tree
    between stakes, the notice of the housing cooperative and the yellow post of a gas pipe."""
    cx, cz = -1291.1, -184.3
    lawn = next(lawn for lawn in scene.land.lawns if lawn.contains(Point(cx, cz)))
    quarter.kerb(scene.model('Stolarska fork kerb', 'ground', 'near'), LineString(orient(lawn, -1).exterior.coords), high=0.13)

    m = scene.model('Stolarska fork', 'solid', 'near')
    x, z = cx - 0.4, cz - 4.6
    scene.plant('young', x, z, 0.7, force=True)
    foot = scene.land.height(x, z)
    m.paint('Plain', '27332c')
    for dx, dz in ((-0.75, -0.6), (0.75, -0.6), (0.75, 0.6), (-0.75, 0.6)):
        m.tube((x + dx, foot - 0.1, z + dz), (x + dx, foot + 1.15, z + dz), 0.025, 4)
    m.paint('Plain', 'd8b23c')
    x, z = cx + 2.6, cz + 1.9
    foot = scene.land.height(x, z)
    m.box(x - 0.07, foot - 0.1, z - 0.07, x + 0.07, foot + 0.95, z + 0.07)
    x, z = cx - 2.4, cz + 2.3
    foot = scene.land.height(x, z)
    m.paint('Plain', '8f9496')
    m.tube((x, foot - 0.1, z), (x, foot + 1.95, z), 0.03, 5)
    m.paint('Plain', 'ecebe6')
    m.box(x - 0.3, foot + 1.2, z - 0.07, x + 0.3, foot + 1.95, z - 0.035, '')
    m.paint('Plain', 'a83a34')
    m.box(x - 0.24, foot + 1.72, z - 0.076, x + 0.24, foot + 1.84, z - 0.034, 'udlr')


def greens(scene, quarter, main, loop, east, lanes):
    """The trees and hedges that close the estate off from the halls and fields around it."""
    fence = scene.model('Stolarska hedges')
    rng = random.Random('greens')
    # A wood between the road and the halls, thick shrubs behind the garages, and trees north of the terraces.
    quarter.wood(Polygon([(-1312, -26.5), (-1244, -25.5), (-1244, -9), (-1312, -8)]), 'ash*3 acacia*2 maple*2 thicket@1.3*2', gap=6.2, brush=0.7, seed='south')
    quarter.wood(Polygon([(-1239, -19.5), (-1168, -20), (-1168, -9), (-1239, -8)]), 'ash@0.9*2 maple@0.9 acacia*2 thicket@1.2*2', gap=6.6, brush=0, seed='bank')
    quarter.wood(Polygon([(-1444, -6), (-1396, -5.5), (-1396, 6), (-1444, 6)]), 'ash@0.9*2 birch acacia thicket@1.5*3', gap=6, brush=0, seed='garages')
    quarter.wood(Polygon([(-1512, -8), (-1492, -1.5), (-1456, -7), (-1454, 6), (-1512, 8)]), 'ash@0.9*2 oak@0.8 birch thicket@1.5*3', gap=6, brush=0, seed='last garages')
    quarter.wood(Polygon([(-1396, -4), (-1334, -11.5), (-1334, -6), (-1396, 2)]), 'thicket@1.2*2 bush@1.4 acacia@0.7', gap=6.5, brush=0, seed='low')
    quarter.wood(Polygon([(-1532, -126), (-1496, -128), (-1494, -88), (-1514, -84)]), 'oak@0.9*2 ash*2 maple birch*2 thicket*2', gap=7, brush=0, seed='north')
    quarter.wood(Polygon([(-1226, -98), (-1218, -98), (-1214, -52), (-1226, -52)]), 'thicket@1.2*4 bush@1.4*2 ash@0.8', gap=5, brush=0.5, seed='east')
    # Tall boards, then thujas, along the sidewalk past the pink blocks.
    scene.fence(fence, main.beside(153, 205, 5.7), 'panel=Boards:7a3430 high=1.45 post=Concrete:bdbab2 step=2.8 wide=0.18 tall=1.52')
    for s in range(156, 205, 4):
        kind, size = rng.choice((('tall_thuja', 0.75), ('tall_thuja', 0.95), ('spruce', 0.55), ('thicket', 0.8)))
        x, z, *_ = main.at(s + rng.uniform(-0.6, 0.6), 7.6)
        scene.plant(kind, x, z, size, 0.3, spacing=0.3)
    for k in range(34):
        x, z, *_ = main.at(211 + k * 1.5, 6.9)
        scene.plant('thuja', x, z, rng.uniform(0.72, 1.0), 0.2, spacing=0.15)
    # Spruces lean over the road where it leaves the garages; an overgrown row of thujas follows it to the last terraces.
    for s, off, size in ((314, 8.6, 1.0), (319, 7.8, 1.15), (324.5, 8.8, 1.05), (330, 7.7, 1.2), (335, 8.6, 1.1), (340, 7.9, 0.95)):
        x, z, *_ = main.at(s, off)
        scene.plant('spruce', x, z, size, 0.3, spacing=0.2)
        x, z, *_ = main.at(s + 2.4, 6.4)
        scene.plant('thicket', x, z, 0.75, 0.3, spacing=0.2)
    screen = main.beside(357, 398, -6.0)
    scene.fences.hedge(fence, screen, '46682f', 4.3, 1.7, loose=0.13)
    scene.taken.add(screen.buffer(0.9))
    for x, z, size in ((-1546, -52, 0.95), (-1527, -20, 1.0)):
        scene.plant('spruce', x, z, size, 0.3, spacing=0.2)
    for x, z in ((-1527.5, -62), (-1523, -67), (-1531, -70), (-1520, -58)):
        scene.plant('fruit', x, z, 1.25, 0.4, 'e6d27a', spacing=0.3)
    # Tall pines beside the lane to the terraces 3 and 5.
    lane = Street('lane', lanes[1][0])
    for k in range(12):
        x, z, *_ = lane.at(9 + k * 4.6, 4.6 + rng.uniform(-0.4, 0.6))
        scene.plant('pine' if k % 3 else 'spruce', x, z, rng.uniform(1.0, 1.25), 0.3, spacing=0.2)
    # The lane past the last terraces is paved, with a red strip along its right edge.
    paint = scene.model('Stolarska paved lane', 'paint')
    scene.pave(paint, main.strip(371, main.line.length + 3, -3.4, 2.5), 'Pavers:a19d95', 0.07)
    scene.pave(paint, main.strip(371, main.line.length + 3, 2.5, 3.4), 'Pavers:a06a5c', 0.07)
    for s, kind in ((262, 'car_hatch'), (266.5, 'car_van'), (322, 'car_estate')):
        x, z, ux, uz = main.at(s, -8.2)
        quarter.stand(x, z, uz, -ux, rng, kind)
