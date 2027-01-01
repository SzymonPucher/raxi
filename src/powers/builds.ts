import { Rng } from '../core/Rng';
import { PowerDef } from './PowerTypes';

/** Families of powers that make each other stronger. The game never lists them: finding them is the player's part. */
export type BuildId =
  | 'sideways'
  | 'air'
  | 'shave'
  | 'wreck'
  | 'flat'
  | 'button'
  | 'gloves'
  | 'wallet'
  | 'house'
  | 'wanted'
  | 'devil'
  | 'last';

/** What a power does with the number of its build: raise it, strengthen it, turn it into something, or just help. */
export type PowerRole = 'fuel' | 'booster' | 'payoff' | 'tool';

/** The number a build collects. Each one is a counter of the PowerManager under this key. */
export type NumberId = 'heat' | 'miles' | 'nerve' | 'scrap' | 'momentum' | 'charge' | 'wrap';

export interface BuildDef {
  id: BuildId;
  name: string;
  icon: string;
  color: string;
  /** Words that wear the colour of the build in card texts */
  words: string[];
}

const build = (id: BuildId, name: string, icon: string, color: string, words: string[]): BuildDef => ({ id, name, icon, color, words });

export const BUILDS: Record<BuildId, BuildDef> = {
  sideways: build('sideways', 'Sideways', '🔥', '#ff7043', ['Heat']),
  air: build('air', 'Air Raxi', '🪽', '#4fc3f7', ['Miles', 'Mile']),
  shave: build('shave', 'Close Shave', '😬', '#ffd54f', ['Nerve']),
  wreck: build('wreck', 'Wrecking Crew', '🔩', '#b0a089', ['Scrap', 'wrecked', 'wrecks', 'wreck']),
  flat: build('flat', 'Flat Out', '💨', '#69f0ae', ['Momentum']),
  button: build('button', 'Button Masher', '🔘', '#ba9bff', ['Charge']),
  gloves: build('gloves', 'White Gloves', '🫧', '#e1f5fe', ['Wrap']),
  wallet: build('wallet', 'Fat Wallet', '💵', '#9ccc65', ['wallet']),
  house: build('house', 'Full House', '👥', '#f48fb1', ['passengers', 'passenger', 'seat']),
  wanted: build('wanted', 'Most Wanted', '🚔', '#82b1ff', ['police', 'patrols', 'patrol']),
  devil: build('devil', "Devil's Garage", '😈', '#ef5350', ['curses', 'curse']),
  last: build('last', 'Last Call', '⏰', '#ffab91', ['clock']),
};

export const MAIN_BUILDS: readonly BuildId[] = [
  'sideways',
  'air',
  'shave',
  'wreck',
  'flat',
  'button',
  'gloves',
  'wallet',
  'house',
  'wanted',
];
export const SIDE_BUILDS: readonly BuildId[] = ['devil', 'last'];

/** Main builds whose cards are dealt in one shift, out of the ten */
export const BUILDS_IN_TOWN = 5;

/** The builds a shift deals: five main ones and a side one. */
export function pickTown(rng: Rng): BuildId[] {
  return [...rng.shuffle([...MAIN_BUILDS]).slice(0, BUILDS_IN_TOWN), rng.pick([...SIDE_BUILDS])];
}

/** How many of these powers belong to each build. */
export function countBuilds(owned: Iterable<{ def: PowerDef }>): Map<BuildId, number> {
  const counts = new Map<BuildId, number>();
  for (const { def } of owned) {
    for (const b of def.builds ?? []) counts.set(b, (counts.get(b) ?? 0) + 1);
  }
  return counts;
}

/** Fewer powers than this are a coincidence, not a build */
const BUILD_MIN_POWERS = 3;

/** The build most of the powers belong to, or null while there is none to speak of. */
export function strongestBuild(owned: Iterable<{ def: PowerDef }>): BuildId | null {
  let best: BuildId | null = null;
  let most = BUILD_MIN_POWERS - 1;
  for (const [id, count] of countBuilds(owned)) {
    // A main build names a shift before a side build does
    const more = count > most || (count === most && best !== null && SIDE_BUILDS.includes(best) && MAIN_BUILDS.includes(id));
    if (!more) continue;
    best = id;
    most = count;
  }
  return best;
}

export interface PowerPair {
  id: string;
  name: string;
  powers: string[];
  /** What the powers do together */
  text: string;
}

const pair = (name: string, powers: string[], text: string): PowerPair => ({ id: powers.join('+'), name, powers, text });

