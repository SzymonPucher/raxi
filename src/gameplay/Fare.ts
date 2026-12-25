import { BALANCE } from '../core/config/balance';
import type { PowerManager } from '../powers/PowerManager';
import type { PowerSense } from '../powers/PowerTypes';
import { PassengerTypeDef, TripLengthCategory } from './Passenger';
import {
  ComputedRatings,
  DeliveryRewardResult,
  computeDeliveryRewards,
  computeParTime,
  computeRatings,
  computeStyleTarget,
} from './Scoring';

export interface ActiveFare {
  id: string;
  passenger: PassengerTypeDef;
  destinationName: string;
  destinationX: number;
  destinationY: number;
  destinationZ: number;
  tripCategory: TripLengthCategory;
  routeLength: number;
  parTime: number;
  patienceMax: number;
  elapsed: number;
  stylePoints: number;
  safetyPenalties: number;
  accidents: number;
  ruleViolations: number;
  stopHoldTimer: number;
  hasSpecialAudio: boolean;
  /** Has said that they are about to get off */
  hasWarned: boolean;
}

export function createActiveFare(params: {
  id: string;
  passenger: PassengerTypeDef;
  destinationName: string;
  destinationX: number;
  destinationY: number;
  destinationZ: number;
  tripCategory: TripLengthCategory;
  routeLength: number;
  tier: number;
  patienceStatMult: number;
  hasSpecialAudio?: boolean;
}): ActiveFare {
  const parTime = computeParTime(params.routeLength, params.tier, params.passenger.parMult);
  const patienceMax =
    parTime * BALANCE.patienceMultiplier * params.passenger.patienceMult * params.patienceStatMult;

  return {
    id: params.id,
    passenger: params.passenger,
    destinationName: params.destinationName,
    destinationX: params.destinationX,
    destinationY: params.destinationY,
    destinationZ: params.destinationZ,
    tripCategory: params.tripCategory,
    routeLength: params.routeLength,
    parTime,
    patienceMax,
    elapsed: 0,
    stylePoints: 0,
    safetyPenalties: 0,
    accidents: 0,
    ruleViolations: 0,
    stopHoldTimer: 0,
    hasSpecialAudio: params.hasSpecialAudio ?? false,
    hasWarned: false,
  };
}

export function addFareStyleFraction(fare: ActiveFare, ratingFraction: number): number {
  if (ratingFraction <= 0) return 0;
  const points = ratingFraction * computeStyleTarget(fare.routeLength);
  fare.stylePoints += points;
  return points;
}

export interface FareRewardPreview {
  ratings: ComputedRatings;
  rewards: DeliveryRewardResult;
  perfectDrive: boolean;
  midasTriple: boolean;
}

export interface FareRewardSituation {
  fare: ActiveFare;
  tier: number;
  deliveriesCompleted: number;
  deliveryComboMult: number;
  powers: PowerManager;
  sense: PowerSense;
  /** Passengers who stay on board */
  others: number;
  /** How many other deliveries come first */
  deliveryOrderOffset?: number;
}

/** What a passenger would pay and how they would rate the ride if it ended now. */
export function evaluateFareRewards(now: FareRewardSituation): FareRewardPreview {
  const { fare, powers } = now;
  const { stats } = powers;
  const perfectDrive = isFarePerfectDrive(fare);
  const ratings = computeRatings({
    routeLength: fare.routeLength,
    parTime: fare.parTime,
    actualTime: fare.elapsed,
    stylePoints: fare.stylePoints,
    safetyPenaltySum: fare.safetyPenalties,
    safetyPenaltyStatMult: stats.get('safety.penaltyMult'),
    passenger: fare.passenger,
    safetyLoss: powers.curseBite('daredevil_license'),
    extraStyleWeight: powers.has('daredevil_license') ? 0.3 : 0,
    qualityBonus: perfectDrive ? 0.08 * powers.getStacks('smooth_operator') : 0,
  });
  const nextDeliveryNum = now.deliveriesCompleted + 1 + (now.deliveryOrderOffset ?? 0);
  const midasTriple = powers.has('midas_meter') && nextDeliveryNum % 3 === 0;
  const rewards = computeDeliveryRewards({
    routeLength: fare.routeLength,
    tier: now.tier,
    ratings,
    passenger: fare.passenger,
    comboMult: now.deliveryComboMult,
    deliveryTimeStatMult: stats.get('timer.deliveryMult'),
    cashStatMult: stats.get('score.cashMult') * powers.dropoffFactor(now.sense, now.others),
    tipStatMult: stats.get('score.tipMult'),
    perfectDrive,
    celebrityChauffeurOwned: powers.has('celebrity_chauffeur'),
    midasTriple,
  });
  return { ratings, rewards, perfectDrive, midasTriple };
}

export function isFarePerfectDrive(fare: ActiveFare): boolean {
  return fare.accidents === 0;
}

/** The passenger gets off within the next seconds unless they arrive first. */
export function isFareRunningOut(fare: ActiveFare): boolean {
  return fare.patienceMax - fare.elapsed < BALANCE.patienceWarningSeconds;
}

export function getFarePatienceFraction(fare: ActiveFare): number {
  return Math.max(0, Math.min(1, 1 - fare.elapsed / Math.max(1, fare.patienceMax)));
}
