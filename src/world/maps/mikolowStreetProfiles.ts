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

// Building blocks shared by several profiles below
const FACADE_LIGHT = [PLASTER_WHITE, PLASTER_CREAM, PLASTER_GREY, PLASTER_BEIGE];
const BLOK_PREFAB: StreetBuildingProfile['blok'] = {
  storeys: [4, 5],
  facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE, PLASTER_BEIGE],
};
const BLOK_SMALL: StreetBuildingProfile['blok'] = {
  storeys: [3, 4],
  facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE],
};
const TENEMENT_OLD_TOWN: StreetBuildingProfile['tenement'] = {
  storeys: [2, 3],
  roofPalette: [ROOF_TERRACOTTA, ROOF_BRICK_RED, ROOF_GRAPHITE, ROOF_CHARCOAL],
  facadePalette: [PLASTER_CREAM, PLASTER_PEACH, PLASTER_YELLOW, PLASTER_SAND],
};
const SHEDS_GREY: StreetBuildingProfile['commercial'] = { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY] };
const SHEDS_MIXED: StreetBuildingProfile['commercial'] = {
  roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_LIGHT_GREY, ROOF_CLARET, ROOF_BROWN],
};
/** Square 1970s "kostka" houses with low pyramid roofs, mostly dark grey. */
const HOUSE_KOSTKA: StreetBuildingProfile['house'] = {
  storeys: [2, 2],
  roofs: [['hipped', 8], ['gable', 2]],
  roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED],
  facadePalette: [PLASTER_GREY, PLASTER_WHITE, PLASTER_BEIGE, PLASTER_CREAM],
};
/** Detached houses in large gardens, hipped and gabled, grey with plenty of red. */
const HOUSE_GARDEN_MIX: StreetBuildingProfile['house'] = {
  storeys: [1, 2],
  roofs: [['hipped', 5], ['gable', 5]],
  roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_CLARET],
  facadePalette: FACADE_LIGHT,
};
/** Mixed detached houses on the Krokusów / Bratków hillside: lots of red and orange. */
const HOUSE_RED_HILLSIDE: StreetBuildingProfile['house'] = {
  storeys: [1, 2],
  roofs: [['hipped', 5], ['gable', 5]],
  roofPalette: [ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_CLARET, ROOF_CLARET, ROOF_TERRACOTTA, ROOF_TERRACOTTA, ROOF_CHARCOAL, ROOF_CHARCOAL],
  facadePalette: FACADE_LIGHT,
};
/** Rows of semi-detached houses under long gabled roofs (Gwarków, Bolesława Śmiałego). */
const HOUSE_GABLED_ROWS: StreetBuildingProfile['house'] = {
  storeys: [2, 2],
  roofs: [['gable', 8], ['hipped', 2]],
  roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BROWN],
  facadePalette: [PLASTER_CREAM, PLASTER_WHITE, PLASTER_BEIGE, PLASTER_GREY],
};
/** The few houses left in industrial areas: gabled, red and claret. */
const HOUSE_INDUSTRIAL_EDGE: StreetBuildingProfile['house'] = {
  storeys: [1, 2],
  roofs: [['gable', 6], ['hipped', 4]],
  roofPalette: [ROOF_BRICK_RED, ROOF_CLARET, ROOF_CLARET, ROOF_CHARCOAL, ROOF_BROWN],
  facadePalette: FACADE_LIGHT,
};
/** Older 2-storey houses around the old town, grey and claret. */
const HOUSE_OLD_TOWN: StreetBuildingProfile['house'] = {
  storeys: [2, 2],
  roofs: [['gable', 5], ['hipped', 5]],
  roofPalette: [ROOF_GRAPHITE, ROOF_CHARCOAL, ROOF_CLARET, ROOF_BRICK_RED, ROOF_TERRACOTTA],
  facadePalette: [PLASTER_CREAM, PLASTER_BEIGE, PLASTER_SAND, PLASTER_GREY, PLASTER_PEACH],
};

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
  // ---- Second pass (Dec 2026): every remaining street with filler houses ----
  {
    street: 'ul. Stroma',
    observed:
      'Detached houses in big gardens, hipped roofs slightly ahead of gables; dark grey majority with several brick red, orange terracotta and claret roofs.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_TERRACOTTA, ROOF_CLARET],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Kwietna',
    observed: 'Detached houses, gabled and hipped in equal numbers; dark grey with claret, a pinkish red and terracotta roofs.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_TERRACOTTA],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Ludwika Musioła',
    observed: 'Few houses: dark grey hipped roofs and a round flat-roof commercial building at the Stroma corner; prefab blocks at the Podleska end.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET],
      facadePalette: FACADE_LIGHT,
    },
    blok: BLOK_PREFAB,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Rybnicka',
    observed:
      'Industrial west edge: large grey-roofed factory halls and a red-roofed warehouse; the houses between are gabled or hipped in brick red, claret and dark grey with one terracotta.',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_LIGHT_GREY, ROOF_BRICK_RED, ROOF_CLARET] },
  },
  {
    street: 'ul. Krzywa',
    observed: 'Workshops in claret and grey gabled sheds, plus houses with red and terracotta roofs.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 6], ['hipped', 4]],
      roofPalette: [ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_CLARET, ROOF_CHARCOAL],
      facadePalette: FACADE_LIGHT,
    },
    commercial: { roofPalette: [ROOF_CLARET, ROOF_GRAPHITE, ROOF_LIGHT_GREY] },
  },
  {
    street: 'ul. Fabryczna',
    observed: 'Short stretch by the factories: a couple of houses with red and dark grey roofs.',
    house: HOUSE_INDUSTRIAL_EDGE,
  },
  {
    street: 'ul. Rotmistrza Witolda Pileckiego',
    observed:
      'Square 2-storey "kostka" houses with low hipped roofs, mostly dark grey and graphite with a few red and claret; small 3-4 storey blocks at the east end.',
    house: HOUSE_KOSTKA,
    blok: BLOK_SMALL,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Nowa',
    observed: 'Kostka houses like Pileckiego but with more red and claret roofs; small blocks near Cmentarna.',
    house: {
      storeys: [2, 2],
      roofs: [['hipped', 7], ['gable', 2], ['flat', 1]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_CLARET],
      facadePalette: [PLASTER_GREY, PLASTER_WHITE, PLASTER_BEIGE, PLASTER_CREAM],
    },
    blok: BLOK_SMALL,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Cmentarna',
    observed: 'Small 3-4 storey blocks with low grey roofs and a few hipped houses along the cemetery; sheds and garages behind.',
    house: HOUSE_KOSTKA,
    blok: BLOK_SMALL,
  },
  {
    street: 'ul. Ludwika Waryńskiego',
    observed:
      'Detached houses, hipped slightly ahead of gabled, in dark grey, graphite and claret with some red; red-roofed church; brown-roofed townhouse terraces at the south end.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_BROWN],
      facadePalette: FACADE_LIGHT,
    },
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Jana Koja',
    observed: 'Workshops with red and dark grey roofs by the railway, plus a few houses in claret and grey.',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: { roofPalette: [ROOF_BRICK_RED, ROOF_CLARET, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Skrajna',
    observed: 'Lane of detached houses, hipped and gabled, dark grey with claret and brown.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BROWN],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Poprzeczna',
    observed:
      'West end like Plebiscytowa (dark grey, red, terracotta and claret; hipped and gabled); east end is open ground with workshops under rusty and grey sheet roofs.',
    house: HOUSE_GARDEN_MIX,
    commercial: { roofPalette: [ROOF_LIGHT_GREY, ROOF_GRAPHITE, ROOF_BROWN] },
  },
  {
    street: 'ul. Katowicka',
    observed:
      'North end: detached houses below Beskidzka in dark grey, claret, bright red and brown. Middle: hospital and school with flat grey roofs. South: townhouse terraces with brown roofs.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 5], ['hipped', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CLARET, ROOF_BRICK_RED, ROOF_BROWN],
      facadePalette: FACADE_LIGHT,
    },
    blok: BLOK_PREFAB,
    tenement: { storeys: [2, 3], roofPalette: [ROOF_BROWN, ROOF_CLARET, ROOF_TERRACOTTA], facadePalette: [PLASTER_CREAM, PLASTER_BEIGE] },
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Beskidzka',
    observed: 'Bypass road; the few houses beside it match Krótka and Plebiscytowa, with grey and red workshop sheds.',
    house: HOUSE_GARDEN_MIX,
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_BRICK_RED] },
  },
  {
    street: 'ul. Osiedle Grunwaldzkie',
    observed: 'Entirely 4-5 storey prefab slab blocks with flat grey roofs; no detached houses, so filler houses become blocks.',
    blok: { storeys: [4, 5], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE, PLASTER_PEACH] },
    forceStyle: { domek: 'blok' },
  },
  {
    street: 'ul. Juliusza Słowackiego',
    observed: 'Long 4-5 storey prefab blocks with flat grey roofs; filler houses become blocks.',
    blok: BLOK_PREFAB,
    forceStyle: { domek: 'blok' },
  },
  {
    street: 'ul. Skotnica',
    observed: 'Older 2-3 storey houses and small tenements with grey and red roofs, a few shops and a red-roofed bank.',
    house: HOUSE_OLD_TOWN,
    blok: BLOK_SMALL,
    tenement: TENEMENT_OLD_TOWN,
    commercial: { roofPalette: [ROOF_BRICK_RED, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Wyzwolenia',
    observed:
      'Industrial quarter: long grey and dark grey halls including sawtooth sheds, one rusty-red roof; a few 4-storey flat-roof blocks and scattered red/claret gabled houses.',
    house: HOUSE_INDUSTRIAL_EDGE,
    blok: { storeys: [4, 4], facadePalette: [PLASTER_GREY, PLASTER_CREAM] },
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_BROWN] },
  },
  {
    street: 'ul. Jasna',
    observed: 'Warehouses with white and light-grey roofs and dark grey halls; only a few houses (red and claret gables).',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: { roofPalette: [ROOF_LIGHT_GREY, ROOF_LIGHT_GREY, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Brzozowa',
    observed: 'Workshops and a long grey hall in the industrial quarter, a few houses with claret roofs.',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Józefa Rymera',
    observed: 'Edge of the industrial quarter: grey halls, a rusty-red factory roof and a few red-roofed houses.',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_BROWN] },
  },
  {
    street: 'ul. Władysława Stanisława Reymonta',
    observed:
      'Industrial estate: a large light-grey flat warehouse, dark grey halls, long claret/rusty-red workshop roofs and light grey sheds; houses only at the Rybnicka end.',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: { roofPalette: [ROOF_LIGHT_GREY, ROOF_LIGHT_GREY, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BROWN] },
  },
  {
    street: 'ul. Konstantego Damrota',
    observed:
      'Newer 2000s estate on the edge of town: long terraced rows under gabled roofs in claret/maroon and pink-red, plus detached houses with terracotta-orange multi-hipped roofs, dark grey and one green.',
    house: {
      storeys: [2, 2],
      roofs: [['gable', 6], ['hipped', 4]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_TERRACOTTA, ROOF_CHARCOAL, ROOF_GREEN],
      facadePalette: [PLASTER_CREAM, PLASTER_WHITE, PLASTER_BEIGE, PLASTER_PEACH],
    },
  },
  {
    street: 'ul. Waltera Krupy',
    observed: 'A few newer detached houses facing open fields, hipped terracotta and dark grey roofs.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_TERRACOTTA, ROOF_TERRACOTTA, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CLARET, ROOF_GREEN],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_BEIGE],
    },
  },
  {
    street: 'ul. Miła',
    observed:
      'Newer estate: rows of attached 2-storey houses under long dark grey gabled roofs, detached houses with dark grey hipped roofs, and a few red, terracotta, claret and one green.',
    house: {
      storeys: [2, 2],
      roofs: [['gable', 6], ['hipped', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_TERRACOTTA, ROOF_CLARET, ROOF_GREEN],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM, PLASTER_BEIGE],
    },
  },
  {
    street: 'ul. Cieszyńska',
    observed: 'Dual carriageway with workshops under light-grey flat roofs and a few dark grey or claret houses.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CLARET, ROOF_GRAPHITE],
      facadePalette: FACADE_LIGHT,
    },
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Pszczyńska',
    observed:
      'Filler houses along the south part: detached, mostly hipped, dark grey and graphite first, then claret, bright red and one terracotta; a pond and gardens to the west.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_TERRACOTTA],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM, PLASTER_BEIGE],
    },
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Osiedle Adama Mickiewicza',
    observed:
      '1950s socialist-realist estate: 3-storey blocks with steep orange-terracotta hipped roofs in cream and peach render (shown as tenements), plus two later blocks with grey roofs.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CLARET, ROOF_TERRACOTTA],
      facadePalette: FACADE_LIGHT,
    },
    tenement: {
      storeys: [3, 3],
      roofPalette: [ROOF_TERRACOTTA, ROOF_TERRACOTTA, ROOF_TERRACOTTA, ROOF_BRICK_RED, ROOF_GRAPHITE],
      facadePalette: [PLASTER_CREAM, PLASTER_PEACH, PLASTER_SAND, PLASTER_BEIGE],
    },
    forceStyle: { blok: 'kamienica' },
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Metalowców',
    observed: 'A few houses in dark grey and claret next to a builders yard and workshops with claret and grey roofs.',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: SHEDS_MIXED,
  },
  {
    street: 'ul. Michała Grażyńskiego',
    observed:
      'Rows of flat-roof garage blocks, sports pitches and an industrial yard with a claret hall; detached houses on the north side in claret, red, grey and one bright blue.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 5]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_BRICK_RED, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_LIGHT_GREY],
      facadePalette: FACADE_LIGHT,
    },
    commercial: SHEDS_MIXED,
  },
  {
    street: 'ul. Cypriana Kamila Norwida',
    observed:
      '4-storey prefab blocks with flat grey roofs next to the St Joseph hospital (large terracotta hipped wing); older houses toward Okrzei in claret, grey and terracotta.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CLARET, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_TERRACOTTA],
      facadePalette: FACADE_LIGHT,
    },
    blok: { storeys: [4, 4], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE] },
  },
  {
    street: 'ul. Stefana Okrzei',
    observed: 'Filler houses left beside the Street View buildings: older 2-storey houses in graphite, claret and brick red.',
    house: HOUSE_OLD_TOWN,
  },
  {
    street: 'ul. Henryka Dąbrowskiego',
    observed: 'Long terraced rows of 2-storey houses under continuous gabled roofs in brick red and claret.',
    house: {
      storeys: [2, 2],
      roofs: [['gable', 9], ['hipped', 1]],
      roofPalette: [ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_CLARET, ROOF_CLARET, ROOF_GRAPHITE],
      facadePalette: [PLASTER_CREAM, PLASTER_BEIGE, PLASTER_WHITE],
    },
  },
  {
    street: 'ul. Gwarków',
    observed: 'Rows of semi-detached 2-storey houses under gabled roofs, mostly dark grey with some claret and brown.',
    house: HOUSE_GABLED_ROWS,
  },
  {
    street: 'ul. Bolesława Śmiałego',
    observed: 'Semi-detached rows like Gwarków: long gabled dark grey roofs, a few claret and brown.',
    house: HOUSE_GABLED_ROWS,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Południowa',
    observed: 'Square detached houses with hipped roofs, dark grey and graphite with a few claret and red.',
    house: HOUSE_KOSTKA,
    blok: BLOK_SMALL,
  },
  {
    street: 'ul. Marii Kownackiej',
    observed: 'Square hipped-roof houses, mostly dark grey, one bright red.',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'ul. Wiejska',
    observed: 'Southern edge: square hipped-roof houses in dark grey with a few claret.',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'ul. Szarotek',
    observed: 'Rural edge among fields: detached houses with hipped and multi-hipped roofs, dark grey first, then bright red and claret.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_CLARET],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Skośna',
    observed: 'Newer detached houses at the field edge, dark grey hipped roofs with some claret and red.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM],
    },
  },
  {
    street: 'ul. Wspólna',
    observed: 'East of Beskidzka: car-service workshops with light grey and white flat roofs, a few houses in dark grey, claret, red and one green.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CLARET, ROOF_BRICK_RED, ROOF_GREEN],
      facadePalette: FACADE_LIGHT,
    },
    commercial: { roofPalette: [ROOF_LIGHT_GREY, ROOF_LIGHT_GREY, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Rolnicza',
    observed: 'Lane off Wspólna: a few houses in dark grey and claret near workshops and woods.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 5], ['gable', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Osiedle przy Plantach',
    observed: 'Modern 3-4 storey square apartment blocks with flat grey roofs and a long block with shops; a few red-roofed houses at the edge.',
    house: HOUSE_RED_HILLSIDE,
    blok: { storeys: [3, 4], facadePalette: [PLASTER_WHITE, PLASTER_GREY, PLASTER_CREAM] },
  },
  {
    street: 'ul. Bratków',
    observed: 'Detached houses on the hillside, hipped and gabled, many brick red, claret and orange terracotta roofs among dark grey.',
    house: HOUSE_RED_HILLSIDE,
  },
  {
    street: 'ul. Krokusów',
    observed: 'Hillside houses like Bratków: red, claret and terracotta roofs among dark grey; the secondary school at the east end.',
    house: HOUSE_RED_HILLSIDE,
    blok: BLOK_SMALL,
  },
  {
    street: 'ul. Konwalii',
    observed: 'Detached houses with red, claret and dark grey roofs next to allotment gardens.',
    house: HOUSE_RED_HILLSIDE,
  },
  {
    street: 'ul. Zawilców',
    observed: 'Short lane by the allotments, same red and grey mix as Konwalii, and one small block.',
    house: HOUSE_RED_HILLSIDE,
    blok: BLOK_SMALL,
  },
  {
    street: 'ul. Górnicza',
    observed:
      'Older 2-storey houses and small villas in dark grey, claret and red, a new flat-roof apartment building, the Planty park, and a museum villa with a red-terracotta roof.',
    house: HOUSE_OLD_TOWN,
    blok: BLOK_SMALL,
    tenement: TENEMENT_OLD_TOWN,
    commercial: SHEDS_GREY,
  },
  {
    street: 'Aleja Małe Planty',
    observed: 'Park edge by the old town: old 2-3 storey buildings with terracotta and graphite roofs.',
    tenement: TENEMENT_OLD_TOWN,
  },
  {
    street: 'ul. Profesora Maksymiliana Hubera',
    observed: 'Small 4-storey blocks (Osiedle Filomatów) with low grey roofs, the tax office, and a few hipped houses in grey and claret.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: FACADE_LIGHT,
    },
    blok: { storeys: [4, 4], facadePalette: [PLASTER_GREY, PLASTER_CREAM, PLASTER_WHITE] },
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Gimnazjalna',
    observed: 'Beside the secondary school: detached houses with hipped dark grey roofs and a few claret.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Wincentego Bromboszcza',
    observed: 'Detached houses with hipped grey roofs and some claret and red, like Żwirki i Wigury.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Generała Józefa Bema',
    observed: 'Part of the Kiełbasy estate: square hipped-roof houses, dark grey with claret and red.',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'ul. Władysława Broniewskiego',
    observed: 'Square hipped-roof houses like the Kiełbasy estate, mostly dark grey.',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'ul. Modrzewiowa',
    observed: 'Detached houses with hipped grey and claret roofs, one green, next to Słoneczna.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 6], ['gable', 4]],
      roofPalette: [ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_CLARET, ROOF_BRICK_RED, ROOF_GREEN],
      facadePalette: FACADE_LIGHT,
    },
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Kolejowa',
    observed: 'By the station: 4-5 storey grey flat-roof blocks, dark grey workshop halls and a red-roofed hall.',
    house: HOUSE_OLD_TOWN,
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_BRICK_RED] },
  },
  {
    street: 'ul. Jana Pawła II',
    observed: 'Old-town filler beside the Street View buildings: 2-3 storey tenements with terracotta and graphite roofs.',
    house: HOUSE_OLD_TOWN,
    tenement: TENEMENT_OLD_TOWN,
  },
  {
    street: 'ul. Konstantego Prusa',
    observed: 'Old-town filler: tenements and shops with terracotta and graphite roofs.',
    house: HOUSE_OLD_TOWN,
    tenement: TENEMENT_OLD_TOWN,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Świętego Wojciecha',
    observed: 'Old-town filler: tenements with terracotta and graphite roofs, one house.',
    house: HOUSE_OLD_TOWN,
    tenement: TENEMENT_OLD_TOWN,
  },
  {
    street: 'ul. Księdza Józefa Szafranka',
    observed: 'Old-town edge: small grey blocks and a house with a terracotta roof.',
    house: HOUSE_OLD_TOWN,
    blok: BLOK_SMALL,
  },
  {
    street: 'Rynek',
    observed: 'Market square tenements, 2-3 storeys, orange-red tiles at the front and graphite roofs behind.',
    tenement: TENEMENT_OLD_TOWN,
  },
  {
    street: 'ul. Sądowa',
    observed: 'Old-town street by the court: tenements with terracotta and graphite roofs.',
    tenement: TENEMENT_OLD_TOWN,
  },
  {
    street: 'ul. Księdza kardynała Stefana Wyszyńskiego',
    observed: 'East old town: tenements and shops with terracotta, brick red and graphite roofs.',
    blok: BLOK_SMALL,
    tenement: TENEMENT_OLD_TOWN,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Bernarda Krawczyka',
    observed: 'Near Kolejowa: older houses and terraces with brown and graphite roofs.',
    house: HOUSE_OLD_TOWN,
  },
  {
    street: 'ul. Jedności',
    observed: 'Dense detached houses on the slope above Konstytucji 3 Maja, hipped and gabled, terracotta, red and claret among dark grey.',
    house: HOUSE_RED_HILLSIDE,
  },
  {
    street: 'ul. Nowy Świat',
    observed: 'Wooded hillside lane with a few villas under claret, terracotta and red hipped roofs.',
    house: HOUSE_RED_HILLSIDE,
  },
  {
    street: 'ul. Parkowa',
    observed: 'Larger villas on a wooded slope west of the town pool: multi-hipped claret, terracotta-orange and red roofs plus dark grey.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 8], ['gable', 2]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_TERRACOTTA, ROOF_TERRACOTTA, ROOF_BRICK_RED, ROOF_CHARCOAL],
      facadePalette: [PLASTER_WHITE, PLASTER_CREAM, PLASTER_BEIGE],
    },
    blok: BLOK_SMALL,
  },
  {
    street: 'ul. Księdza biskupa Władysława Bandurskiego',
    observed: 'Square hipped-roof houses in grey with a few red and claret, next to the prefab blocks along Młyńska.',
    house: HOUSE_KOSTKA,
    blok: BLOK_PREFAB,
  },
  {
    street: 'Plac Harcerski',
    observed: 'Scout house in the park by the MOSiR halls, hipped dark roof.',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'Aleja MOSiR Planty',
    observed: 'MOSiR sports and leisure halls with big red roofs, school with flat grey roofs, a few grey hipped houses.',
    house: HOUSE_KOSTKA,
    commercial: { roofPalette: [ROOF_BRICK_RED, ROOF_BRICK_RED, ROOF_GRAPHITE] },
  },
  {
    street: 'ul. Towarowa',
    observed: 'Station area: long grey factory and workshop halls, a Lidl with a flat grey roof, small grey blocks, and a few grey or claret houses on the wooded slope.',
    house: HOUSE_INDUSTRIAL_EDGE,
    blok: BLOK_SMALL,
    commercial: { roofPalette: [ROOF_GRAPHITE, ROOF_GRAPHITE, ROOF_LIGHT_GREY, ROOF_BRICK_RED] },
  },
  {
    street: 'Plac 800 lecia Mikołowa',
    observed: 'By the station: a terracotta-roofed villa among grey workshops.',
    house: HOUSE_OLD_TOWN,
  },
  {
    street: 'ul. Dębowa',
    observed: 'South-east estate of square hipped-roof houses, mostly dark grey with some claret and red.',
    house: HOUSE_KOSTKA,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Bielska',
    observed: 'Main road south: a few hipped houses in grey and claret, a green-roofed hall, allotments and fields.',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'ul. Jaśminów',
    observed: 'Lane by the allotments with square grey hipped-roof houses.',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'ul. Filaretów',
    observed: 'Two houses at the south-east field edge; not seen close up, styled like neighbouring Dębowa (grey hipped roofs).',
    house: HOUSE_KOSTKA,
  },
  {
    street: 'ul. Gliwicka',
    observed: 'Dual carriageway by Auchan: a few detached houses in dark grey with one red, workshops with claret and grey roofs, newer dark grey townhouses.',
    house: {
      storeys: [1, 2],
      roofs: [['gable', 5], ['hipped', 5]],
      roofPalette: [ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED],
      facadePalette: FACADE_LIGHT,
    },
    commercial: SHEDS_MIXED,
  },
  {
    street: 'ul. Staropodleska',
    observed: 'Field road east of Beskidzka: car-service workshops and scattered houses with red, claret and dark grey roofs.',
    house: HOUSE_GARDEN_MIX,
    blok: BLOK_SMALL,
  },
  {
    street: 'ul. Żniwna',
    observed: 'Field lane with a few houses in claret, red and dark grey.',
    house: HOUSE_GARDEN_MIX,
  },
  {
    street: 'ul. Mikołaja Kopernika',
    observed: 'Detached houses off Konstytucji 3 Maja: multi-slope hipped roofs in claret/maroon and dark grey, a few bright red.',
    house: {
      storeys: [1, 2],
      roofs: [['hipped', 7], ['gable', 3]],
      roofPalette: [ROOF_CLARET, ROOF_CLARET, ROOF_CHARCOAL, ROOF_CHARCOAL, ROOF_GRAPHITE, ROOF_BRICK_RED],
      facadePalette: FACADE_LIGHT,
    },
  },
  {
    street: 'ul. Wojciecha Rybickiego',
    observed: 'Square 2-storey kostka houses with low hipped roofs, blue-grey and dark grey, one claret; a small workshop.',
    house: HOUSE_KOSTKA,
    commercial: SHEDS_GREY,
  },
  {
    street: 'ul. Mikołaja Reja',
    observed: 'Houses at the edge of the Wyzwolenia industrial quarter: gabled claret and grey roofs, one shop.',
    house: HOUSE_INDUSTRIAL_EDGE,
    commercial: SHEDS_GREY,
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
