/** A spot where a part that stands on its own feet is strapped to the taxi (metres, y = 0 on the road). */
export interface ShelfPlace {
  x: number;
  y: number;
  z: number;
}

export interface ShelfLayout {
  places: Map<string, ShelfPlace>;
  /** Something hangs behind the boot, so the carrier has to be there */
  carrier: boolean;
  /** Height of the floor of every extra storey above the roof */
  decks: number[];
  /** Height of the tallest thing up there, for the camera to look over */
  top: number;
}

interface Spot extends ShelfPlace {
  area: Area;
  /** Parts of the bodywork that are in the way */
  blockedBy?: string[];
}

type Area = 'boot' | 'roof' | 'carrier' | 'bonnet';

export const ROOF = 1.42;
/** From one storey of the roof rack to the next */
export const DECK_RISE = 0.62;
const ITEM_HEIGHT = 0.6;

/** The powers whose part is an object of its own (blender/powers_*.py); the others are built into the bodywork. */
export const STANDING_PARTS: ReadonlySet<string> = new Set([
  'generous_meter',
  'smooth_operator',
  'tip_jar',
  'local_knowledge',
  'mechanics_discount',
  'double_booking',
  'coffee_thermos',
  'time_bank',
  'second_shift',
  'ghost_cab',
  'shockwave',
  'flux_capacitor',
  'piggy_bank',
  'jump_leads',
  'coin_trail',
  'dashcam',
  'last_orders_bell',
  'storm_umbrella',
  'crash_dummy',
  'holiday_luggage',
  'wrong_way_license',
  'hamster_drive',
  'garden_gnome',
  'kopciuch_stove',
  'fireworks_rack',
  'one_armed_bandit',
  'disco_ball',
  'ejector_seat',
  'tractor_beam',
  'newtons_cradle',
  'tesla_coil',
  'time_gates',
  'mystery_crate',
  'brick_on_pedal',
  'ticking_bomb',
  'pocket_ramp',
  'yoink_magnet',
  'bowling_ball',
  'deep_freeze',
  'snooze_button',
  'wormhole',
  'slide_in_service',
  'air_miles',
  'landing_party',
  'first_class',
  'rush_hour_fm',
  'nerves_of_steel',
  'danger_money',
  'matador_cape',
  'scrap_dealer',
  'spare_parts',
  'domino_effect',
  'tailwind',
  'fotoradar',
  'egg_timer',
  'spare_battery',
  'glovebox',
  'echo_chamber',
  'extra_layer',
  'sealed_delivery',
  'green_wave',
  'packing_peanuts',
  'airbag_cannon',
  'money_clip',
  'coin_magnet',
  'money_to_burn',
  'time_is_money',
  'folding_seat',
  'group_ticket',
  'carpool_lane',
  'black_cat',
  'fine_print',
  'overtime',
  'borrowed_time',
  'club_jacket',
  'police_scanner',
  'uncle_in_uniform',
  'smoke_screen',
  'oil_slick',
  'doughnut_box',
  'getaway_driver',
  'wanted_poster',
  'breaking_news',
]);

const SPOTS: Spot[] = [
  { area: 'boot', x: 0.55, y: 1.1, z: 2.14 },
  { area: 'boot', x: -0.55, y: 1.1, z: 2.14 },
  { area: 'boot', x: 0, y: 1.11, z: 2.16, blockedBy: ['rocket_booster'] },
  { area: 'roof', x: 0.4, y: 1.41, z: 1.1 },
  { area: 'roof', x: -0.4, y: 1.41, z: 1.1 },
  { area: 'carrier', x: 0.5, y: 0.72, z: 2.73 },
  { area: 'carrier', x: -0.5, y: 0.72, z: 2.73 },
  { area: 'bonnet', x: 0.5, y: 0.94, z: -1.4 },
  { area: 'bonnet', x: -0.5, y: 0.94, z: -1.4 },
  { area: 'bonnet', x: 0.45, y: 0.85, z: -1.92 },
  { area: 'bonnet', x: -0.45, y: 0.85, z: -1.92 },
];

