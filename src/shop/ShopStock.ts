import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { PowerManager } from '../powers/PowerManager';
import { BuildId } from '../powers/builds';
import { dealCards } from '../powers/Draft';
import { eligiblePowers } from '../powers/PowerOdds';
import { PowerRegistry, defaultPowerRegistry } from '../powers/PowerRegistry';
import { PowerDef } from '../powers/PowerTypes';
import { computePowerPrice } from './Pricing';

export interface ShopPowerOffer {
  offerId: string;
  power: PowerDef;
  price: number;
  isBlackMarket: boolean;
  purchased: boolean;
}

export interface ShopStockData {
  deliveryKey: number;
  rerollIndex: number;
  offers: ShopPowerOffer[];
}

/**
 * Deterministic garage shop stock (§8.7):
 * Seeded from (runSeed, deliveryCount, rerollIndex) so visiting any garage twice between
 * deliveries yields IDENTICAL stock, and completing a delivery regenerates fresh stock.
 */
export function generateShopStock(params: {
  runSeed: number;
  deliveryCount: number;
  rerollIndex: number;
  tier: number;
  powerManager: PowerManager;
  town?: readonly BuildId[];
  registry?: PowerRegistry;
}): ShopStockData {
  const registry = params.registry ?? defaultPowerRegistry;
  const rng = new Rng(params.runSeed).fork(`shop:${params.deliveryCount}:${params.rerollIndex}`);
  const shopPriceMult = params.powerManager.stats.get('shop.priceMult');
  const offers: ShopPowerOffer[] = [];

  // 3 regular power offers, dealt like the cards of a draft
  const regular = dealCards({ ...params, rng, registry, count: BALANCE.shopPowerOffersCount });
  for (const [i, p] of regular.entries()) {
    const variance = rng.range(-1, 1);
    offers.push({
      offerId: `offer_${params.deliveryCount}_${params.rerollIndex}_${i}`,
      power: p,
      price: computePowerPrice({
        rarity: p.rarity,
        tier: params.tier,
        varianceFactor: variance,
        shopPriceMult,
        isBlackMarket: false,
      }),
      isBlackMarket: false,
      purchased: false,
    });
  }

  // Black market (40% chance of 1 extra Rare or Legendary at +25% price)
  if (rng.chance(BALANCE.shopBlackMarketChance)) {
    const pool = eligiblePowers(registry, params.powerManager, params.tier, params.town);
    const bmPool = pool.filter((p) => (p.rarity === 'rare' || p.rarity === 'legendary') && !regular.includes(p));
    const bm = bmPool.length > 0 ? rng.pick(bmPool) : null;
    if (bm) {
      const variance = rng.range(-1, 1);
      offers.push({
        offerId: `bm_${params.deliveryCount}_${params.rerollIndex}`,
        power: bm,
        price: computePowerPrice({
          rarity: bm.rarity,
          tier: params.tier,
          varianceFactor: variance,
          shopPriceMult,
          isBlackMarket: true,
        }),
        isBlackMarket: true,
        purchased: false,
      });
    }
  }

  return {
    deliveryKey: params.deliveryCount,
    rerollIndex: params.rerollIndex,
    offers,
  };
}
