import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { BuildId, countBuilds } from './builds';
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

/** Powers that can still be offered: not cursed, not maxed out, unlocked at this tier and dealt in this town. */
export function eligiblePowers(
  registry: PowerRegistry,
  powers: PowerManager,
  tier: number,
  town?: readonly BuildId[]
): PowerDef[] {
  return registry
    .all()
    .filter((p) => p.rarity !== 'cursed' && !powers.isMaxed(p.id) && (p.minTier ?? 0) <= tier && isInTown(p, town));
}

/** Powers without a build go with everything, so they are always around. */
function isInTown(power: PowerDef, town?: readonly BuildId[]): boolean {
  return !town || !power.builds || power.builds.some((b) => town.includes(b));
}

/** Weighted random choice without repeats, shared by the draft, the shop and the Mystery Crate. */
export class PowerPicker {
  private readonly taken = new Set<string>();
  private readonly weights: Record<RegularRarity, number>;
  private readonly owned: Map<BuildId, number>;

  constructor(
    private readonly rng: Rng,
    powers: PowerManager,
    tier: number
  ) {
    this.weights = rarityWeights(tier);
    this.owned = countBuilds(powers.getOwnedList());
  }

  /** Every rarity comes up as often as its weight says, however many powers it has in the pool. */
  pick(pool: PowerDef[], bonus: (power: PowerDef) => number = () => 1): PowerDef | null {
    const available = pool.filter((p) => !this.taken.has(p.id));
    if (available.length === 0) return null;
    const ofRarity = new Map<Rarity, number>();
    for (const p of available) ofRarity.set(p.rarity, (ofRarity.get(p.rarity) ?? 0) + 1);

    const chosen = this.rng.weightedPick(
      available,
      available.map((p) => (this.weights[p.rarity as RegularRarity] / ofRarity.get(p.rarity)!) * bonus(p))
    );
    this.taken.add(chosen.id);
    return chosen;
  }

  /** The build most owned powers belong to; a draw is settled by chance. Null without any. */
  mainBuild(town?: readonly BuildId[]): BuildId | null {
    const inTown = [...this.owned].filter(([id]) => !town || town.includes(id));
    const most = Math.max(0, ...inTown.map(([, n]) => n));
    return most > 0 ? this.rng.pick(inTown.filter(([, n]) => n === most).map(([id]) => id)) : null;
  }

  /** The more powers of a build are on the taxi, the more likely its others are. */
  leaning(main: BuildId | null): (power: PowerDef) => number {
    return (power) => {
      const owned = Math.max(0, ...(power.builds ?? []).map((b) => this.owned.get(b) ?? 0));
      return (1 + Math.min(BALANCE.draftOwnedBuildMax, owned)) * this.finishing(main)(power);
    };
  }

  /** A build that is well under way gets a better chance of its legendary. */
  finishing(main: BuildId | null): (power: PowerDef) => number {
    const ready = main !== null && (this.owned.get(main) ?? 0) >= BALANCE.draftLegendaryFrom;
    return (power) => (ready && power.rarity === 'legendary' && power.builds?.includes(main) ? BALANCE.draftLegendaryMult : 1);
  }
}
