export const BALANCE = {
  // Shift & timer
  shiftStartTime: 90, // seconds
  shiftIntroSeconds: 3,
  shiftEndingSeconds: 2,
  breakExitCountdown: 1,
  /** After a pause: 3, 2, 1 */
  resumeCountdownSeconds: 2.1,
  minTimeForBreak: 5,
  deliveriesPerTier: 3,
  wreckCash: 1, // dollars for every car wrecked
  payOutTimeAbove: 180, // seconds on the clock; at a drop-off the rest turns into money
  payOutPerSecond: 1, // dollars
  lowTimeWarningSeconds: 10,

  // Timer & scoring formulas (§9)
  decayBase: 0.95, // time bonuses shrink to this share with every tier
  decayLateBase: 0.9, // and faster from the tier after this one on
  decayLateTier: 4,
  rideTimeMult: 1.04, // par time and ride bonuses, for the extra seconds the slower take-off costs at every stop
  powerTimeCap: 30, // seconds; one power gives no more between two drop-offs
  pickupBonusBase: 4,
  pickupBonusPerMeter: 0.02,
  deliveryBonusPerMeter: 0.025,
  deliveryBonusMinFactor: 0.4,
  deliveryBonusQualityFactor: 1.2,

  vParBase: 15, // m/s
  vParPerTier: 0.75,
  parTimeOffset: 5, // seconds

  baseFareFixed: 5,
  baseFarePerMeter: 0.02,
  gradeSTipMultiplier: 1.5,

  // Grade thresholds
  grades: {
    S: 0.9,
    A: 0.75,
    B: 0.55,
    C: 0.35,
  },

  // Delivery combo
  deliveryComboWindow: 8, // seconds
  deliveryComboStep: 0.25,
  deliveryComboMax: 2.0,
  deliveryComboMaxChained: 3.0, // Chain Reaction
  deliveryComboWindowChained: 15,

  // Pickup & drop-off (§8.3)
  pickupRadius: 6,
  dropoffRadius: 8,
  garageRadius: 7,
  stopSpeedThreshold: 3, // m/s
  stopHoldDuration: 0.4, // seconds
  flyingStopHoldDuration: 0.04, // with an Ejector Seat or a Tractor Beam nobody has to wait
  boardingDuration: 0.5, // seconds
  maxWaitingPassengers: 9,
  minWaitingPassengers: 6,
  passengerSpawnRadiusMin: 70,
  passengerSpawnRadiusMax: 300,
  passengerExpireSeconds: 60,
  passengerShortDist: 500,
  passengerMediumDist: 1200,
  patienceMultiplier: 2.5,
  abandonCashPenalty: 15,
  /** A passenger who is about to get off says so this long before */
  patienceWarningSeconds: 20,

  // Grandma special multipliers (§8.2a)
  grandmaParMult: 1.05,
  grandmaPatienceMult: 1.1,
  grandmaPickupBonusMult: 1.05,
  grandmaPerfectTimeMult: 1.05,
  grandmaPerfectTipMult: 2.0,
  strictAccidentMultSlope: 1.5, // 1 + 1.5 * strictness => 2.5 for Grandma

  // Style points (§9.4)
  styleTargetPerMeter: 0.4,
  styleComboWindow: 2.0,
  styleComboStep: 0.1,
  styleComboMax: 3.0,
  discoComboWindowMult: 3, // Disco Ball: combos last this much longer
  discoComboMax: 5.0,
  styleDriftPerSec: 12,
  styleDriftMinSlipDeg: 15,
  styleDriftMinSpeed: 10,
  styleAirPerSec: 25,
  styleAirMinDuration: 0.3,
  styleCleanLandingBonus: 20,
  styleNearMissPoints: 15,
  styleNearMissRatingBonus: 0.05, // +5% style rating per near miss
  styleNearMissRadius: 1.2, // extra clearance beyond bounding boxes
  styleNearMissRelSpeed: 15,
  styleSpeedMinKmh: 100, // km/h threshold for speed-based style rating
  styleSpeedBasePctPer5s: 1, // +1% per 5s at 100 km/h
  styleSpeedSlopePerKmh: 0.25, // +0.25% per 5s per km/h above 100
  styleSpeedIntervalSec: 5,
  styleTipPerExtra: 0.15, // cash per full rating of style beyond 100%
  styleTipMax: 0.75,
  cornerMinKmh: 120, // a bend at this speed or more is an event of its own
  cornerMinAccel: 12, // m/s² sideways; the tires hold about 19
  cornerMinSeconds: 0.6,
  cornerStyleRating: 0.08,
  styleTwoWheelsPoints: 40,
  styleBigJumpPoints: 50,
  styleSpin360Points: 80,
  styleOncomingPerSec: 4,
  styleBreakPropPoints: 3,
  styleBlinkerTurnBonus: 5,

  // Safety penalties (§9.5)
  safetyTrafficHitBase: 0.05,
  safetyTrafficHitMax: 0.25,
  safetyWallHitMin: 0.03,
  safetyWallHitMax: 0.2,
  safetyPedestrianHit: 0.5,
  safetyPedScare: 0.1,
  safetyHardLanding: 0.05,
  safetyHardLandingDropMeters: 2.0,
  safetyFlipReset: 0.4,
  safetyResidentialSpeedingPerSec: 0.02,
  safetyResidentialSpeedLimitMult: 1.6,

  // Traffic rules (§9.5)
  ruleRedLight: 0.35,
  ruleNoBlinker: 0.2,
  ruleBlinkerLeadTime: 0.8,
  ruleBlinkerAutoCancelTime: 6.0,
  ruleOncomingBase: 0.15,
  ruleOncomingPerSec: 0.05,
  ruleOncomingGrace: 1.0,
  ruleSpeedingPerSec: 0.05,
  ruleSpeedingMult: 1.15,
  ruleSpeedingGrace: 1.0,

  // Collisions, by how many m/s they change the speed of the taxi
  crashMinJolt: 1.5, // anything gentler is only a scratch
  crashMaxJolt: 12, // costs the most
  scrapeSeconds: 1, // sliding along a wall for this long costs as much as the gentlest crash

  // Car condition & damage (§8.6)
  carConditionMax: 100,
  carPerfThreshold: 50,
  carMinPerfMult: 0.55,
  carSmokeLightThreshold: 60,
  carSmokeDarkThreshold: 30,
  damagePedestrianHit: 3,
  damageTrafficMin: 0.5,
  damageTrafficMax: 3.75,
  damageWallMin: 0.5,
  damageWallMax: 3.75,
  damageHardLanding: 0.75,
  damageFlipReset: 2.5,

  // Pedestrians (§7.2)
  pedMaxCount: 30,
  pedBaseSparseCount: 5,
  pedHotspotRadius: 85,
  pedSpawnRadius: 140,
  pedDespawnRadius: 170,
  pedestrianMass: 75,
  pedRespawnDelay: 20.0,
  pedDiveDetectRadius: 4.2,
  pedDiveSpeed: 1.9,
  pedDiveDuration: 0.55,
  pedScareRadius: 1.0,
  pedYieldSpeedKmh: 5,
  pedStopRadius: 3.4,
  oneWheelSpawnIntervalSec: 30,
  oneWheelTimeBonus: 10,
  oneWheelDespawnRadius: 220,
  oneWheelLifetimeSec: 90,

  // Traffic (§7.1)
  trafficBaseCount: 34,
  trafficMaxCount: 60,
  trafficSpawnMin: 110,
  trafficSpawnMax: 240,
  trafficDespawnDist: 300,
  trafficSpawnLeadSeconds: 2.5, // new traffic is at least this far ahead of a fast taxi, so it never pops up in front of it
  trafficKnockedDespawnTime: 10,
  trafficStuckTimeout: 14,
  trafficLightGreenDuration: 12,
  trafficLightYellowDuration: 2.5,

  // Difficulty & events (§9.6)
  tierTrafficScale: 0.1,
  eventStartTier: 3,
  eventDuration: 60,
  eventCooldown: 45,
  rushHourTrafficMult: 2.0,
  rainGripMult: 0.85,
  rainStyleMult: 1.3,

  // Draft (§10.2)
  draftBaseChoices: 3,
  draftBaseRerolls: 1,
  draftEarlyRides: [1, 3, 5, 7, 9], // then after every third ride
  draftLaterEvery: 3,
  draftSkipTimeBonus: 10,
  draftRarityBase: {
    common: 60,
    uncommon: 28,
    rare: 10,
    legendary: 2,
  },
  draftTierRarityShift: 3, // +3% from common toward higher rarities per tier
  draftOwnedBuildMax: 3, // every card owned of a build adds 1 to the weight of its others, up to this many
  draftLegendaryFrom: 4, // cards of the main build that make its legendary more likely
  draftLegendaryMult: 4,
  draftCurseMinTier: 2,
  draftCurseChance: 0.45,

  // Shop (§8.7)
  shopPowerOffersCount: 3,
  shopBasePrices: {
    common: 80,
    uncommon: 150,
    rare: 300,
    legendary: 550,
    cursed: 350,
  },
  shopPurchaseGrowth: 1.25, // every power bought makes the next one dearer
  shopPriceVariance: 0.15,
  shopPriceTierSlope: 0.05,
  shopBlackMarketChance: 0.4,
  shopBlackMarketPriceMult: 1.25,
  shopRepairCostPerPct: 1.0,
  shopCleanseBasePrice: 200,
  shopCleanseTierStep: 50,
  shopRerollBasePrice: 40,
  shopRerollIncrement: 40,

  // Reset car
  resetHoldTime: 1.0,
  resetTimePenalty: 3.0,
  autoFlipTimeout: 2.0,
};

export type BalanceConfig = typeof BALANCE;