/** Powers that do something together that none of them can do alone. The notebook keeps the ones a player has found. */
export const PAIRS: readonly PowerPair[] = [
  pair('Eternal Flame', ['hot_rims', 'drift_king'], 'Heat never drops during a ride, so every drift gives back up to 0.75 s a second.'),
  pair('Swing Dance', ['wrecking_ball', 'hot_rims'], 'The ball swings in every drift, and drifting is all you do.'),
  pair('Moon Landing', ['hydraulics', 'moon_springs', 'trampoline_tires'], 'One hop becomes a long flight and a second one.'),
  pair('Meteor', ['landing_party', 'hydraulics'], 'A wrecking blast on demand, wider with every second of flight.'),
  pair('Traffic Jam Session', ['rush_hour_fm', 'rush_hour_hero'], 'More cars to miss, and each miss buys time.'),
  pair('Ice in the Veins', ['nerves_of_steel', 'danger_money'], '15 Nerve pays +75% on every fare, and one crash takes only half of it.'),
  pair('Look, No Hands', ['matador_cape', 'scrap_dealer'], 'Collect Scrap without touching a car.'),
  pair('Chain Lightning', ['tesla_coil', 'domino_effect', 'spare_parts'], 'Lightning wrecks cars in twos, and every third wreck gives 2 s.'),
  pair('Bull in a Coal Shop', ['bison_horns', 'kopciuch_stove'], 'Every rammed car burns: +24% speed after three.'),
  pair('No Brakes', ['tractor_beam', 'ejector_seat', 'hamster_drive'], 'No stop ever breaks the Momentum.'),
  pair('Slipstream Special', ['tailwind', 'windsock', 'nitro_tank'], 'Every slipstream makes the running boost longer.'),
  pair('Time Warp', ['sound_barrier', 'disco_ball'], 'Momentum survives a corner, so the clock stays slow.'),
  pair('Rolling Thunder', ['newtons_cradle', 'spare_battery', 'barrel_roll'], 'Rolls back to back, each past another car.'),
  pair('Double Strike', ['echo_chamber', 'bowling_ball'], 'Two balls and two chances of a $25 strike.'),
  pair('Handle with Care', ['packing_peanuts', 'extra_layer', 'sealed_delivery'], 'Wrap grows with every pickup and pays every fare.'),
  pair('Crash Test', ['airbag_cannon', 'bubble_wrap', 'scrap_dealer'], 'Crashing on purpose earns Scrap and costs no rating.'),
  pair('Compound Interest', ['money_clip', 'piggy_bank'], 'Saving pays interest and raises every fare.'),
  pair('Gold Rush', ['coin_trail', 'coin_magnet'], 'Coins come to you, worth up to $5 each.'),
  pair('Night Bus', ['folding_seat', 'group_ticket', 'chain_reaction'], 'Every extra passenger pays, and the combo never ends.'),
  pair('Slide Show', ['slide_in_service', 'double_booking'], 'Slide past two stops in one drift.'),
  pair('Smoke and Mirrors', ['smoke_screen', 'fake_plates'], 'Gone in a cloud, and nobody remembers the plate.'),
  pair('Prime Time', ['breaking_news', 'wanted_poster'], 'Being wanted pays every second, and once more with every fare.'),
  pair('Bonnie and Clyde', ['getaway_driver', 'wanted_poster'], 'The more they want you, the faster and the richer you get.'),
  pair('Bad Luck Club', ['black_cat', 'devils_tail'], 'A curse in every draft, and each one makes you faster and richer.'),
  pair('Closing Time', ['overtime', 'last_orders_bell', 'photo_finish'], 'The last 20 seconds last twice as long and pay the most.'),
];

/** The pairs that become complete when a power joins the others. */
export function pairsWith(powerId: string, has: (id: string) => boolean): PowerPair[] {
  return PAIRS.filter((p) => p.powers.includes(powerId) && p.powers.every((id) => id === powerId || has(id)));
}

/** An owned power that a card on offer would work with, for a hint on the card. */
export function goesWith(power: PowerDef, owned: readonly { def: PowerDef }[]): PowerDef | null {
  const others = owned.map((o) => o.def).filter((def) => def.id !== power.id);
  const partners = PAIRS.filter((p) => p.powers.includes(power.id)).flatMap((p) => p.powers);
  const shares = (def: PowerDef) => def.role !== 'tool' && power.role !== 'tool' && def.role !== power.role;
  return (
    others.find((def) => partners.includes(def.id)) ??
    others.find((def) => shares(def) && def.keywords?.some((k) => power.keywords?.includes(k))) ??
    others.find((def) => shares(def) && def.builds?.[0] !== undefined && def.builds[0] === power.builds?.[0]) ??
    null
  );
}
