export const CG = {
  PLAYER: 1 << 0,
  TRAFFIC: 1 << 1,
  STATIC_WORLD: 1 << 2,
  PROPS_BREAKABLE: 1 << 3,
  PEDESTRIAN: 1 << 4,
  ZONE_SENSOR: 1 << 5,
  GROUND: 1 << 6,
  /** The outline of the taxi as felt by people who are hit; see TaxiShell */
  PLAYER_SHELL: 1 << 7,
  /** Only the taxi's wheels feel it, so its edges cannot stop a car */
  POCKET_RAMP: 1 << 8,
} as const;

export const ALL_GROUPS = 0xffff;

/**
 * Rapier encodes collision groups as (membership << 16) | filter.
 */
export function makeCollisionGroups(membership: number, filter: number): number {
  return ((membership & 0xffff) << 16) | (filter & 0xffff);
}

export const PLAYER_NORMAL_FILTER =
  CG.TRAFFIC | CG.STATIC_WORLD | CG.PROPS_BREAKABLE | CG.PEDESTRIAN | CG.ZONE_SENSOR | CG.GROUND;

export const PLAYER_GHOST_FILTER = CG.STATIC_WORLD | CG.ZONE_SENSOR | CG.GROUND;
/** Out of reach of traffic only: in the middle of a barrel roll or on giant wheels */
export const PLAYER_ABOVE_TRAFFIC_FILTER = PLAYER_NORMAL_FILTER & ~CG.TRAFFIC;

export const WORLD_WHEEL_RAY_FILTER = CG.STATIC_WORLD | CG.POCKET_RAMP;
export const CAMERA_RAY_FILTER = CG.STATIC_WORLD | CG.GROUND;
