import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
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

/**
 * Pure seeded Power Draft generator (§10.2):
 * - Rarity weights shifted +3% from common per tier
 * - Synergy weighting x1.5 when sharing tags with owned powers, x2 for another stack of an owned one
 * - Never duplicates cards or offers maxed-out powers
 * - First draft of shift ALWAYS includes at least one active ability
 * - With a Golden Ticket all cards are rare or better
 * - From tier 2+, occasional 4th Devil's Deal cursed card
 */
export function generateDraftOffer(params: {
  rng: Rng;
  powerManager: PowerManager;
  tier: number;
  draftNumber: number; // 1-indexed (1 = first draft of shift)
  onlyRare?: boolean;
  registry?: PowerRegistry;
}): DraftOffer {
  const registry = params.registry ?? defaultPowerRegistry;
  const numChoices = Math.max(1, Math.round(params.powerManager.stats.get('draft.choices')));
  const eligible = eligiblePowers(registry, params.powerManager, params.tier).filter(
    (p) => !params.onlyRare || p.rarity === 'rare' || p.rarity === 'legendary'
  );
  const picker = new PowerPicker(params.rng, params.powerManager, params.tier);
  const chosen: PowerDef[] = [];

  // Guarantee: first draft of a shift ALWAYS includes at least one active ability (§10.2)
  if (params.draftNumber === 1) {
    const firstActive = picker.pick(eligible.filter((p) => Boolean(p.active)));
    if (firstActive) chosen.push(firstActive);
  }

  while (chosen.length < numChoices) {
    const next = picker.pick(eligible);
    if (!next) break;
    chosen.push(next);
  }

  // Shuffle order so guaranteed active isn't always slot 0
  const cards = params.rng.shuffle(chosen);

  // Occasional 4th Devil's Deal cursed card from tier 2 (§10.2)
  let curseCard: PowerDef | undefined;
  if (params.tier >= BALANCE.draftCurseMinTier && params.rng.chance(BALANCE.draftCurseChance)) {
    const cursedPool = registry
      .byRarity('cursed')
      .filter((p) => !params.powerManager.isMaxed(p.id) && (p.minTier ?? 0) <= params.tier);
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
