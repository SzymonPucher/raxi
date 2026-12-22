import { afterEach, describe, expect, it } from 'vitest';
import landmarkSpecs from '../blender/landmarks.json';
import { Storage } from '../src/save/Storage';
import { getLocationLabel } from '../src/ui/hud/HUD';
import { AVAILABLE_MAPS, createMapById, getMapMeta } from '../src/world/MapRegistry';
import {
  MIKOLOW_STREET_VIEW_BUILDINGS,
  MIKOLOW_STREET_VIEW_MODULES,
  pointInPolygon2D,
  polygonArea2D,
} from '../src/world/maps/streets';
import {
  MIKOLOW_INFRASTRUCTURE_SECTORS,
  MIKOLOW_ROAD_BARRIERS,
  MIKOLOW_SIDEWALK_OVERRIDES,
} from '../src/world/maps/infrastructure';
import { FenceStyle } from '../src/world/mapData';

function createMemoryLocalStorage(initial: Record<string, string> = {}): globalThis.Storage {
  const store = new Map<string, string>(Object.entries(initial));
  return {
    get length() {
      return store.size;
    },
    clear() {
      store.clear();
    },
    getItem(key: string) {
      return store.has(key) ? store.get(key)! : null;
    },
    key(index: number) {
      return Array.from(store.keys())[index] ?? null;
    },
    removeItem(key: string) {
      store.delete(key);
    },
    setItem(key: string, value: string) {
      store.set(key, String(value));
    },
  };
}

describe('MapRegistry & map selection', () => {
  it('lists Mikołów first in AVAILABLE_MAPS', () => {
    expect(AVAILABLE_MAPS.map((m) => m.id)).toEqual(['mikolow', 'czernica']);
    expect(getMapMeta('mikolow').name).toContain('Mikołów');
  });
});