/** Six more places on every extra storey. */
const DECK_SPOTS = [-0.36, 0.36].flatMap((z) => [0.4, -0.4, 0].map((x) => ({ x, z: 0.55 + z })));

/** Where things feel at home; everything else goes on the boot first, in plain view of the camera. */
const HOME: Record<string, Area> = {
  storm_umbrella: 'roof',
  tractor_beam: 'roof',
  disco_ball: 'roof',
  tesla_coil: 'roof',
  local_knowledge: 'roof',
  fireworks_rack: 'roof',
  yoink_magnet: 'roof',
  wrong_way_license: 'roof',
  holiday_luggage: 'carrier',
  mystery_crate: 'carrier',
  pocket_ramp: 'carrier',
  landing_party: 'roof',
  matador_cape: 'roof',
  tailwind: 'roof',
  fotoradar: 'roof',
  carpool_lane: 'roof',
  money_to_burn: 'roof',
  danger_money: 'carrier',
  sealed_delivery: 'carrier',
  packing_peanuts: 'carrier',
  folding_seat: 'carrier',
  smoke_screen: 'carrier',
  oil_slick: 'carrier',
  breaking_news: 'roof',
  glovebox: 'bonnet',
  spare_battery: 'bonnet',
  jump_leads: 'bonnet',
  brick_on_pedal: 'bonnet',
  coffee_thermos: 'bonnet',
};

/** Must have nothing above them. */
const NEEDS_SKY = ['storm_umbrella', 'tractor_beam', 'fireworks_rack', 'tesla_coil', 'money_to_burn', 'airbag_cannon', 'breaking_news'];

/** What rises above the roof sign, and how high: a storey has to clear it. */
const TALL_ROOF_GEAR: Array<[string, number]> = [
  ['roof_billboard', 2.3],
  ['midas_meter', 2.0],
];

/** `owned` lists all powers in the order they were picked up; `standsAlone` picks those with a part for the shelf. */
export function arrangeShelf(owned: readonly string[], standsAlone: (id: string) => boolean): ShelfLayout {
  const free = SPOTS.filter((s) => !s.blockedBy?.some((id) => owned.includes(id)));
  const items = owned.filter(standsAlone);
  const upstairs = Math.max(0, items.length - free.length);

  // With storeys on the roof, what needs the sky goes to the top of them
  const byRoom = upstairs > 0 ? items.filter((id) => NEEDS_SKY.includes(id)) : [];
  const decked = new Set(byRoom.slice(0, upstairs));
  for (let i = items.length - 1; i >= 0 && decked.size < upstairs; i--) decked.add(items[i]);

  const places = new Map<string, ShelfPlace>();
  let carrier = false;
  let top = ROOF;
  const settle = (id: string, areas: Area[] | null): boolean => {
    const index = free.findIndex((s) => !areas || areas.includes(s.area));
    if (index < 0) return false;
    const [{ x, y, z, area }] = free.splice(index, 1);
    places.set(id, { x, y, z });
    if (area === 'carrier') carrier = true;
    if (area === 'roof') top = Math.max(top, y + ITEM_HEIGHT);
    return true;
  };
  const downstairs = items.filter((id) => !decked.has(id));
  for (const id of downstairs) if (HOME[id]) settle(id, [HOME[id]]);
  for (const id of downstairs) if (!places.has(id)) settle(id, null);

  const decks: number[] = [];
  let floor = ROOF + DECK_RISE;
  for (const [id, height] of TALL_ROOF_GEAR) if (owned.includes(id)) floor = Math.max(floor, height);
  const queue = [...decked].sort((a, b) => Number(NEEDS_SKY.includes(a)) - Number(NEEDS_SKY.includes(b)));
  queue.forEach((id, i) => {
    const storey = Math.floor(i / DECK_SPOTS.length);
    const spot = DECK_SPOTS[i % DECK_SPOTS.length];
    if (storey >= decks.length) decks.push(floor + storey * DECK_RISE);
    places.set(id, { x: spot.x, y: decks[storey], z: spot.z });
    top = decks[storey] + ITEM_HEIGHT;
  });
  return { places, carrier, decks, top };
}
