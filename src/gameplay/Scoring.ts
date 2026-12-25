import { BALANCE } from '../core/config/balance';
import { Grade } from '../core/EventBus';
import { PassengerTypeDef } from './Passenger';

export function clamp(v: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, v));
}

export function computeTier(totalDeliveries: number): number {
  return Math.floor(Math.max(0, totalDeliveries) / BALANCE.deliveriesPerTier);
}

export function computeDecay(tier: number): number {
  const late = Math.max(0, tier - BALANCE.decayLateTier);
  return BALANCE.decayBase ** (Math.max(0, tier) - late) * BALANCE.decayLateBase ** late;
}

export function computeVPar(tier: number): number {
  return BALANCE.vParBase + BALANCE.vParPerTier * Math.max(0, tier);
}

export function computeParTime(routeLength: number, tier: number, parMult = 1.0): number {
  const vPar = computeVPar(tier);
  return (BALANCE.parTimeOffset + routeLength / vPar) * parMult * BALANCE.rideTimeMult;
}

export function computePickupBonus(
  routeLength: number,
  tier: number,
  pickupStatMult = 1.0,
  passengerPickupMult = 1.0
): number {
  const decay = computeDecay(tier);
  return (
    (BALANCE.pickupBonusBase + BALANCE.pickupBonusPerMeter * routeLength) *
    decay *
    BALANCE.rideTimeMult *
    pickupStatMult *
    passengerPickupMult
  );
}

export interface RatingInputs {
  routeLength: number;
  parTime: number;
  actualTime: number;
  stylePoints: number;
  safetyPenaltySum: number;
  safetyPenaltyStatMult: number;
  passenger: PassengerTypeDef;
  extraStyleWeight?: number;
  /** Added to the quality of the ride, on a scale of 0 to 1 */
  qualityBonus?: number;
  /** Share of the Daredevil License's curse: 1 takes all of the safety rating */
  safetyLoss?: number;
}

export interface ComputedRatings {
  speedRating: number;
  styleRating: number;
  safetyRating: number;
  /** How much each rating counts for the quality, as shares that add up to 1 */
  weights: PassengerTypeDef['weights'];
  quality: number;
  grade: Grade;
  /** What style beyond 100% adds to the cash, as a share of it */
  styleTip: number;
}

export function computeStyleTarget(routeLength: number): number {
  return Math.max(10, BALANCE.styleTargetPerMeter * routeLength);
}

/**
 * Returns the style rating fraction (0..1 scale) gained per second from speed.
 * Below 100 km/h: 0.
 * At/above 100 km/h: percentage per 5 s is `0.25 * (velocityKmh - 100) + 1`
 * (1% per 5 s at 100 km/h, 30% per 5 s at 216 km/h).
 */
export function computeSpeedStyleFractionPerSec(speedMs: number): number {
  const velocityKmh = speedMs * 3.6;
  if (velocityKmh < BALANCE.styleSpeedMinKmh) return 0;
  const pctPerInterval =
    BALANCE.styleSpeedBasePctPer5s +
    BALANCE.styleSpeedSlopePerKmh * (velocityKmh - BALANCE.styleSpeedMinKmh);
  return pctPerInterval / (100 * BALANCE.styleSpeedIntervalSec);
}

export function computeRatings(inp: RatingInputs): ComputedRatings {
  const speedRating = clamp((1.5 * inp.parTime - inp.actualTime) / Math.max(1, inp.parTime), 0, 1);
  const styleTarget = computeStyleTarget(inp.routeLength);
  const style = inp.stylePoints / styleTarget;
  const styleRating = clamp(style, 0, 1);
  const styleTip = clamp((style - 1) * BALANCE.styleTipPerExtra, 0, BALANCE.styleTipMax);
  const safetyRating =
    clamp(1 - inp.safetyPenaltySum * inp.safetyPenaltyStatMult, 0, 1) * (1 - (inp.safetyLoss ?? 0));

  let wSpeed = inp.passenger.weights.speed;
  let wStyle = inp.passenger.weights.style + (inp.extraStyleWeight ?? 0);
  let wSafety = inp.passenger.weights.safety;
  const wSum = wSpeed + wStyle + wSafety;
  if (wSum > 0) {
    wSpeed /= wSum;
    wStyle /= wSum;
    wSafety /= wSum;
  }

  const quality = clamp(wSpeed * speedRating + wStyle * styleRating + wSafety * safetyRating + (inp.qualityBonus ?? 0), 0, 1);
  const grade = gradeFromQuality(quality);

  return {
    speedRating,
    styleRating,
    safetyRating,
    weights: { speed: wSpeed, style: wStyle, safety: wSafety },
    quality,
    grade,
    styleTip,
  };
}

export function gradeFromQuality(q: number): Grade {
  if (q >= BALANCE.grades.S) return 'S';
  if (q >= BALANCE.grades.A) return 'A';
  if (q >= BALANCE.grades.B) return 'B';
  if (q >= BALANCE.grades.C) return 'C';
  return 'D';
}

export interface DeliveryRewardInput {
  routeLength: number;
  tier: number;
  ratings: ComputedRatings;
  passenger: PassengerTypeDef;
  comboMult: number;
  deliveryTimeStatMult: number;
  cashStatMult: number;
  tipStatMult: number;
  perfectDrive: boolean;
  celebrityChauffeurOwned?: boolean;
  midasTriple?: boolean;
}

export interface DeliveryRewardResult {
  deliveryTimeBonus: number;
  baseFare: number;
  tip: number;
  cash: number;
}

export function computeDeliveryRewards(inp: DeliveryRewardInput): DeliveryRewardResult {
  const decay = computeDecay(inp.tier);
  const isGrandma = inp.passenger.id === 'grandma';

  // §8.2a & §9.3: Grandma uses safetyRating as timeQ instead of Q
  const timeQ = isGrandma ? inp.ratings.safetyRating : inp.ratings.quality;
  let deliveryTimeBonus =
    BALANCE.rideTimeMult *
    BALANCE.deliveryBonusPerMeter *
    inp.routeLength *
    (BALANCE.deliveryBonusMinFactor + BALANCE.deliveryBonusQualityFactor * timeQ) *
    decay *
    inp.deliveryTimeStatMult *
    inp.passenger.deliveryTimeBonusMult;

  const baseFare = BALANCE.baseFareFixed + BALANCE.baseFarePerMeter * inp.routeLength;
  let tip =
    baseFare *
    inp.ratings.quality *
    (inp.ratings.grade === 'S' ? BALANCE.gradeSTipMultiplier : 1.0) *
    inp.tipStatMult;

  if (isGrandma && inp.perfectDrive) {
    deliveryTimeBonus *= BALANCE.grandmaPerfectTimeMult;
    tip *= BALANCE.grandmaPerfectTipMult;
  }

  let typeMult = inp.passenger.cashMult;
  if (inp.passenger.id === 'celebrity' && inp.celebrityChauffeurOwned) {
    typeMult = 4.0; // Celebrity Chauffeur (#28)
  }

  let cash = (baseFare + tip) * inp.comboMult * typeMult * inp.cashStatMult * (1 + inp.ratings.styleTip);

  if (inp.midasTriple) {
    cash *= 3;
    deliveryTimeBonus *= 3;
  }

  return {
    deliveryTimeBonus: Math.round(deliveryTimeBonus * 10) / 10,
    baseFare: Math.round(baseFare),
    tip: Math.round(tip),
    cash: Math.round(cash),
  };
}
