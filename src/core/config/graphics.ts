export type QualityPresetName = 'low' | 'medium' | 'high';

/** Where the sun stands as seen from the middle of its shadow map, in metres to the east, up and to the south. */
export const SUN_OFFSET = [110, 185, 80] as const;

export interface GraphicsPreset {
  name: QualityPresetName;
  label: string;
  shadows: boolean;
  shadowMapSize: number;
  shadowRange: number;
  resolutionScale: number;
  antialias: boolean;
  fogNear: number;
  fogFar: number;
  drawDistance: number;
  maxParticles: number;
  vignette: boolean;
}

/**
 * Share of the draw distance that is left at a speed in m/s. The fog moves in by the same share, so nothing
 * pops up. From 90 to 130 km/h it sinks to 78%, which makes up for the wider view and leaves some spare time.
 */
export function reachAtSpeed(speed: number): number {
  const share = Math.min(1, Math.max(0, (speed - 25) / 11));
  return 1 - 0.22 * share;
}

export const GRAPHICS_PRESETS: Record<QualityPresetName, GraphicsPreset> = {
  low: {
    name: 'low',
    label: 'Low',
    shadows: false,
    shadowMapSize: 512,
    shadowRange: 80,
    resolutionScale: 0.75,
    antialias: false,
    fogNear: 140,
    fogFar: 420,
    drawDistance: 460,
    maxParticles: 120,
    vignette: false,
  },
  medium: {
    name: 'medium',
    label: 'Medium',
    shadows: true,
    shadowMapSize: 1024,
    shadowRange: 120,
    resolutionScale: 1.0,
    antialias: true,
    fogNear: 180,
    fogFar: 560,
    drawDistance: 620,
    maxParticles: 240,
    vignette: false,
  },
  high: {
    name: 'high',
    label: 'High',
    shadows: true,
    shadowMapSize: 2048,
    shadowRange: 150,
    resolutionScale: 1.0,
    antialias: true,
    fogNear: 220,
    fogFar: 680,
    drawDistance: 760,
    maxParticles: 400,
    vignette: true,
  },
};
