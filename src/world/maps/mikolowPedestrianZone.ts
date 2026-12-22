import { PedestrianZoneDef } from '../mapData';
import layout from './mikolowPedestrianZone.json';

/**
 * Mikołów's car-free centre: Rynek (the main square), ul. Jana Pawła II and the pedestrian part
 * of ul. Krakowska. In the real town these are paved for people and closed to cars.
 *
 * The outline lives in mikolowPedestrianZone.json because blender/build_main_square.py paves
 * exactly the same ground. After changing an outline, rebuild the model.
 */
export const MIKOLOW_PEDESTRIAN_ZONE: PedestrianZoneDef = {
  areas: layout.areas.map((a) => ({
    name: a.name,
    polygon: a.polygon.map(([x, z]) => [x, z] as [number, number]),
  })),
  walks: layout.walks.map((w) => ({
    street: w.street,
    from: [w.from[0], w.from[1]],
    to: [w.to[0], w.to[1]],
  })),
};

/**
 * The OSM ways that run through that zone, as `from->to` keys of RAW_EDGES. They are left out of
 * the road graph, so there is no carriageway, traffic, route or pickup on them.
 */
export const MIKOLOW_PEDESTRIAN_WAYS: ReadonlySet<string> = new Set([
  // Rynek
  'm_739->m_721',
  'm_721->m_756',
  'm_756->m_776',
  'm_756->m_775',
  'm_775->m_776',
  'm_775->m_784',
  'm_784->m_670',
  'm_670->m_631',
  'm_777->m_778',
  'm_778->m_776',
  'm_778->m_784',
  'm_776->m_847',
  'm_847->m_739',
  // Passage from Rynek to ul. św. Wojciecha
  'm_755->m_756',
  'm_755->m_637',
  // ul. Jana Pawła II
  'm_721->m_722',
  'm_722->m_723',
  'm_723->m_724',
  'm_724->m_725',
  // ul. Krakowska between Plac Synagogi and ul. św. Wojciecha
  'm_639->m_631',
  'm_631->m_632',
]);
