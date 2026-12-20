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
      'Re-checked at close satellite zoom: long street of detached houses, four-slope hipped roofs clearly ahead of gables; claret/maroon and charcoal tiles lead, some brick red, one terracotta and an odd green roof; light plaster facades.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 3], ['flat', 1]],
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
      'Re-checked at close satellite zoom: the south-west side is a long terrace of narrow attached 2-storey houses under gabled roofs in mixed claret, brown and charcoal; the north-east side has detached houses with hipped grey or claret roofs. No flat-roof cubes. Plaster in cream, beige, a pale pink and a yellow unit.',
    house: {
      storeys: [2, 2],
      roofs: [['gable', 7], ['hipped', 3]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_BROWN, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED],
      facadePalette: [PLASTER_CREAM, PLASTER_BEIGE, PLASTER_WHITE, PLASTER_PEACH, PLASTER_YELLOW, PLASTER_GREY],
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
      'Re-checked at close satellite zoom: terraced rows (nos. 1-3 and 4-13) under continuous gabled roofs with dormers, mostly claret/maroon and red-brown tiles; a few detached houses with dark grey hipped or gabled roofs between them. Cream and sand plaster.',
    house: {
      storeys: [2, 2],
      roofs: [['gable', 8], ['hipped', 2]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_CHARCOAL, ROOF_GRAPHITE],
      facadePalette: [PLASTER_CREAM, PLASTER_SAND, PLASTER_BEIGE, PLASTER_WHITE],
    },
  },
  {
    street: 'ul. Orzechowa',
    observed:
      'Re-checked at close satellite zoom: short street of detached houses, mostly hipped roofs in dark grey and graphite, with a few claret and one orange terracotta roof; white and light grey plaster.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_GRAPHITE, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_LIGHT_GREY, ROOF_CLARET, ROOF_TERRACOTTA],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM],
    },
  },
  {
    street: 'ul. Mikołowska',
    observed:
      'Long through-route with mixed stock: terraced 2-storey townhouses with brown/claret gabled roofs and dormers at the north end, 4-5 storey grey flat-roof blocks and dark grey workshop halls by Kolejowa, old-town tenements with terracotta and graphite roofs, then square 1970s houses with hipped grey and claret roofs in the south-west.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 4], ['flat', 1]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_BROWN, ROOF_BRICK_RED, ROOF_LIGHT_GREY],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 5], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE, PLASTER_BEIGE] },
    tenement: {
      storeys: [2, 3],
      roofPalette: [ROOF_TERRACOTTA, ROOF_BRICK_RED, ROOF_GRAPHITE, ROOF_CHARCOAL],
      facadePalette: [PLASTER_CREAM, PLASTER_PEACH, PLASTER_YELLOW, PLASTER_SAND],
    },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_BRICK_RED] },
  },
  {
    street: 'ul. Konstytucji 3 Maja',
    observed:
      'Runs past the town pool and park: detached houses with multi-slope hipped roofs in claret/maroon and dark grey, one bright red hipped villa, two new flat-roof dark grey houses; a flat-roof kindergarten; small blocks and tenements near Plac Synagogi at the east end.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 2], ['flat', 2]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_TERRACOTTA],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 5], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE] },
    tenement: {
      storeys: [2, 3],
      roofPalette: [ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_TERRACOTTA],
      facadePalette: [PLASTER_CREAM, PLASTER_PEACH, PLASTER_SAND],
    },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
  },
  {
    street: 'ul. Młyńska',
    observed:
      'West side packed with square detached houses under hipped (pyramid) roofs, mostly dark grey with claret, red and one terracotta; east side has 4-5 storey flat-roof blocks, a pond and open ground; blocks and shops at the Rynek end.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED, ROOF_TERRACOTTA],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 5], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE] },
    tenement: {
      storeys: [2, 3],
      roofPalette: [ROOF_GRAPHITE, ROOF_BRICK_RED],
      facadePalette: [PLASTER_CREAM, PLASTER_SAND],
    },
    commercial: { roofPalette: [ROOF_LIGHT_GREY, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Pułkownika Władysława Kiełbasy',
    observed:
      'Dense estate of square 2-storey detached houses with four-slope hipped roofs on small plots; dark grey and graphite dominate, a handful of claret/maroon and red roofs, one terracotta; grey and white plaster.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 8], ['gable', 2]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_TERRACOTTA],
      facadePalette: [PLASTER_GREY, PLASTER_WHITE, PLASTER_CREAM, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 4], facadePalette: [PLASTER_GREY, PLASTER_CREAM] },
  },
  {
    street: 'ul. Krakowska',
    observed:
      'Starts among old-town tenements (terracotta and graphite roofs), then passes the Słowackiego prefab estate (4-5 storey flat grey roofs) and a flat-roof school; further east, detached houses with hipped roofs in claret, dark grey and red, one blue.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 3], ['flat', 1]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_LIGHT_GREY],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 5], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE, PLASTER_BEIGE] },
    tenement: {
      storeys: [2, 3],
      roofPalette: [ROOF_TERRACOTTA, ROOF_BRICK_RED, ROOF_GRAPHITE, ROOF_CHARCOAL],
      facadePalette: [PLASTER_CREAM, PLASTER_PEACH, PLASTER_YELLOW, PLASTER_SAND],
    },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
  },
  {
    street: 'ul. Plebiscytowa',
    observed:
      'Semi-rural edge by the Beskidzka bypass: detached houses on larger plots with hipped and gabled roofs, dark grey first, then brick red, claret and an orange terracotta villa; allotment gardens; grey and rusty sheet-roof workshop halls near Poprzeczna.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 5], ['hipped', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_CLARET],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_BEIGE, PLASTER_GREY],
    },
    commercial: { roofPalette: [ROOF_LIGHT_GREY, ROOF_GRAPHITE, ROOF_BROWN] },
  },
  {
    street: 'ul. Podleska',
    observed:
      'West side lined with 4-storey prefab blocks (Musioła estate) under flat grey roofs; older detached houses further south with hipped and gabled grey, claret and red roofs; flat-roof shop pavilions and small workshops with grey sheet roofs at the north end.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 4], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE] },
    commercial: { roofPalette: [ROOF_LIGHT_GREY, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Krótka',
    observed:
      'Detached houses in gardens below the Beskidzka bypass, gabled (some with dormers) and hipped roofs in roughly equal numbers; dark grey dominates, with claret, brown, a couple of bright red and one terracotta roof.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 5], ['hipped', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BROWN, ROOF_BRICK_RED, ROOF_TERRACOTTA],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE],
    },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
  },
  {
    street: 'ul. Żwirki i Wigury',
    observed:
      'Mixed: small 4-storey blocks (Osiedle Filomatów) with low grey roofs, the long flat-roof secondary school, detached houses with hipped roofs mostly dark grey and a few claret/red, a 3-storey terracotta-roofed house, and a big ridged grey factory hall at the east end.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 4], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE] },
    tenement: {
      storeys: [2, 3],
      roofPalette: [ROOF_TERRACOTTA, ROOF_GRAPHITE],
      facadePalette: [PLASTER_CREAM, PLASTER_SAND],
    },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
  },
  {
    street: 'ul. Jana Kochanowskiego',
    observed:
      'Osiedle Jana Kochanowskiego: long 4-5 storey prefab slab blocks with flat grey roofs around a playground; only a few detached houses on the edge, with hipped grey or claret roofs.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM],
    },
    blok: { storeys: [4, 5], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE, PLASTER_PEACH] },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
  },
  {
    street: 'ul. Przyjaciół',
    observed:
      'Classic 1970s "kostka" houses: square 2-storey blocks with low pyramid hipped roofs, mostly blue-grey and dark grey sheet or tile, a few claret and one red; grey and white plaster.',
    house: {
      storeys: [2, 2],
      roofs: [['hipped', 8], ['gable', 2]],
      roofPalette: [ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_LIGHT_GREY, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: [PLASTER_GREY, PLASTER_WHITE, PLASTER_BEIGE, PLASTER_CREAM],
    },
  },
  {
    street: 'ul. Jana Bluszcza',
    observed:
      'North side: an older low terraced row under a long grey roof and detached houses with hipped grey and claret roofs; south side: 4-storey prefab blocks with flat roofs facing the Słowackiego estate.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM, PLASTER_BEIGE],
    },
    blok: { storeys: [4, 4], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE] },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
  },
  {
    street: 'ul. Stara Droga',
    observed:
      'Edge-of-town road: square hipped-roof houses in grey near Przyjaciół, then gabled and hipped houses with more claret and bright red roofs, one blue-grey, by the open fields to the west; a few small workshops.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 5], ['hipped', 5]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_LIGHT_GREY],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE],
    },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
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
