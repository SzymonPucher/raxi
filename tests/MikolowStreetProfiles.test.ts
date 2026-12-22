import { describe, expect, it } from 'vitest';
import { createMapById } from '../src/world/MapRegistry';
import { MIKOLOW_STREET_PROFILES } from '../src/world/maps/mikolowStreetProfiles';
import { applyStreetProfiles, NearestStreetIndex } from '../src/world/maps/mikolowStreetStyler';

describe('Mikołów per-street building profiles', () => {
  const map = createMapById('mikolow');
  // Pedestrian streets are not in the road graph; the lines people walk along stand in for them
  const streets = [
    ...map.graph.edges.map((e) => {
      const a = map.graph.getNode(e.from)!;
      const b = map.graph.getNode(e.to)!;
      return { ax: a.x, az: a.z, bx: b.x, bz: b.z, name: e.name ?? '' };
    }),
    ...map.pedestrianZone!.walks.map(({ street, from, to }) => ({
      ax: from[0],
      az: from[1],
      bx: to[0],
      bz: to[1],
      name: street,
    })),
  ];
  const streetNames = new Set(streets.map((s) => s.name));

  it('every profile names a real street and has unique entries', () => {
    const seen = new Set<string>();
    for (const p of MIKOLOW_STREET_PROFILES) {
      expect(streetNames.has(p.street), p.street).toBe(true);
      expect(seen.has(p.street), `duplicate ${p.street}`).toBe(false);
      seen.add(p.street);
      expect(p.observed.length).toBeGreaterThan(20);
      if (p.house) {
        expect(p.house.roofPalette.length).toBeGreaterThan(0);
        expect(p.house.facadePalette.length).toBeGreaterThan(0);
        expect(p.house.storeys[0]).toBeLessThanOrEqual(p.house.storeys[1]);
      }
    }
  });

  it('restyles buildings near a profiled street deterministically and keeps footprints', () => {
    const p = MIKOLOW_STREET_PROFILES[0];
    const edge = map.graph.edges.find((e) => e.name === p.street)!;
    const a = map.graph.getNode(edge.from)!;
    const b = map.graph.getNode(edge.to)!;
    const seg = [{ ax: a.x, az: a.z, bx: b.x, bz: b.z, name: p.street }];
    const house = {
      x: (a.x + b.x) / 2 + 15,
      z: (a.z + b.z) / 2,
      w: 12,
      d: 10,
      h: 5,
      rotY: 0.3,
      color: 0x123456,
      roofColor: 0x654321,
      style: 'domek' as const,
    };
    const [r1] = applyStreetProfiles([house], seg);
    const [r2] = applyStreetProfiles([house], seg);
    expect(r1).toEqual(r2);
    expect([r1.x, r1.z, r1.w, r1.d, r1.rotY]).toEqual([house.x, house.z, house.w, house.d, house.rotY]);
    expect(p.house!.facadePalette).toContain(r1.color);
    expect(p.house!.roofPalette).toContain(r1.roofColor);
    expect(['gable', 'hipped', 'flat']).toContain(r1.roofStyle);

    const far = { ...house, x: house.x + 500, z: house.z + 500 };
    expect(applyStreetProfiles([far], seg)[0]).toBe(far);
  });

  it('nearest street index finds the closest segment', () => {
    const idx = new NearestStreetIndex([
      { ax: 0, az: 0, bx: 100, bz: 0, name: 'A' },
      { ax: 0, az: 30, bx: 100, bz: 30, name: 'B' },
    ]);
    expect(idx.nearest(50, 5)?.name).toBe('A');
    expect(idx.nearest(50, 25)?.name).toBe('B');
    expect(idx.nearest(50, 200)).toBeNull();
  });

  it('applies profiles to buildings along every profiled street in the real map', () => {
    const restyled = new Set<string>();
    const palettes = new Map(MIKOLOW_STREET_PROFILES.map((p) => [p.street, p]));
    const idx = new NearestStreetIndex(streets);
    for (const b of map.customBuildings ?? []) {
      if (b.polygon || b.style !== 'domek') continue;
      const near = idx.nearest(b.x, b.z);
      const p = near && palettes.get(near.name);
      if (p?.house && p.house.facadePalette.includes(b.color) && b.roofStyle) restyled.add(p.street);
    }
    for (const p of MIKOLOW_STREET_PROFILES) {
      if (p.house) expect(restyled.has(p.street), p.street).toBe(true);
    }
  });
});