describe('Mikołów, Poland MapDefinition', () => {
  const map = createMapById('mikolow');
  const graph = map.graph;

  it('builds with valid metadata, spawn, landmarks, garages, and Polish street addresses', () => {
    expect(map.id).toBe('mikolow');
    expect(map.displayName).toContain('Mikołów');
    expect(map.disableDefaultGridBuildings).toBe(true);
    expect(map.landmarks.length).toBe(16);
    expect(map.garages.length).toBe(4);
    expect(map.sidewalkSpots.length).toBeGreaterThan(100);
    expect(map.customBuildings?.length ?? 0).toBeGreaterThan(100);

    // Spawn sits legally on a drivable road
    expect(map.spawn).toBeDefined();
    const spawn = map.spawn!;
    const fwdX = -Math.sin(spawn.yaw);
    const fwdZ = -Math.cos(spawn.yaw);
    const proj = graph.projectPoint(spawn.x, spawn.z, fwdX, fwdZ);
    expect(proj).not.toBeNull();
    expect(proj!.isOncoming).toBe(false);

    // ...parked in the middle of a bay of the Kolejowa 2 car park, nose to the street, nothing in front
    const row = map.landmarks.find((l) => l.id === 'dworzec_pkp')!.bayRows![0];
    const du = (spawn.x - row.origin[0]) * row.along[0] + (spawn.z - row.origin[1]) * row.along[1];
    const dv = (spawn.x - row.origin[0]) * row.inward[0] + (spawn.z - row.origin[1]) * row.inward[1];
    let bayStart = 0;
    const bay = row.bayWidths.find((w) => du < bayStart + w || ((bayStart += w), false))!;
    expect(Math.abs(du - (bayStart + bay / 2))).toBeLessThan(0.1);
    expect(Math.abs(dv - row.depth / 2)).toBeLessThan(0.2);
    expect(fwdX * row.inward[0] + fwdZ * row.inward[1]).toBeLessThan(-0.999);
    expect(proj!.edge.name).toBe('ul. Kolejowa');
    expect(Math.abs(proj!.dirX * row.along[0] + proj!.dirZ * row.along[1])).toBeGreaterThan(0.999);
    const rowLength = row.bayWidths.reduce((a, b) => a + b, 0);
    for (const f of map.fences ?? []) {
      for (let i = 1; i < f.points.length; i++) {
        for (let t = 0; t <= 1; t += 0.02) {
          const x = f.points[i - 1][0] + (f.points[i][0] - f.points[i - 1][0]) * t - row.origin[0];
          const z = f.points[i - 1][1] + (f.points[i][1] - f.points[i - 1][1]) * t - row.origin[1];
          const u = x * row.along[0] + z * row.along[1];
          const v = x * row.inward[0] + z * row.inward[1];
          expect(u > 0 && u < rowLength && v > -3 && v < row.depth).toBe(false);
        }
      }
    }

    // Polish street addresses are present on sidewalk spots
    expect(map.sidewalkSpots.some((s) => s.address.startsWith('ul. ') || s.address.includes('Rynek'))).toBe(
      true
    );
  });

  it('keeps the Blender landmark specs in step with the map', () => {
    // blender/landmarks.json feeds blender/build_landmarks.py: after changing a footprint, run
    // blender/export_landmark_specs.ts and rebuild the models, or they no longer match the colliders
    const specs = landmarkSpecs.landmarks;
    expect(specs.map((s) => s.id)).toEqual(map.landmarks.map((l) => l.id));
    for (const lm of map.landmarks) {
      const spec = specs.find((s) => s.id === lm.id)!;
      expect([spec.x, spec.z], lm.id).toEqual([lm.x, lm.z]);
      expect(spec.parts.map((p) => p.polygon), lm.id).toEqual(lm.footprintParts!.map((p) => p.polygon));
    }
  });

  it('leaves no filler building standing inside a landmark', () => {
    for (const b of map.customBuildings ?? []) {
      if (b.polygon) continue;
      for (const lm of map.landmarks) {
        for (const p of lm.footprintParts!) {
          expect(pointInPolygon2D(b.x, b.z, p.polygon), `${lm.id} at (${b.x},${b.z})`).toBe(false);
        }
      }
    }
  });

  it('has a fully connected road graph linking all major Mikołów landmarks and garages', () => {
    const rynek = map.landmarks.find((l) => l.id === 'ratusz_rynek')!;
    const bazylika = map.landmarks.find((l) => l.id === 'bazylika_wojciecha')!;
    const pkp = map.landmarks.find((l) => l.id === 'dworzec_pkp')!;
    const mosir = map.landmarks.find((l) => l.id === 'mosir_hala')!;
    const ewangelicki = map.landmarks.find((l) => l.id === 'kosciol_ewangelicki')!;
    const auchan = map.landmarks.find((l) => l.id === 'auchan_mikolow')!;

    expect(rynek).toBeDefined();
    expect(bazylika).toBeDefined();
    expect(pkp).toBeDefined();
    expect(mosir).toBeDefined();
    expect(ewangelicki).toBeDefined();
    expect(auchan).toBeDefined();

    // Every landmark is reachable from Rynek without shortcuts
    for (const lm of map.landmarks) {
      if (lm.id === rynek.id) continue;
      const route = graph.findRouteBetweenPoints(
        rynek.curbX,
        rynek.curbZ,
        lm.curbX,
        lm.curbZ,
        { allowShortcuts: false }
      );
      expect(route.waypoints.length, `route to ${lm.name}`).toBeGreaterThanOrEqual(2);
      expect(route.totalLength, `route length to ${lm.name}`).toBeGreaterThan(20);
    }

    // Every garage is reachable from Rynek without shortcuts
    for (const g of map.garages) {
      const route = graph.findRouteBetweenPoints(rynek.curbX, rynek.curbZ, g.x, g.z, {
        allowShortcuts: false,
      });
      expect(route.waypoints.length, `route to garage ${g.name}`).toBeGreaterThanOrEqual(2);
      expect(route.totalLength, `route length to garage ${g.name}`).toBeGreaterThan(50);
    }
  });

  it('preserves realistic real-world metric distances between Mikołów landmarks', () => {
    const byId = (id: string) => map.landmarks.find((l) => l.id === id)!;
    const rynek = byId('ratusz_rynek');

    const checks: Array<{
      id: string;
      minDirectM: number;
      maxDirectM: number;
      maxRoadM: number;
    }> = [
      // Cars have to go round the pedestrian zone between the town hall and the basilica
      { id: 'bazylika_wojciecha', minDirectM: 280, maxDirectM: 450, maxRoadM: 1050 },
      { id: 'dworzec_pkp', minDirectM: 350, maxDirectM: 600, maxRoadM: 900 },
      { id: 'mosir_hala', minDirectM: 300, maxDirectM: 580, maxRoadM: 1100 },
      { id: 'kosciol_ewangelicki', minDirectM: 300, maxDirectM: 520, maxRoadM: 950 },
      { id: 'auchan_mikolow', minDirectM: 1200, maxDirectM: 1900, maxRoadM: 2600 },
    ];

    for (const c of checks) {
      const target = byId(c.id);
      const direct = Math.hypot(target.x - rynek.x, target.z - rynek.z);
      expect(direct, `direct distance Rynek -> ${c.id}`).toBeGreaterThanOrEqual(c.minDirectM);
      expect(direct, `direct distance Rynek -> ${c.id}`).toBeLessThanOrEqual(c.maxDirectM);

      const route = graph.findRouteBetweenPoints(
        rynek.curbX,
        rynek.curbZ,
        target.curbX,
        target.curbZ,
        { allowShortcuts: false }
      );
      expect(route.totalLength, `road distance Rynek -> ${c.id}`).toBeGreaterThanOrEqual(
        direct * 0.85
      );
      expect(route.totalLength, `road distance Rynek -> ${c.id}`).toBeLessThanOrEqual(c.maxRoadM);
    }
  });

  it('has real elevation relief (>= 15m) and snaps every road node and sidewalk spot strictly onto HeightMap', () => {
    let minH = Infinity;
    let maxH = -Infinity;
    for (let x = -1150; x <= 1150; x += 50) {
      for (let z = -1150; z <= 1150; z += 50) {
        const h = map.heightMap.sample(x, z);
        expect(Number.isFinite(h)).toBe(true);
        if (h < minH) minH = h;
        if (h > maxH) maxH = h;
      }
    }
    expect(maxH - minH).toBeGreaterThanOrEqual(15);

    for (const node of graph.nodes.values()) {
      expect(node.y).toBeCloseTo(map.heightMap.sample(node.x, node.z), 5);
    }
    for (const spot of map.sidewalkSpots) {
      expect(spot.y).toBeCloseTo(map.heightMap.sample(spot.x, spot.z), 5);
    }
    for (const ramp of map.ramps) {
      expect(ramp.y).toBeCloseTo(map.heightMap.sample(ramp.x, ramp.z), 5);
    }
  });

  it('populates valid green zones, rail lines, and per-edge sidewalk widths', () => {
    const greenZones = map.greenZones ?? [];
    expect(greenZones.length).toBeGreaterThanOrEqual(10);
    expect(greenZones.some((z) => z.name.includes('Duże Planty'))).toBe(true);
    expect(greenZones.some((z) => z.name.includes('Małe Planty'))).toBe(true);

    for (const gz of greenZones) {
      expect(gz.polygon.length).toBeGreaterThanOrEqual(3);
      expect(gz.treeDensity).toBeGreaterThanOrEqual(0);
      expect(gz.treeDensity).toBeLessThanOrEqual(1);
      for (const [px, pz] of gz.polygon) {
        expect(Number.isFinite(px)).toBe(true);
        expect(Number.isFinite(pz)).toBe(true);
      }
    }

    const railLines = map.railLines ?? [];
    expect(railLines.length).toBeGreaterThanOrEqual(1);
    for (const rl of railLines) {
      expect(rl.points.length).toBeGreaterThanOrEqual(2);
    }

    const bridges = map.railwayBridges ?? [];
    expect(bridges.length).toBeGreaterThanOrEqual(1);
    const prusaBridge = bridges.find((b) => b.id === 'prusa_railway_viaduct');
    expect(prusaBridge).toBeDefined();
    expect(prusaBridge!.clearance).toBeGreaterThanOrEqual(4.8);
    expect(prusaBridge!.spanLength).toBeGreaterThanOrEqual(30);

    for (const edge of graph.edges) {
      expect(edge.sidewalkWidth).toBeDefined();
      expect(edge.sidewalkWidth!).toBeGreaterThan(0);
      expect(edge.sidewalkWidth!).toBeLessThanOrEqual(6);
      expect(edge.width).toBeGreaterThan(0);
      expect(edge.name && edge.name.trim().length > 0).toBe(true);
    }
  });

  it('includes ul. Stolarska connected to the Mikołów road graph with realistic buildings and addresses', () => {
    const stolarskaEdges = graph.edges.filter((e) => e.name === 'ul. Stolarska');
    expect(stolarskaEdges.length).toBeGreaterThanOrEqual(15);

    const playableBound = map.worldHalfSize - 60;
    for (const e of stolarskaEdges) {
      const a = graph.getNode(e.from)!;
      const b = graph.getNode(e.to)!;
      expect(Math.abs(a.x)).toBeLessThan(playableBound);
      expect(Math.abs(b.x)).toBeLessThan(playableBound);
      expect(Math.abs(a.z)).toBeLessThan(playableBound);
      expect(Math.abs(b.z)).toBeLessThan(playableBound);
    }

    // Routable from Rynek to the far western end of ul. Stolarska without shortcuts
    const rynek = map.landmarks.find((l) => l.id === 'ratusz_rynek')!;
    const westEnd = graph.getNode('m_st_14')!;
    expect(westEnd).toBeDefined();
    const route = graph.findRouteBetweenPoints(rynek.curbX, rynek.curbZ, westEnd.x, westEnd.z, {
      allowShortcuts: false,
    });
    expect(route.waypoints.length).toBeGreaterThan(6);
    expect(route.totalLength).toBeGreaterThan(1500);

    // Sidewalk pickup/dropoff addresses exist on ul. Stolarska
    const stolarskaSpots = map.sidewalkSpots.filter((s) => s.address.startsWith('ul. Stolarska'));
    expect(stolarskaSpots.length).toBeGreaterThanOrEqual(10);

    // Realistic buildings (houses, apartment blocks, garages/industrial) populate the Stolarska area
    const stolarskaBuildings = (map.customBuildings ?? []).filter(
      (b) => b.x <= -1165 && b.x >= -1630 && b.z >= -340 && b.z <= 65
    );
    expect(stolarskaBuildings.length).toBeGreaterThanOrEqual(50);
    expect(stolarskaBuildings.some((b) => b.style === 'domek')).toBe(true);
    expect(stolarskaBuildings.some((b) => b.style === 'blok')).toBe(true);
  });
  it('recreates real building shapes and parking lots for shopping landmarks instead of generic boxes', () => {
    const kaufland = map.landmarks.find((l) => l.id === 'kaufland_mikolow')!;
    expect(kaufland.footprintParts!.length).toBeGreaterThanOrEqual(1);
    expect(kaufland.footprintParts![0].polygon.length).toBeGreaterThan(4);
    expect(kaufland.parkingLots!.length).toBeGreaterThanOrEqual(1);
    expect(kaufland.parkingLots![0].polygon.length).toBeGreaterThan(8);

    for (const id of ['auchan_mikolow', 'galeria_pik', 'mosir_hala']) {
      const lm = map.landmarks.find((l) => l.id === id)!;
      expect(lm.footprintParts?.length ?? 0, id).toBeGreaterThanOrEqual(1);
    }
    const auchanLm = map.landmarks.find((l) => l.id === 'auchan_mikolow')!;
    expect(auchanLm.footprintParts!.length).toBeGreaterThanOrEqual(8);
    expect(auchanLm.parkingLots!.length).toBeGreaterThanOrEqual(5);
    expect(map.worldHalfSize).toBeGreaterThanOrEqual(2000);

    // No generic filler building center sits inside a real landmark polygon
    const inside = (x: number, z: number, poly: Array<[number, number]>) => {
      let c = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const [xi, zi] = poly[i];
        const [xj, zj] = poly[j];
        if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi + 1e-12) + xi) c = !c;
      }
      return c;
    };
    for (const lm of map.landmarks) {
      const polys = [
        ...(lm.footprintParts ?? []).map((p) => p.polygon),
        ...(lm.parkingLots ?? []).map((p) => p.polygon),
      ];
      for (const b of map.customBuildings ?? []) {
        for (const poly of polys) {
          expect(inside(b.x, b.z, poly), `${lm.id} vs building ${b.x},${b.z}`).toBe(false);
        }
      }
    }
  });

  it('models real-world Mikołów roundabouts as counter-clockwise one-way rings with no signals inside', () => {
    const rbEdges = graph.edges.filter((e) => e.isRoundabout);
    expect(rbEdges.length).toBeGreaterThan(20);

    const rbIds = new Set(rbEdges.map((e) => e.roundaboutId).filter(Boolean));
    expect(rbIds.size).toBe(10);
    expect(rbIds.has('rb_stolarska_13')).toBe(true);
    expect(rbIds.has('rb_auchan_leroy')).toBe(true);

    for (const e of rbEdges) {
      expect(e.isOneWay).toBe(true);
      expect(e.roundaboutCenter).toBeDefined();
      const a = graph.getNode(e.from)!;
      const b = graph.getNode(e.to)!;
      expect(a.hasTrafficLight).toBe(false);
      expect(b.hasTrafficLight).toBe(false);
      // Counter-clockwise in XZ (+X East, +Z South): cross product (a-c) x (b-c) <= 0
      const c = e.roundaboutCenter!;
      const cross = (a.x - c.x) * (b.z - c.z) - (a.z - c.z) * (b.x - c.x);
      expect(cross, `roundabout edge ${e.id} winding`).toBeLessThanOrEqual(0.01);
    }

    // Real-world building coverage (>3000 OSM-derived buildings)
    expect(map.customBuildings?.length ?? 0).toBeGreaterThan(3000);
  });

  it('includes varied road types/widths and keeps buildings clear of road asphalt', () => {
    const types = new Set(graph.edges.map((e) => e.roadType));
    expect(types.has('highway')).toBe(true);
    expect(types.has('avenue')).toBe(true);
    expect(types.has('street')).toBe(true);
    expect(types.has('country')).toBe(true);
    expect(types.has('shortcut')).toBe(true);

    const widths = graph.edges.map((e) => e.width);
    expect(Math.min(...widths)).toBeLessThan(6.0);
    expect(Math.max(...widths)).toBeGreaterThanOrEqual(10.5);

    for (const b of map.customBuildings ?? []) {
      const proj = graph.projectPoint(b.x, b.z, 0, -1, 14);
      if (proj && !proj.edge.isShortcut) {
        expect(proj.distFromCenter).toBeGreaterThanOrEqual(proj.halfWidth * 0.8);
      }
    }

    // Street-View-verified polygonal buildings & fences on ul. Stolarska and ul. Henryka Dąbrowskiego
    const polyBlds = (map.customBuildings ?? []).filter((b) => b.polygon && b.polygon.length >= 3);
    expect(polyBlds.some((b) => b.x < -1165)).toBe(true);
    expect(polyBlds.some((b) => b.x > 720 && b.z > 175 && b.z < 405)).toBe(true);
    const fences = map.fences ?? [];
    expect(fences.length).toBeGreaterThan(2000);
    expect(fences.some((f) => f.points[0][0] < -1165)).toBe(true);
    expect(fences.some((f) => f.points[0][0] > 720)).toBe(true);

    // Zero fences cross road asphalt
    for (const f of fences) {
      const [p0, p1] = f.points;
      const mx = (p0[0] + p1[0]) * 0.5;
      const mz = (p0[1] + p1[1]) * 0.5;
      const proj = graph.projectPoint(mx, mz, 0, -1, 10);
      if (proj && !proj.edge.isShortcut) {
        expect(proj.distFromCenter).toBeGreaterThanOrEqual(proj.halfWidth);
      }
    }
  });

  it('resolves street and landmark names near Mikołów landmarks', () => {
    const baz = map.landmarks.find((l) => l.id === 'bazylika_wojciecha')!;
    const loc = getLocationLabel(map, baz.curbX, baz.curbZ, 0);
    expect(loc.landmark).toBe('Bazylika św. Wojciecha');
    expect(loc.street).toBeTruthy();

    const rynek = map.landmarks.find((l) => l.id === 'ratusz_rynek')!;
    const locRynek = getLocationLabel(map, rynek.curbX, rynek.curbZ, 0);
    expect(locRynek.landmark).toBe('Ratusz na Rynku');
    expect(locRynek.street).toBeTruthy();
  });

  it('loads all 6 Mikołów Street View street modules with valid polygons, colors, and zero duplicate/reserved overlaps', () => {
    const expectedIds = [
      'rynek_jana_pawla',
      'karola_miarki',
      'konstantego_prusa',
      'swietego_wojciecha',
      'pszczynska',
      'stefana_okrzei',
    ];
    expect(MIKOLOW_STREET_VIEW_MODULES.map((m) => m.id)).toEqual(expectedIds);
    for (const mod of MIKOLOW_STREET_VIEW_MODULES) {
      expect(mod.buildings.length, `module ${mod.id}`).toBeGreaterThanOrEqual(30);
    }
    expect(MIKOLOW_STREET_VIEW_BUILDINGS.length).toBeGreaterThanOrEqual(400);

    const validStyles = new Set(['kamienica', 'blok', 'domek', 'brick', 'retail', 'industrial']);
    const validRoofs = new Set(['flat', 'gable', 'hipped']);
    const ccw = (ax: number, az: number, bx: number, bz: number, cx: number, cz: number) =>
      (cz - az) * (bx - ax) > (bz - az) * (cx - ax);
    const segsCross = (
      ax: number,
      az: number,
      bx: number,
      bz: number,
      cx: number,
      cz: number,
      dx: number,
      dz: number
    ) =>
      ccw(ax, az, cx, cz, dx, dz) !== ccw(bx, bz, cx, cz, dx, dz) &&
      ccw(ax, az, bx, bz, cx, cz) !== ccw(ax, az, bx, bz, dx, dz);

    const loadedSet = new Set(map.customBuildings ?? []);
    for (let i = 0; i < MIKOLOW_STREET_VIEW_BUILDINGS.length; i++) {
      const b = MIKOLOW_STREET_VIEW_BUILDINGS[i];
      expect(loadedSet.has(b), `SV building[${i}] at (${b.x},${b.z}) loaded in map`).toBe(true);
      expect(Number.isFinite(b.x) && Number.isFinite(b.z)).toBe(true);
      expect(b.w).toBeGreaterThan(0);
      expect(b.d).toBeGreaterThan(0);
      expect(b.h).toBeGreaterThanOrEqual(2.5);
      expect(b.h).toBeLessThanOrEqual(45);
      expect(Number.isInteger(b.color) && b.color >= 0 && b.color <= 0xffffff).toBe(true);
      if (b.roofColor !== undefined) {
        expect(Number.isInteger(b.roofColor) && b.roofColor >= 0 && b.roofColor <= 0xffffff).toBe(true);
      }
      expect(validStyles.has(b.style)).toBe(true);
      if (b.roofStyle !== undefined) {
        expect(validRoofs.has(b.roofStyle)).toBe(true);
      }

      // Valid non-degenerate simple polygon
      expect(b.polygon, `SV building[${i}] polygon`).toBeDefined();
      const poly = b.polygon!;
      expect(poly.length).toBeGreaterThanOrEqual(3);
      for (const [px, pz] of poly) {
        expect(Number.isFinite(px) && Number.isFinite(pz)).toBe(true);
      }
      expect(polygonArea2D(poly), `SV building[${i}] area`).toBeGreaterThanOrEqual(8);
      for (let e0 = 0; e0 < poly.length; e0++) {
        for (let e1 = e0 + 2; e1 < poly.length; e1++) {
          if (e0 === 0 && e1 === poly.length - 1) continue;
          const a = poly[e0];
          const bPt = poly[(e0 + 1) % poly.length];
          const c = poly[e1];
          const dPt = poly[(e1 + 1) % poly.length];
          expect(
            segsCross(a[0], a[1], bPt[0], bPt[1], c[0], c[1], dPt[0], dPt[1]),
            `SV building[${i}] self-intersection`
          ).toBe(false);
        }
      }

      // Clear of garages
      for (const g of map.garages) {
        expect(
          pointInPolygon2D(g.x, g.z, poly),
          `SV building[${i}] vs garage ${g.id}`
        ).toBe(false);
      }
    }

    // No cross-building center-inside-polygon duplicates among Street View buildings
    for (let i = 0; i < MIKOLOW_STREET_VIEW_BUILDINGS.length; i++) {
      const a = MIKOLOW_STREET_VIEW_BUILDINGS[i];
      for (let j = i + 1; j < MIKOLOW_STREET_VIEW_BUILDINGS.length; j++) {
        const b = MIKOLOW_STREET_VIEW_BUILDINGS[j];
        if (Math.abs(a.x - b.x) > 80 || Math.abs(a.z - b.z) > 80) continue;
        expect(pointInPolygon2D(a.x, a.z, b.polygon!), `SV dup ${i} in ${j}`).toBe(false);
        expect(pointInPolygon2D(b.x, b.z, a.polygon!), `SV dup ${j} in ${i}`).toBe(false);
      }
    }

    // Zero generic RAW_BUILDINGS remain inside any Street View building polygon
    const genericRaw = (map.customBuildings ?? []).filter((b) => !b.polygon);
    for (const r of genericRaw) {
      for (const sv of MIKOLOW_STREET_VIEW_BUILDINGS) {
        if (Math.abs(r.x - sv.x) > 80 || Math.abs(r.z - sv.z) > 80) continue;
        expect(
          pointInPolygon2D(r.x, r.z, sv.polygon!),
          `RAW (${r.x},${r.z}) overlaps SV (${sv.x},${sv.z})`
        ).toBe(false);
      }
    }
  });

  it('covers 100% of non-shortcut road edges with verified asymmetric sidewalks and valid non-crossing road barriers', () => {
    expect(MIKOLOW_INFRASTRUCTURE_SECTORS.length).toBe(6);

    const nonShortcutEdges = graph.edges.filter((e) => !e.isShortcut);
    expect(nonShortcutEdges.length).toBeGreaterThan(1500);

    let asymmetricCount = 0;
    let zeroBothCount = 0;
    let highwayZeroCount = 0;
    const missingKeys: string[] = [];

    for (const e of nonShortcutEdges) {
      const key = `${e.from}->${e.to}`;
      const override = MIKOLOW_SIDEWALK_OVERRIDES[key];
      if (!override) {
        missingKeys.push(`${key} (${e.name ?? 'unnamed'})`);
        continue;
      }

      expect(Number.isFinite(override.left), `${key} left finite`).toBe(true);
      expect(Number.isFinite(override.right), `${key} right finite`).toBe(true);
      expect(override.left, `${key} left >= 0`).toBeGreaterThanOrEqual(0);
      expect(override.right, `${key} right >= 0`).toBeGreaterThanOrEqual(0);
      expect(override.left, `${key} left <= 6`).toBeLessThanOrEqual(6);
      expect(override.right, `${key} right <= 6`).toBeLessThanOrEqual(6);

      expect(e.sidewalkLeftWidth).toBe(override.left);
      expect(e.sidewalkRightWidth).toBe(override.right);

      if (override.left !== override.right) asymmetricCount++;
      if (override.left === 0 && override.right === 0) {
        zeroBothCount++;
        if (e.roadType === 'highway') highwayZeroCount++;
      }
    }

    expect(missingKeys, `Uncovered Mikołów road edges: ${missingKeys.slice(0, 10).join(', ')}`).toEqual([]);
    expect(asymmetricCount).toBeGreaterThan(200);
    expect(zeroBothCount).toBeGreaterThan(200);
    expect(highwayZeroCount).toBeGreaterThan(20);

    // Non-landmark sidewalk spots only spawn on edges with at least one actual sidewalk
    for (const spot of map.sidewalkSpots) {
      if (spot.landmarkId) continue;
      const edge = graph.edgeMap.get(spot.edgeId);
      expect(edge).toBeDefined();
      const lw = edge!.sidewalkLeftWidth ?? 0;
      const rw = edge!.sidewalkRightWidth ?? 0;
      expect(lw > 0 || rw > 0, `sidewalkSpot ${spot.address} on 0/0 edge ${edge!.id}`).toBe(true);
    }

    // Validate every roadside barrier in MIKOLOW_ROAD_BARRIERS
    const validFenceStyles = new Set<FenceStyle>([
      'metal_palisade',
      'wood_picket',
      'wire_mesh',
      'concrete_panel',
      'hedge',
      'guardrail',
      'pedestrian_railing',
      'bollard',
      'concrete_barrier',
      'noise_barrier',
    ]);
    const requiredBarrierStyles: FenceStyle[] = [
      'guardrail',
      'pedestrian_railing',
      'bollard',
      'concrete_barrier',
      'noise_barrier',
    ];
    const styleCounts = new Map<FenceStyle, number>();

    expect(MIKOLOW_ROAD_BARRIERS.length).toBeGreaterThan(300);

    const roadSegs = nonShortcutEdges.map((e) => {
      const a = graph.getNode(e.from)!;
      const b = graph.getNode(e.to)!;
      const pad = e.width * 0.5 + 0.5;
      return {
        id: e.id,
        name: e.name ?? '',
        ax: a.x,
        az: a.z,
        bx: b.x,
        bz: b.z,
        halfW: e.width * 0.5,
        minX: Math.min(a.x, b.x) - pad,
        maxX: Math.max(a.x, b.x) + pad,
        minZ: Math.min(a.z, b.z) - pad,
        maxZ: Math.max(a.z, b.z) + pad,
      };
    });

    const segsIntersect = (
      ax: number,
      az: number,
      bx: number,
      bz: number,
      cx: number,
      cz: number,
      dx: number,
      dz: number
    ) => {
      const cross = (px: number, pz: number, qx: number, qz: number, rx: number, rz: number) =>
        (qx - px) * (rz - pz) - (qz - pz) * (rx - px);
      const d1 = cross(cx, cz, dx, dz, ax, az);
      const d2 = cross(cx, cz, dx, dz, bx, bz);
      const d3 = cross(ax, az, bx, bz, cx, cz);
      const d4 = cross(ax, az, bx, bz, dx, dz);
      return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0));
    };

    const ptToSegDist = (px: number, pz: number, ax: number, az: number, bx: number, bz: number) => {
      const dx = bx - ax;
      const dz = bz - az;
      const lenSq = dx * dx + dz * dz;
      if (lenSq < 1e-9) return Math.hypot(px - ax, pz - az);
      const t = Math.max(0, Math.min(1, ((px - ax) * dx + (pz - az) * dz) / lenSq));
      return Math.hypot(px - (ax + dx * t), pz - (az + dz * t));
    };

    const segToSegDist = (
      ax: number,
      az: number,
      bx: number,
      bz: number,
      cx: number,
      cz: number,
      dx: number,
      dz: number
    ) => {
      if (segsIntersect(ax, az, bx, bz, cx, cz, dx, dz)) return 0;
      return Math.min(
        ptToSegDist(ax, az, cx, cz, dx, dz),
        ptToSegDist(bx, bz, cx, cz, dx, dz),
        ptToSegDist(cx, cz, ax, az, bx, bz),
        ptToSegDist(dx, dz, ax, az, bx, bz)
      );
    };

    const violations: string[] = [];

    for (let bi = 0; bi < MIKOLOW_ROAD_BARRIERS.length; bi++) {
      const barrier = MIKOLOW_ROAD_BARRIERS[bi];
      expect(validFenceStyles.has(barrier.style), `barrier[${bi}] valid style`).toBe(true);
      expect(barrier.points.length, `barrier[${bi}] >= 2 points`).toBeGreaterThanOrEqual(2);
      styleCounts.set(barrier.style, (styleCounts.get(barrier.style) ?? 0) + 1);

      for (const [px, pz] of barrier.points) {
        expect(Number.isFinite(px), `barrier[${bi}] finite x`).toBe(true);
        expect(Number.isFinite(pz), `barrier[${bi}] finite z`).toBe(true);
      }

      for (let pi = 0; pi < barrier.points.length - 1; pi++) {
        const [ax, az] = barrier.points[pi];
        const [bx, bz] = barrier.points[pi + 1];
        expect(Math.hypot(bx - ax, bz - az), `barrier[${bi}][${pi}] non-zero length`).toBeGreaterThan(0.1);

        const minX = Math.min(ax, bx);
        const maxX = Math.max(ax, bx);
        const minZ = Math.min(az, bz);
        const maxZ = Math.max(az, bz);

        for (const r of roadSegs) {
          if (maxX < r.minX || minX > r.maxX || maxZ < r.minZ || minZ > r.maxZ) continue;
          const dist = segToSegDist(ax, az, bx, bz, r.ax, r.az, r.bx, r.bz);
          if (dist < r.halfW + 0.25) {
            violations.push(
              `barrier[${bi}](${barrier.style}) seg ${pi} dist=${dist.toFixed(2)}m < ${(r.halfW + 0.25).toFixed(2)}m vs ${r.id}(${r.name})`
            );
          }
        }
      }
    }

    expect(violations, `Barrier road-asphalt violations: ${violations.slice(0, 10).join('; ')}`).toEqual([]);

    for (const style of requiredBarrierStyles) {
      expect(styleCounts.get(style) ?? 0, `barrier style ${style} present`).toBeGreaterThan(0);
    }
  });

  it('places all 4 garages at real Mikołów auto repair shops clear of buildings, fences, and road asphalt', () => {
    const expectedIds = [
      'garage_rybnicka_mader',
      'garage_reymonta_adamus',
      'garage_plebiscytowa_blajer',
      'garage_wspolna_slaski',
    ];
    expect(map.garages.map((g) => g.id)).toEqual(expectedIds);

    const pointToSegDist = (
      px: number,
      pz: number,
      ax: number,
      az: number,
      bx: number,
      bz: number
    ): number => {
      const dx = bx - ax;
      const dz = bz - az;
      const lenSq = dx * dx + dz * dz || 1;
      const t = Math.max(0, Math.min(1, ((px - ax) * dx + (pz - az) * dz) / lenSq));
      return Math.hypot(px - (ax + dx * t), pz - (az + dz * t));
    };

    const nonShortcutEdges = graph.edges.filter((e) => !e.isShortcut);
    for (const g of map.garages) {
      // Clear of non-shortcut road asphalt (12.5m bay depth -> half-depth 6.25m)
      for (const e of nonShortcutEdges) {
        const a = graph.getNode(e.from)!;
        const b = graph.getNode(e.to)!;
        const dist = pointToSegDist(g.x, g.z, a.x, a.z, b.x, b.z);
        expect(
          dist,
          `garage ${g.id} too close to ${e.name ?? e.id} (dist=${dist.toFixed(2)}m)`
        ).toBeGreaterThanOrEqual(e.width * 0.5 + 6.25);
      }

      // Clear of customBuildings
      for (const b of map.customBuildings ?? []) {
        const dist = Math.hypot(b.x - g.x, b.z - g.z);
        expect(dist, `garage ${g.id} overlaps building at (${b.x},${b.z})`).toBeGreaterThanOrEqual(9.5);
        if (b.polygon) {
          expect(pointInPolygon2D(g.x, g.z, b.polygon), `garage ${g.id} inside building polygon`).toBe(
            false
          );
        }
      }

      // Clear of fences & barriers
      for (const f of map.fences ?? []) {
        for (let i = 0; i < f.points.length - 1; i++) {
          const [ax, az] = f.points[i];
          const [bx, bz] = f.points[i + 1];
          const dist = pointToSegDist(g.x, g.z, ax, az, bx, bz);
          expect(dist, `fence/barrier blocks garage ${g.id}`).toBeGreaterThanOrEqual(10);
        }
      }
    }
  });
});

