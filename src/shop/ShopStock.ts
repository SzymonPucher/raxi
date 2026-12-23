import { BALANCE } from '../core/config/balance';
import { Rng } from '../core/Rng';
import { PowerManager } from '../powers/PowerManager';
import { PowerPicker, eligiblePowers } from '../powers/PowerOdds';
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
  registry?: PowerRegistry;
}): ShopStockData {
  const registry = params.registry ?? defaultPowerRegistry;
  const rng = new Rng(params.runSeed).fork(`shop:${params.deliveryCount}:${params.rerollIndex}`);
  const shopPriceMult = params.powerManager.stats.get('shop.priceMult');
  const eligible = eligiblePowers(registry, params.powerManager, params.tier);
  const picker = new PowerPicker(rng, params.powerManager, params.tier);
  const offers: ShopPowerOffer[] = [];

  // 3 regular power offers
  for (let i = 0; i < BALANCE.shopPowerOffersCount; i++) {
    const p = picker.pick(eligible);
    if (!p) break;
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
    const bmPool = eligible.filter((p) => p.rarity === 'rare' || p.rarity === 'legendary');
    const bm = picker.pick(bmPool, false);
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
