import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { PowerManager } from './PowerManager';
import { PowerRegistry } from './PowerRegistry';
import { PowerDef, Rarity } from './PowerTypes';

export type RegularRarity = Exclude<Rarity, 'cursed'>;

/** Chances of each rarity, moving from common to the better ones with every tier (§10.2). */
export function rarityWeights(tier: number): Record<RegularRarity, number> {
  const shift = Math.min(40, tier * BALANCE.draftTierRarityShift);
  return {
    common: Math.max(20, BALANCE.draftRarityBase.common - shift),
    uncommon: BALANCE.draftRarityBase.uncommon + shift * 0.45,
    rare: BALANCE.draftRarityBase.rare + shift * 0.38,
    legendary: BALANCE.draftRarityBase.legendary + shift * 0.17,
  };
}

/** Powers that can still be offered: not cursed, not maxed out, and unlocked at this tier. */
export function eligiblePowers(registry: PowerRegistry, powers: PowerManager, tier: number): PowerDef[] {
  return registry
    .all()
    .filter((p) => p.rarity !== 'cursed' && !powers.isMaxed(p.id) && (p.minTier ?? 0) <= tier);
}

/**
 * Weighted random choice without repeats, shared by the draft, the shop and the Mystery Crate.
 * Powers that go with the ones already owned come up more often, and another stack of an owned
 * one more often still, or builds would drown in a pool this large.
 */
export class PowerPicker {
  private readonly taken = new Set<string>();
  private readonly weights: Record<RegularRarity, number>;
  private readonly ownedTags: Set<string>;

  constructor(
    private readonly rng: Rng,
    private readonly powers: PowerManager,
    tier: number
  ) {
    this.weights = rarityWeights(tier);
    this.ownedTags = powers.getOwnedTags();
  }

  /** With `byRarity` false every rarity in the pool is as likely as the others. */
  pick(pool: PowerDef[], byRarity = true): PowerDef | null {
    const available = pool.filter((p) => !this.taken.has(p.id));
    if (available.length === 0) return null;
    const ofRarity = new Map<Rarity, number>();
    for (const p of available) ofRarity.set(p.rarity, (ofRarity.get(p.rarity) ?? 0) + 1);

    const chosen = this.rng.weightedPick(
      available,
      available.map((p) => {
        let w = byRarity ? this.weights[p.rarity as RegularRarity] / ofRarity.get(p.rarity)! : 1;
        if (p.tags.some((t) => this.ownedTags.has(t))) w *= BALANCE.draftSynergyWeightMult;
        if (this.powers.has(p.id)) w *= BALANCE.draftStackWeightMult;
        return w;
      })
    );
    this.taken.add(chosen.id);
    return chosen;
  }
}
