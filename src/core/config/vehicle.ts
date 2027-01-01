/**
 * What pushes the taxi harder than its engine alone. Only one counts at a time: `surge` is the short push that
 * Flint Tires, the Windsock and Time Gates give.
 */
export type Boost = 'surge' | 'nitro' | 'rocket';

/**
 * What a boost adds, as shares of the top speed and engine force of the taxi without any powers. Other bonuses do
 * not multiply it, so a boost is worth the same on every taxi.
 */
export interface BoostStrength {
  topSpeed: number;
  force: number;
}

export interface VehicleConfig {
  name: string;
  // Chassis dimensions (m)
  chassisWidth: number;
  chassisHeight: number;
  chassisLength: number;
  inertiaLength: number; // length the turning inertia is computed from, so handling is independent of the body
  mass: number;
  comOffsetY: number;
  linearDamping: number;
  angularDamping: number;

  // Wheels & suspension
  wheelRadius: number;
  wheelWidth: number;
  wheelBaseHalfZ: number;
  trackHalfX: number;
  wheelMountY: number;
  suspensionRestLength: number;
  suspensionStiffness: number;
  suspensionDamping: number;
  maxSuspensionForce: number;

  // Longitudinal
  topSpeed: number; // m/s
  speedLimit: number; // m/s, never exceeded by the top speed, however many bonuses add up
  reverseTopSpeed: number; // m/s
  engineForce: number; // N, when pulling away
  engineFade: number; // share of the top speed's pull that is lost on the way there, before the power below
  engineFadePower: number; // the smaller, the longer the engine pulls evenly before it gives in
  easyStartForce: number; // N on top of the engine at a standstill, where there is no friction yet
  easyStartSpeed: number; // m/s at which friction has used all of that up
  reverseForce: number; // N, when pulling away backwards
  slideForce: number; // N, keeps the car going while it slides sideways in Drift Mode
  brakeForce: number; // N
  coastDrag: number;
  offRoadMult: number; // share of top speed and engine force that is left with all wheels off the paved ground
  driveType: 'AWD' | 'RWD';

  // Lateral & steering
  baseGrip: number; // 0..1 lateral velocity cancel factor
  maxGrip: number; // no more than this, however many tires are fitted
  handbrakeRearGrip: number; // 0..1 rear grip scale in drift mode
  maxSteerDegLow: number; // at 0 km/h
  maxSteerDegHigh: number; // at steerFadeSpeed; even less the faster it goes beyond that
  steerFadeSpeed: number; // m/s
  steerSpeed: number; // rad/s smoothing

  // Drift mode (Space) tuning
  driftMaxSteerDegLow: number;
  driftMaxSteerDegHigh: number;
  driftTargetSlipDeg: number;
  driftCarveAssist: number;
  driftRollLevelingStrength: number;
  driftExitBoostMult: number;
  driftExitBoostDuration: number;

  // Normal turning suspension roll tuning (visible suspension without 2-wheeling)
  normalRollLeverArm: number; // m below COM for lateral force in normal turns
  normalMaxRollDeg: number; // soft roll ceiling to keep all 4 wheels planted

  // Arcade assists
  downforceCoeff: number;
  downforceMaxSpeed: number; // m/s from which it no longer grows, or it would press the body onto the road
  antiRollStrength: number;
  selfRightingAngleDeg: number;
  selfRightingTorque: number;
  airGravityMult: number;
  airThrust: number; // share of the engine's pull that is left in the air
  airPitchTorque: number;
  airYawTorque: number;
  driftYawAssist: number;
  driftThrottleBoost: number;
  maxCollisionAngVel: number;

  // Boost
  boosts: Record<Boost, BoostStrength>;
}

export const YELLOW_CLASSIC_CONFIG: VehicleConfig = {
  name: 'Yellow Classic',
  chassisWidth: 1.9,
  chassisHeight: 1.15,
  chassisLength: 4.87,
  inertiaLength: 4.4,
  mass: 1200,
  comOffsetY: -0.4,
  linearDamping: 0.08,
  angularDamping: 2.2,

  wheelRadius: 0.36,
  wheelWidth: 0.26,
  wheelBaseHalfZ: 1.42,
  trackHalfX: 0.86,
  wheelMountY: -0.12,
  suspensionRestLength: 0.36,
  suspensionStiffness: 16500,
  suspensionDamping: 2700,
  maxSuspensionForce: 28000,

  topSpeed: 210 / 3.6,
  speedLimit: 600 / 3.6,
  reverseTopSpeed: 12,
  // 50 to 100 km/h in under 3 s and to 200 km/h in another 10 s
  engineForce: 8400,
  engineFade: 0.85,
  engineFadePower: 0.1,
  // 0 to 50 km/h in 1.5 s; without it that takes 2.2 s
  easyStartForce: 6400,
  easyStartSpeed: 50 / 3.6,
  reverseForce: 9600,
  slideForce: 3400,
  brakeForce: 21000,
  coastDrag: 0.14,
  offRoadMult: 0.5,
  driveType: 'AWD',

  baseGrip: 0.85,
  maxGrip: 1.3,
  handbrakeRearGrip: 0.35,
  maxSteerDegLow: 33,
  maxSteerDegHigh: 7.5,
  steerFadeSpeed: 45,
  steerSpeed: 8.5,

  driftMaxSteerDegLow: 26,
  driftMaxSteerDegHigh: 10,
  driftTargetSlipDeg: 32,
  driftCarveAssist: 1.15,
  driftRollLevelingStrength: 32000,
  driftExitBoostMult: 1.24,
  driftExitBoostDuration: 0.5,

  normalRollLeverArm: 0.52,
  normalMaxRollDeg: 7.5,

  downforceCoeff: 3.6,
  downforceMaxSpeed: 45,
  antiRollStrength: 2400,
  selfRightingAngleDeg: 24,
  selfRightingTorque: 7500,
  airGravityMult: 1.6,
  airThrust: 0.5,
  airPitchTorque: 1200,
  airYawTorque: 1400,
  driftYawAssist: 3.6,
  driftThrottleBoost: 1.22,
  maxCollisionAngVel: 2.8,

  boosts: {
    surge: { topSpeed: 0.15, force: 0.4 },
    nitro: { topSpeed: 0.3, force: 2 },
    rocket: { topSpeed: 190 / 210, force: 4 },
  },
};