describe('Storage selectedMap persistence & legacy save migration', () => {
  const originalLocalStorage = globalThis.localStorage;

  afterEach(() => {
    Object.defineProperty(globalThis, 'localStorage', {
      value: originalLocalStorage,
      configurable: true,
      writable: true,
    });
  });

  it('migrates legacy raxi.v1 saves without selectedMap to mikolow and persists map selection', () => {
    const legacySave = {
      version: 1,
      settings: {
        masterVolume: 0.7,
        graphicsPreset: 'high',
      },
      highScores: [{ score: 1200, deliveries: 4, seed: 4242, date: '2026-01-01', timeSurvived: 95 }],
      stats: { shifts: 1, totalDeliveries: 4, bestScore: 1200 },
    };

    const mockStorage = createMemoryLocalStorage({
      'raxi.v1': JSON.stringify(legacySave),
    });
    Object.defineProperty(globalThis, 'localStorage', {
      value: mockStorage,
      configurable: true,
      writable: true,
    });

    const storage = new Storage();
    expect(storage.settings.selectedMap).toBe('mikolow');
    expect(storage.highScores.length).toBe(1);
    expect(storage.highScores[0].mapId).toBeUndefined();

    storage.updateSettings({ selectedMap: 'mikolow' });
    storage.recordShift({
      score: 2500,
      deliveries: 7,
      seed: 9999,
      timeSurvived: 130,
      mapId: 'mikolow',
    });

    const reloaded = new Storage();
    expect(reloaded.settings.selectedMap).toBe('mikolow');
    expect(reloaded.highScores[0].mapId).toBe('mikolow');
    expect(reloaded.highScores[1].mapId).toBeUndefined();
  });

  it('sanitizes invalid selectedMap values back to mikolow', () => {
    const mockStorage = createMemoryLocalStorage({
      'raxi.v1': JSON.stringify({
        version: 1,
        settings: { selectedMap: 'invalid_map_id' },
      }),
    });
    Object.defineProperty(globalThis, 'localStorage', {
      value: mockStorage,
      configurable: true,
      writable: true,
    });

    const storage = new Storage();
    expect(storage.settings.selectedMap).toBe('mikolow');
  });
});
