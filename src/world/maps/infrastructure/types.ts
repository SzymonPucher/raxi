import { FenceDef } from '../../mapData';

export interface SidewalkSides {
  /** Sidewalk width (m) on LEFT side looking from `from -> to` (0 = no sidewalk) */
  left: number;
  /** Sidewalk width (m) on RIGHT side looking from `from -> to` (0 = no sidewalk) */
  right: number;
}

export interface SectorInfrastructureDef {
  sectorId: string;
  /** Keyed by `${from}->${to}` matching RAW_EDGES / MIKOLOW_AUCHAN_NW_EDGES */
  sidewalkOverrides: Record<string, SidewalkSides>;
  /** Street View / OSM verified roadside barriers (guardrails, railings, bollards, noise/concrete barriers) */
  barriers: readonly FenceDef[];
}
