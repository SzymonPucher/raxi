import { CustomBuildingStyle } from '../mapData';

export type ProfileRoof = 'gable' | 'hipped' | 'flat';

/**
 * Per-street building look, written from manual observation of Google Maps satellite
 * and Street View (reference only: no imagery, traced footprints or sampled pixels).
 *
 * Every filler building whose nearest named street is listed here is restyled
 * deterministically: facade/roof colours are picked from the palettes (repeat an
 * entry to weight it), roof shape from `roofs`, and wall height from storeys.
 * Positions and footprints stay as they are.
 */
export interface StreetBuildingProfile {
  /** Exact road edge name in mikolowData, e.g. "ul. Strzechy". */
  street: string;
  /** What was seen on the reference, kept short. */
  observed: string;
  /** Detached houses (`domek`). */
  house?: {
    storeys: [number, number];
    roofs: Array<[ProfileRoof, number]>;
    roofPalette: number[];
    facadePalette: number[];
  };
  /** Apartment blocks (`blok`). */
  blok?: {
    storeys: [number, number];
    facadePalette: number[];
  };
  /** Old-town tenements (`kamienica`). */
  tenement?: {
    storeys: [number, number];
    roofPalette: number[];
    facadePalette: number[];
  };
  /** Shops, halls and workshops (`retail` / `industrial`). */
  commercial?: {
    roofPalette: number[];
    facadePalette?: number[];
  };
  /** Optional restyle of every filler building on the street, e.g. domek → blok. */
  forceStyle?: Partial<Record<CustomBuildingStyle, CustomBuildingStyle>>;
}

// Shared Mikołów palettes seen across the town
const ROOF_CHARCOAL = 0x3c3f44;
const ROOF_GRAPHITE = 0x52565c;
const ROOF_CLARET = 0x7a2a2c;
const ROOF_BRICK_RED = 0x9a3a2a;
const ROOF_TERRACOTTA = 0xb8582f;
const ROOF_BROWN = 0x5a3b2e;
const ROOF_LIGHT_GREY = 0x8b9096;
const ROOF_GREEN = 0x3f6b55;

const PLASTER_WHITE = 0xece8df;
const PLASTER_CREAM = 0xe8dcc2;
const PLASTER_BEIGE = 0xd9c8a8;
const PLASTER_SAND = 0xcfb994;
const PLASTER_GREY = 0xc9c7c2;
const PLASTER_PEACH = 0xe3c6a6;
const PLASTER_YELLOW = 0xe6d494;

