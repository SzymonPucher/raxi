import { FenceDef } from '../../mapData';
import { MIKOLOW_CENTER_INFRASTRUCTURE } from './center';
import { MIKOLOW_EAST_INFRASTRUCTURE } from './east';
import { MIKOLOW_NORTH_INFRASTRUCTURE } from './north';
import { MIKOLOW_NW_AUCHAN_INFRASTRUCTURE } from './nwAuchan';
import { MIKOLOW_SOUTH_INFRASTRUCTURE } from './south';
import { SectorInfrastructureDef, SidewalkSides } from './types';
import { MIKOLOW_WEST_INFRASTRUCTURE } from './west';

export type { SectorInfrastructureDef, SidewalkSides } from './types';

export const MIKOLOW_INFRASTRUCTURE_SECTORS: readonly SectorInfrastructureDef[] = [
  MIKOLOW_CENTER_INFRASTRUCTURE,
  MIKOLOW_NORTH_INFRASTRUCTURE,
  MIKOLOW_EAST_INFRASTRUCTURE,
  MIKOLOW_SOUTH_INFRASTRUCTURE,
  MIKOLOW_WEST_INFRASTRUCTURE,
  MIKOLOW_NW_AUCHAN_INFRASTRUCTURE,
];

export const MIKOLOW_SIDEWALK_OVERRIDES: Record<string, SidewalkSides> = Object.assign(
  {},
  ...MIKOLOW_INFRASTRUCTURE_SECTORS.map((sector) => sector.sidewalkOverrides)
);

export const MIKOLOW_ROAD_BARRIERS: readonly FenceDef[] = MIKOLOW_INFRASTRUCTURE_SECTORS.flatMap(
  (sector) => sector.barriers
);
