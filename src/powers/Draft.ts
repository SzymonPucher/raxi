import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { BuildId, MAIN_BUILDS } from './builds';
import { PowerManager } from './PowerManager';
import { PowerPicker, eligiblePowers } from './PowerOdds';
import { PowerRegistry, defaultPowerRegistry } from './PowerRegistry';
import { PowerDef } from './PowerTypes';

export interface DraftOffer {
  cards: PowerDef[];
  curseCard?: PowerDef;
  draftNumber: number;
  tier: number;
}

export interface DealParams {
  rng: Rng;
  powerManager: PowerManager;
  tier: number;
  count: number;
  /** Builds whose powers are dealt in this shift; all of them if left out */
  town?: readonly BuildId[];
  onlyRare?: boolean;
  registry?: PowerRegistry;
}

/** One starter card each of different builds, among them an ability if there is one. */
function dealStarters(picker: PowerPicker, params: DealParams, pool: PowerDef[]): PowerDef[] {
  const builds = params.rng.shuffle([...(params.town ?? MAIN_BUILDS)].filter((b) => MAIN_BUILDS.includes(b)));
  const starters = (build: BuildId) => pool.filter((p) => p.starter && p.builds?.includes(build));
  const cards: PowerDef[] = [];
  const withAbility = builds.find((b) => starters(b).some((p) => p.active));
  for (const build of withAbility ? [withAbility, ...builds.filter((b) => b !== withAbility)] : builds) {
    if (cards.length >= params.count) break;
    const abilityFirst = build === withAbility;
    // A card of a build that is already on the table would not open another way
    const fresh = starters(build).filter((p) => abilityFirst ? p.active : !cards.some((c) => c.builds?.includes(build)) && !p.active);
    const card = picker.pick(fresh.length > 0 ? fresh : starters(build));
    if (card) cards.push(card);
  }
  return cards;
}

/**
 * Cards that follow the player: the first belongs to the strongest build and is never a mere tool,
 * the last can be anything, and those in between lean towards what is already on the taxi.
 */
export function dealCards(params: DealParams, first = false): PowerDef[] {
  const { rng, powerManager, tier, town, count } = params;
  const pool = eligiblePowers(params.registry ?? defaultPowerRegistry, powerManager, tier, town).filter(
    (p) => !params.onlyRare || p.rarity === 'rare' || p.rarity === 'legendary'
  );
  const picker = new PowerPicker(rng, powerManager, tier);
  const cards = first ? dealStarters(picker, params, pool) : [];
  const main = picker.mainBuild(town);
  if (!first && main) {
    const card = picker.pick(pool.filter((p) => p.builds?.includes(main) && p.role !== 'tool'), picker.finishing(main));
    if (card) cards.push(card);
  }
  while (cards.length < count) {
    const card = picker.pick(pool, cards.length < count - 1 ? picker.leaning(main) : undefined);
    if (!card) break;
    cards.push(card);
  }
  return cards;
}

/**
 * Pure seeded Power Draft generator (§10.2):
 * - Rarity weights shifted +3% from common per tier
 * - The first draft of a shift is a fork: starter cards of different builds
 * - Later drafts follow the player, see dealCards
 * - Never duplicates cards or offers maxed-out powers
 * - With a Golden Ticket all cards are rare or better
 * - From tier 2+, occasional 4th Devil's Deal cursed card; with a Black Cat in every draft
 */
export function generateDraftOffer(params: Omit<DealParams, 'count'> & { draftNumber: number }): DraftOffer {
  const registry = params.registry ?? defaultPowerRegistry;
  const count = Math.max(1, Math.round(params.powerManager.stats.get('draft.choices')));
  const cards = params.rng.shuffle(dealCards({ ...params, count }, params.draftNumber === 1));

  // Occasional 4th Devil's Deal cursed card from tier 2 (§10.2)
  let curseCard: PowerDef | undefined;
  const blackCat = params.powerManager.has('black_cat');
  if (blackCat || (params.tier >= BALANCE.draftCurseMinTier && params.rng.chance(BALANCE.draftCurseChance))) {
    const cursedPool = registry
      .byRarity('cursed')
      .filter((p) => !params.powerManager.isMaxed(p.id) && (blackCat || (p.minTier ?? 0) <= params.tier));
    if (cursedPool.length > 0) {
      curseCard = params.rng.pick(cursedPool);
    }
  }

  return {
    cards,
    curseCard,
    draftNumber: params.draftNumber,
    tier: params.tier,
  };
}