export const MIKOLOW_STREET_PROFILES: readonly StreetBuildingProfile[] = [
  {
    street: 'ul. Strzechy',
    observed:
      'Detached 2-storey houses on ~12 m plots, mostly four-slope hipped roofs; charcoal and claret tiles dominate, a few terracotta and light-grey. Plain white/cream/grey plaster. Red-roofed workshop hall at the Bluszcza end.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 3], ['flat', 1]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_LIGHT_GREY],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE, PLASTER_WHITE],
    },
    commercial: { roofPalette: [ROOF_CLARET, ROOF_LIGHT_GREY, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Długa',
    observed:
      'Long residential street of detached houses: hipped and gabled roofs in equal measure, claret/red and charcoal tiles with occasional terracotta and green; light plaster facades.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 4], ['flat', 1]],
      roofPalette: [ROOF_CLARET, ROOF_BRICK_RED, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_TERRACOTTA, ROOF_GREEN],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_BEIGE, PLASTER_GREY, PLASTER_PEACH],
    },
  },
  {
    street: 'ul. Jodłowa',
    observed:
      'Detached houses with steep gabled roofs, mostly dark grey with some red; a couple of larger 2-storey villas with white plaster.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 6], ['hipped', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED, ROOF_CHARCOAL],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE],
    },
  },
  {
    street: 'ul. Brzoskwiniowa',
    observed:
      'Newer houses (2000s+) on a narrow lane: gabled roofs in graphite and red, a few flat-roof cubes, bright white and grey plaster.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 6], ['hipped', 2], ['flat', 2]],
      roofPalette: [ROOF_GRAPHITE, ROOF_CHARCOAL, ROOF_BRICK_RED, ROOF_CLARET],
      facadePalette: [PLASTER_WHITE, PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM],
    },
  },
  {
    street: 'ul. Słoneczna',
    observed:
      'Detached 1-2 storey houses, gables slightly ahead of hipped roofs; charcoal, claret and some light-grey sheet roofs; white and cream plaster with a few pastel peach walls.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 5], ['hipped', 4], ['flat', 1]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CLARET, ROOF_BRICK_RED, ROOF_LIGHT_GREY, ROOF_GRAPHITE],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_PEACH, PLASTER_GREY],
    },
  },
  {
    street: 'ul. Wschodnia',
    observed:
      'Quiet lane of square detached houses with hipped roofs, mostly dark grey tiles, a couple of terracotta and one teal metal roof; white/beige plaster.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_TERRACOTTA, ROOF_GREEN, ROOF_CLARET],
      facadePalette: [PLASTER_WHITE, PLASTER_BEIGE, PLASTER_CREAM, PLASTER_GREY],
    },
  },
  {
    street: 'ul. Kolonia Wojewódzka',
    observed:
      'Dense pre-war workers colony: closely spaced gabled houses, many brick-red and terracotta tiled roofs mixed with charcoal; sandy and beige plaster, some exposed brick tones.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 8], ['hipped', 2]],
      roofPalette: [ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_CLARET, ROOF_CHARCOAL, ROOF_BROWN],
      facadePalette: [PLASTER_SAND, PLASTER_BEIGE, PLASTER_CREAM, PLASTER_PEACH, PLASTER_GREY],
    },
  },
  {
    street: 'ul. Wiśniowa',
    observed:
      'Detached houses in leafy gardens, hipped and gabled roofs in dark grey and claret, occasional light-grey; white and light grey plaster.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_LIGHT_GREY],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM],
    },
  },
  {
    street: 'ul. Marii Skłodowskiej-Curie',
    observed:
      'Larger plots with gabled and hipped houses, grey and brick-red tiles, light plaster; open meadow on the west side.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 6], ['hipped', 4]],
      roofPalette: [ROOF_GRAPHITE, ROOF_CHARCOAL, ROOF_BRICK_RED, ROOF_CLARET],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_BEIGE],
    },
  },
  {
    street: 'ul. Rafała Wojaczka',
    observed:
      'Rows of semi-detached and terraced houses with continuous gabled roofs in brick red and terracotta; cream and sand plaster.',
    house: {
      storeys: [2, 2],
      roofs: [['gable', 9], ['hipped', 1]],
      roofPalette: [ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_BRICK_RED, ROOF_CLARET],
      facadePalette: [PLASTER_CREAM, PLASTER_SAND, PLASTER_BEIGE, PLASTER_WHITE],
    },
  },
  {
    street: 'ul. Orzechowa',
    observed:
      'Short street of detached houses with mostly hipped grey roofs and a few red ones; white plaster.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_GRAPHITE, ROOF_CHARCOAL, ROOF_LIGHT_GREY, ROOF_CLARET],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM],
    },
  },
];

export const STREET_PROFILE_COLORS = {
  ROOF_CHARCOAL,
  ROOF_GRAPHITE,
  ROOF_CLARET,
  ROOF_BRICK_RED,
  ROOF_TERRACOTTA,
  ROOF_BROWN,
  ROOF_LIGHT_GREY,
  ROOF_GREEN,
  PLASTER_WHITE,
  PLASTER_CREAM,
  PLASTER_BEIGE,
  PLASTER_SAND,
  PLASTER_GREY,
  PLASTER_PEACH,
  PLASTER_YELLOW,
};
