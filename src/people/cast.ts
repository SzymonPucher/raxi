import { PassengerTypeId } from '../gameplay/Passenger';
import { PersonColors } from './Crowd';
import { ClipName, OneWheelModelName, PersonModelName } from './PeopleModels';

/** Who walks the streets, how they move and what they wear. */
interface Walker {
  model: PersonModelName;
  walk: ClipName;
  idle: ClipName;
  /** Against an ordinary walking pace. */
  pace: number;
  tops: number[];
  bottoms?: number[];
  hair?: number[];
}

const SKINS = [0xf3caa6, 0xe9b98f, 0xf6d3b5, 0xc98f62, 0xefc19d, 0x8d5a38, 0xf1c7a4];
const HAIRS = [0x2a1d16, 0x5a3b24, 0x8a6238, 0xc9a25c, 0x3b2a20, 0x74462a];
const GREYS = [0xd8d8d6, 0xa9a8a5, 0xc4c1ba];
const JEANS = [0x3b5476, 0x2c3e57, 0x55708f, 0x30343c];

const WALKERS: Walker[] = [
  { model: 'womanCoat', walk: 'walkBag', idle: 'idle', pace: 0.95, tops: [0xc8a878, 0x8c3b3b, 0x4a5d72] },
  { model: 'manJacket', walk: 'walk', idle: 'idle', pace: 1, tops: [0x5a6b3f, 0x24344d, 0x7a3230], bottoms: JEANS },
  { model: 'womanJumper', walk: 'walk', idle: 'idle', pace: 0.95, tops: [0xd9a441, 0x6d8f86, 0xb8698a], bottoms: JEANS },
  { model: 'manHoodie', walk: 'walkPhone', idle: 'idlePhone', pace: 0.8, tops: [0x8a9099, 0x2e5a88, 0x6b2d3a], bottoms: [0x2b2e34, 0x4b5058, 0x23262c] },
  { model: 'womanOld', walk: 'walkOld', idle: 'idleOld', pace: 0.55, tops: [0x6e7f5e, 0x7b5a72, 0x51617a], hair: GREYS },
  { model: 'manShirt', walk: 'walkBrisk', idle: 'idleWatch', pace: 1.08, tops: [0xdfe8f0, 0x7fa6c9, 0xb9c9a4], bottoms: [0xb39b74, 0x3a4350, 0x6b6152] },
  { model: 'womanSport', walk: 'walkBrisk', idle: 'idle', pace: 1.12, tops: [0x2f8f8a, 0x8a4fa0, 0x3c4048], bottoms: [0x23262d, 0x2b3350, 0x4a2b45] },
  { model: 'manOld', walk: 'walkOld', idle: 'idleOld', pace: 0.58, tops: [0x6b5b45, 0x4a5a4d, 0x575c66], bottoms: [0x4d4a45, 0x3b3e44, 0x5a5042], hair: GREYS },
  { model: 'womanDress', walk: 'walkSway', idle: 'idle', pace: 0.9, tops: [0xd8574a, 0x3f74b5, 0xe8c04a] },
  { model: 'manSummer', walk: 'walkStroll', idle: 'idle', pace: 0.88, tops: [0x3f8f5f, 0xe4e0d2, 0xc7553f], bottoms: [0xa8916b, 0x4b586b, 0x6d7355] },
];

export interface Look {
  model: PersonModelName;
  walk: ClipName;
  idle: ClipName;
  pace: number;
  scale: number;
  colors: PersonColors;
}

/** The look of the nth person on foot: all models take turns, then come again in other colours. */
export function lookOfWalker(n: number): Look {
  const w = WALKERS[n % WALKERS.length];
  const round = Math.floor(n / WALKERS.length);
  const pick = (from: number[] | undefined, shift: number) =>
    from && from[(round + shift * n) % from.length];
  return {
    model: w.model,
    walk: w.walk,
    idle: w.idle,
    pace: w.pace,
    scale: 0.96 + ((n * 7) % 5) * 0.018,
    colors: {
      skin: pick(SKINS, 3),
      hair: pick(w.hair ?? HAIRS, 1),
      top: pick(w.tops, 0),
      bottom: pick(w.bottoms, 1),
    },
  };
}

/** Who sits on benches; the walkers without bags in their hands. */
const SITTING: PersonModelName[] = ['womanJumper', 'manShirt', 'womanDress', 'manJacket', 'womanCoat', 'manSummer', 'manHoodie'];
const SIT_CLIPS: ClipName[] = ['sit', 'sitTalk', 'sitPhone'];

export function lookOfSitter(n: number): Look & { sit: ClipName } {
  const model = SITTING[n % SITTING.length];
  const look = lookOfWalker(WALKERS.findIndex((w) => w.model === model) + WALKERS.length * n);
  return { ...look, sit: model === 'manHoodie' ? 'sitPhone' : SIT_CLIPS[n % 2] };
}

interface PassengerLook {
  hail: ClipName;
  wait: ClipName;
  scale: number;
  colors: PersonColors;
}

export const PASSENGER_LOOKS: Record<PassengerTypeId, PassengerLook> = {
  regular: { hail: 'hail', wait: 'idle', scale: 1, colors: { skin: 0xefc19d, hair: 0x4a2f1d } },
  businessman: { hail: 'hail', wait: 'idleWatch', scale: 1.02, colors: { skin: 0xf3caa6, hair: 0x3b2a20 } },
  thrillSeeker: { hail: 'hailBig', wait: 'idle', scale: 0.99, colors: { skin: 0xf3caa6, hair: 0xff3d00 } },
  grandma: { hail: 'hailGentle', wait: 'idleOld', scale: 0.95, colors: { skin: 0xf5d0b5, hair: 0xe8ecf0 } },
  tourist: { hail: 'hail', wait: 'idle', scale: 0.98, colors: { skin: 0xf0b890, hair: 0x8a6238 } },
  celebrity: { hail: 'hailStar', wait: 'idle', scale: 1.05, colors: { skin: 0xf0bf96, hair: 0xf2cf6b } },
  lateGroom: { hail: 'hailBig', wait: 'idleWatch', scale: 1.01, colors: { skin: 0xefc19d, hair: 0x2a1d16 } },
};

export const RIDER_LOOKS: Record<
  OneWheelModelName,
  { ride: ClipName; accent: number; scale: number; colors: PersonColors }
> = {
  fatMan: { ride: 'rideHeavy', accent: 0x00e5ff, scale: 1, colors: { skin: 0xf2c29b, hair: 0x3e2723 } },
  pregnantWoman: { ride: 'rideMum', accent: 0xffca28, scale: 1, colors: { skin: 0xf6cfb0, hair: 0x5d4037 } },
  skinnyMan: { ride: 'rideWobbly', accent: 0x76ff03, scale: 1.02, colors: { skin: 0xf6cfb0, hair: 0x221a15 } },
};
