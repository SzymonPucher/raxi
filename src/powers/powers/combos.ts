import { t } from '../../i18n';
import { PowerCtx, PowerDef } from '../PowerTypes';
import { CASH_GREEN, faster, meter } from './helpers';

/** Powers made to go with others: each of them feeds, strengthens or cashes in the number of a build. */

const SIDEWAYS: PowerDef[] = [
  {
    id: 'burnt_rubber',
    name: 'Burnt Rubber',
    description: 'Every second of drifting pays $1 for each 2 Heat.',
    rarity: 'uncommon',
    tags: ['cash', 'style'],
    builds: ['sideways'],
    role: 'payoff',
    starter: true,
    keywords: ['heat'],
    maxStacks: 1,
    icon: '🛞',
    hooks: {
      'style:driftTick': (ctx, ev) => {
        const dollars = meter(ctx, 'burnt_rubber', (ev.dt * ctx.counter('heat')) / 2, 1);
        if (dollars > 0) ctx.addCash(dollars);
      },
    },
  },
  {
    id: 'hot_rims',
    name: 'Hot Rims',
    description: 'Heat never cools while a passenger is on board, and goes up to 15.',
    rarity: 'uncommon',
    tags: ['style'],
    builds: ['sideways'],
    role: 'booster',
    keywords: ['heat'],
    maxStacks: 1,
    icon: '⭕',
  },
  {
    id: 'slide_in_service',
    name: 'Slide-In Service',
    description: 'Drift through a stop and it counts, at any speed. +1 s for every 4 Heat.',
    rarity: 'rare',
    tags: ['time', 'style'],
    builds: ['sideways', 'house'],
    role: 'payoff',
    keywords: ['heat'],
    maxStacks: 1,
    icon: '🛎️',
    hooks: {
      'fare:pickup': slideIn,
      'fare:delivered': slideIn,
    },
  },
  {
    id: 'meltdown',
    name: 'Meltdown',
    description: 'With 10 Heat or more the taxi burns: +50% cash, +10% speed and acceleration, and the cars in your way are wrecked.',
    rarity: 'legendary',
    tags: ['chaos', 'cash', 'speed'],
    builds: ['sideways'],
    role: 'payoff',
    keywords: ['heat'],
    maxStacks: 1,
    icon: '🌋',
    badge: (burning) => (burning ? 'ON' : null),
    atDropoff: ({ counter }) => (counter('meltdown') ? 1.5 : 1),
    liveMods: (_sense, _stacks, burning) => (burning ? faster(0.1) : null),
    softenCrash: (ctx, crash) =>
      ctx.counter('meltdown') && crash.kind === 'traffic' ? { damage: 0, penalty: 0, shrugOff: true } : null,
    onTick: (ctx) => {
      const burning = ctx.counter('heat') >= 10 ? 1 : 0;
      if (burning === ctx.counter('meltdown')) return;
      ctx.setCounter('meltdown', burning);
      if (!burning) return;
      ctx.playSound('sizzle');
      ctx.showPopup(t('MELTDOWN!'), '#ff5722', true);
    },
  },
];

function slideIn(ctx: PowerCtx): void {
  const heat = Math.floor(ctx.counter('heat'));
  if (!ctx.sense.drifting || heat < 1) return;
  const seconds = ctx.addCappedTime('slide_in_service', heat / 4, 'Slide-In Service');
  ctx.playSound('swish');
  ctx.showPopup(t('SLIDE-IN +{seconds}s', { seconds: seconds.toFixed(1) }), '#ff8a65');
}

const AIR: PowerDef[] = [
  {
    id: 'trampoline_tires',
    name: 'Trampoline Tires',
    description: 'A clean landing throws you up once more, 35% as high (55% with a second stack).',
    rarity: 'common',
    tags: ['style'],
    builds: ['air'],
    role: 'fuel',
    maxStacks: 2,
    icon: '🤸',
    hooks: {
      'style:jumpLand': (ctx, ev, stacks) => {
        const second = ctx.counter('trampoline_tires') > 0;
        ctx.setCounter('trampoline_tires', 0);
        if (second || !ev.clean || ev.airtime < 0.7) return;
        const height = Math.min(6, 9.81 * (ev.airtime / 2) ** 2 * 0.5);
        ctx.setCounter('trampoline_tires', 1);
        ctx.hopCar(height * (stacks > 1 ? 0.55 : 0.35));
        ctx.playSound('boing');
      },
    },
  },
  {
    id: 'air_miles',
    name: 'Air Miles',
    description: '+3% cash for every Mile on this ride, up to +100%.',
    rarity: 'uncommon',
    tags: ['cash', 'style'],
    builds: ['air'],
    role: 'payoff',
    starter: true,
    keywords: ['miles'],
    maxStacks: 1,
    icon: '🧾',
    atDropoff: ({ counter }) => 1 + Math.min(1, 0.03 * Math.floor(counter('miles'))),
  },
  {
    id: 'landing_party',
    name: 'Landing Party',
    description: 'A landing after 1 s in the air wrecks the cars around you. The longer the flight, the wider the blast.',
    rarity: 'rare',
    tags: ['chaos', 'style'],
    builds: ['air', 'wreck'],
    role: 'payoff',
    keywords: ['miles', 'scrap'],
    maxStacks: 1,
    icon: '☄️',
    hooks: {
      'style:jumpLand': (ctx, ev) => {
        if (ev.airtime < 1) return;
        const wrecks = ctx.world.wreckAround(Math.min(16, 6 + 5 * ev.airtime));
        ctx.showPopup(wrecks > 0 ? t('LANDING PARTY ×{wrecks}', { wrecks }) : t('LANDING PARTY!'), '#ffb74d');
      },
    },
  },
  {
    id: 'first_class',
    name: 'First Class',
    description: 'Fly over a stop and it counts, for +30% cash.',
    rarity: 'legendary',
    tags: ['cash', 'style', 'time'],
    builds: ['air'],
    role: 'payoff',
    keywords: ['miles'],
    maxStacks: 1,
    icon: '🥂',
    // Set by the game for a drop-off from the air
    atDropoff: ({ counter }) => (counter('first_class') ? 1.3 : 1),
  },
];

const SHAVE: PowerDef[] = [
  {
    id: 'rush_hour_fm',
    name: 'Rush Hour FM',
    description: '+20% traffic per stack.',
    rarity: 'common',
    tags: ['chaos'],
    builds: ['shave', 'wreck'],
    role: 'fuel',
    maxStacks: 2,
    icon: '🎙️',
    statMods: [{ stat: 'traffic.density', mul: 0.2 }],
  },
  {
    id: 'nerves_of_steel',
    name: 'Nerves of Steel',
    description: 'A crash takes only half your Nerve, and it goes up to 15.',
    rarity: 'uncommon',
    tags: ['style'],
    builds: ['shave'],
    role: 'booster',
    keywords: ['nerve'],
    maxStacks: 1,
    icon: '🦾',
  },
  {
    id: 'danger_money',
    name: 'Danger Money',
    description: '+5% cash for each Nerve you arrive with.',
    rarity: 'uncommon',
    tags: ['cash', 'style'],
    builds: ['shave'],
    role: 'payoff',
    starter: true,
    keywords: ['nerve'],
    maxStacks: 1,
    icon: '⚠️',
    atDropoff: ({ counter }) => 1 + 0.05 * Math.floor(counter('nerve')),
  },
  {
    id: 'matador_cape',
    name: 'Matador Cape',
    description: 'Every second car you narrowly miss swerves and wrecks itself.',
    rarity: 'rare',
    tags: ['chaos', 'style'],
    builds: ['shave', 'wreck'],
    role: 'payoff',
    keywords: ['nerve', 'scrap'],
    maxStacks: 1,
    icon: '🐂',
    hooks: {
      'style:nearMiss': (ctx, ev) => {
        const passes = ctx.counter('matador_cape') + 1;
        // A cyclist keeps the count waiting for the next car
        const wrecks = passes >= 2 && ev.carId !== undefined && ctx.world.wreckCar(ev.carId);
        ctx.setCounter('matador_cape', wrecks ? 0 : Math.min(2, passes));
        if (!wrecks) return;
        ctx.playSound('swish');
        ctx.showPopup(t('¡OLÉ!'), '#ff5252');
      },
    },
  },
  {
    id: 'bullet_dodge',
    name: 'Bullet Dodge',
    description: 'With 10 Nerve every near miss slows the world and the clock for a second.',
    rarity: 'legendary',
    tags: ['time', 'style'],
    builds: ['shave'],
    role: 'payoff',
    keywords: ['nerve'],
    maxStacks: 1,
    icon: '🕶️',
    hooks: {
      'style:nearMiss': (ctx) => {
        if (ctx.counter('nerve') < 10) return;
        ctx.slowWorld('bullet_dodge', 1);
        ctx.playSound('whoosh');
      },
    },
  },
];

const WRECK: PowerDef[] = [
  {
    id: 'scrap_dealer',
    name: 'Scrap Dealer',
    description: '+1% cash for every Scrap, up to +100%.',
    rarity: 'uncommon',
    tags: ['cash', 'chaos'],
    builds: ['wreck'],
    role: 'payoff',
    starter: true,
    keywords: ['scrap'],
    maxStacks: 1,
    icon: '⚖️',
    atDropoff: ({ counter }) => 1 + Math.min(1, 0.01 * counter('scrap')),
  },
  {
    id: 'spare_parts',
    name: 'Spare Parts',
    description: 'Every 3rd wreck gives +2 s and fixes 2% of the car.',
    rarity: 'common',
    tags: ['time', 'chaos'],
    builds: ['wreck'],
    role: 'payoff',
    starter: true,
    keywords: ['scrap'],
    maxStacks: 1,
    icon: '⚙️',
    badge: (parts) => (parts > 0 ? `${parts}/3` : null),
    hooks: {
      'car:wrecked': (ctx) => {
        if (meter(ctx, 'spare_parts', 1, 3) < 1) return;
        const seconds = ctx.addCappedTime('spare_parts', 2, 'Spare Parts');
        ctx.repairCar(2);
        ctx.playSound('clank');
        if (seconds > 0) ctx.showPopup(t('⚙️ SPARE PARTS +{seconds}s', { seconds: seconds.toFixed(1) }), '#cfd8dc');
      },
    },
  },
  {
    id: 'domino_effect',
    name: 'Domino Effect',
    description: 'A car you wreck also wrecks the next car it hits.',
    rarity: 'rare',
    tags: ['chaos'],
    builds: ['wreck'],
    role: 'booster',
    keywords: ['scrap'],
    maxStacks: 1,
    icon: '🁫',
  },
  {
    id: 'wrecking_ball',
    name: 'Wrecking Ball',
    description: 'A ball on a chain swings out behind you in every drift and wrecks what it meets.',
    rarity: 'rare',
    tags: ['chaos', 'style'],
    builds: ['wreck', 'sideways'],
    role: 'fuel',
    keywords: ['scrap', 'heat'],
    maxStacks: 1,
    icon: '⛓️',
  },
];

const FLAT: PowerDef[] = [
  {
    id: 'tailwind',
    name: 'Tailwind',
    description: 'Every boost lasts 50% longer and gives 1 Momentum. A small boost during Nitro or the Rocket makes that one burn longer.',
    rarity: 'uncommon',
    tags: ['speed'],
    builds: ['flat'],
    role: 'booster',
    keywords: ['momentum'],
    maxStacks: 1,
    icon: '🌬️',
  },
  {
    id: 'fotoradar',
    name: 'Fotoradar',
    description:
      'A speed camera catches your fastest moment on every stretch above 100 km/h. It pays $1 for every 10 km/h over 100, 10% more for each Momentum, and double in a fast corner.',
    rarity: 'uncommon',
    tags: ['cash', 'speed'],
    builds: ['flat'],
    role: 'payoff',
    starter: true,
    keywords: ['momentum'],
    maxStacks: 1,
    icon: '📸',
    badge: (peak) => (peak > 0 ? `${Math.round(peak)}` : null),
    hooks: { 'style:corner': (ctx) => ctx.setCounter('fotoradar:corner', 1) },
    onTick: (ctx) => {
      const { speedKmh, onBreak } = ctx.sense;
      if (onBreak) return;
      const peak = ctx.counter('fotoradar');
      if (speedKmh > 100) {
        if (speedKmh > peak) ctx.setCounter('fotoradar', speedKmh);
        return;
      }
      if (peak <= 0 || speedKmh >= 90) return;
      const corner = ctx.counter('fotoradar:corner') > 0;
      const pay = ((peak - 100) / 10) * (1 + 0.1 * Math.floor(ctx.counter('momentum'))) * (corner ? 2 : 1);
      ctx.setCounter('fotoradar', 0);
      ctx.setCounter('fotoradar:corner', 0);
      const dollars = Math.max(1, Math.round(pay));
      ctx.addCash(dollars);
      ctx.playSound('camera');
      ctx.showPopup(`📸 ${Math.round(peak)} KM/H${corner ? ' ×2' : ''} +$${dollars}`, CASH_GREEN);
    },
  },
  {
    id: 'sound_barrier',
    name: 'Sound Barrier',
    description: 'At 10 Momentum the clock runs 40% slower for as long as you keep it.',
    rarity: 'rare',
    tags: ['time', 'speed'],
    builds: ['flat'],
    role: 'payoff',
    keywords: ['momentum'],
    maxStacks: 1,
    icon: '💥',
    badge: (broken) => (broken ? 'ON' : null),
    liveMods: (_sense, _stacks, broken) => (broken ? [{ stat: 'timer.drainRate', mul: -0.4 }] : null),
    onTick: (ctx) => {
      const broken = ctx.counter('momentum') >= 10 ? 1 : 0;
      if (broken === ctx.counter('sound_barrier')) return;
      ctx.setCounter('sound_barrier', broken);
      if (!broken) return;
      ctx.playSound('boom');
      ctx.showPopup(t('SOUND BARRIER!'), '#80d8ff', true);
    },
  },
];

const BUTTON: PowerDef[] = [
  {
    id: 'egg_timer',
    name: 'Egg Timer',
    description: 'Every ability you use gives +1 s per stack.',
    rarity: 'common',
    tags: ['time'],
    builds: ['button'],
    role: 'payoff',
    starter: true,
    keywords: ['charge'],
    maxStacks: 2,
    icon: '🥚',
    hooks: {
      'power:activated': (ctx, _ev, stacks) => void ctx.addCappedTime('egg_timer', stacks, 'Egg Timer'),
    },
  },
  {
    id: 'static_cling',
    name: 'Static Cling',
    description: '+6% cash for every ability used on this ride, up to +200%.',
    rarity: 'uncommon',
    tags: ['cash'],
    builds: ['button'],
    role: 'payoff',
    starter: true,
    keywords: ['charge'],
    maxStacks: 1,
    icon: '🧦',
    atDropoff: ({ counter }) => 1 + Math.min(2, 0.06 * counter('charge')),
  },
  {
    id: 'spare_battery',
    name: 'Spare Battery',
    description: 'Every ability stores a second use.',
    rarity: 'uncommon',
    tags: ['chaos'],
    builds: ['button'],
    role: 'booster',
    keywords: ['charge'],
    maxStacks: 1,
    icon: '🪫',
  },
  {
    id: 'glovebox',
    name: 'Glovebox',
    description: 'Room for a third ability.',
    rarity: 'rare',
    tags: ['chaos'],
    builds: ['button'],
    role: 'booster',
    keywords: ['charge'],
    maxStacks: 1,
    icon: '🧤',
  },
  {
    id: 'echo_chamber',
    name: 'Echo Chamber',
    description: 'Every ability goes off twice.',
    rarity: 'legendary',
    tags: ['chaos'],
    builds: ['button'],
    role: 'payoff',
    keywords: ['charge'],
    maxStacks: 1,
    icon: '📢',
  },
];

const GLOVES: PowerDef[] = [
  {
    id: 'extra_layer',
    name: 'Extra Layer',
    description: '+1 Wrap at every pickup per stack.',
    rarity: 'common',
    tags: ['safety'],
    builds: ['gloves'],
    role: 'fuel',
    starter: true,
    keywords: ['wrap'],
    maxStacks: 3,
    icon: '🧻',
  },
  {
    id: 'sealed_delivery',
    name: 'Sealed Delivery',
    description: '+12% cash for every Wrap still on at the drop-off, for up to 12.',
    rarity: 'uncommon',
    tags: ['cash', 'safety'],
    builds: ['gloves'],
    role: 'payoff',
    starter: true,
    keywords: ['wrap'],
    maxStacks: 1,
    icon: '📦',
    atDropoff: ({ counter }) => 1 + 0.12 * Math.min(12, counter('wrap')),
  },
  {
    id: 'green_wave',
    name: 'Green Wave',
    description: '+2% speed and acceleration for every 8 s without a crash, up to +24%.',
    rarity: 'uncommon',
    tags: ['speed', 'safety'],
    builds: ['gloves', 'flat'],
    role: 'payoff',
    starter: true,
    maxStacks: 1,
    icon: '🚦',
    badge: (seconds) => (seconds >= 8 ? `+${greenWave(seconds)}%` : null),
    liveMods: (_sense, _stacks, seconds) => (seconds >= 8 ? faster(greenWave(seconds) / 100) : null),
    onTick: (ctx, dt) => {
      // Standing still is no way to ride it
      if (ctx.sense.speedKmh > 10) ctx.setCounter('green_wave', Math.min(96, ctx.counter('green_wave') + dt));
    },
    hooks: {
      'safety:collision': (ctx) => {
        if (ctx.counter('green_wave') >= 8) ctx.showPopup(t('RED LIGHT!'), '#ff8a80');
        ctx.setCounter('green_wave', 0);
      },
    },
  },
  {
    id: 'packing_peanuts',
    name: 'Packing Peanuts',
    description: 'Wrap stays on after the drop-off.',
    rarity: 'rare',
    tags: ['safety'],
    builds: ['gloves'],
    role: 'booster',
    keywords: ['wrap'],
    maxStacks: 1,
    icon: '🥜',
  },
  {
    id: 'airbag_cannon',
    name: 'Airbag Cannon',
    description: 'When a Wrap pops, it blasts the cars around you away. Each one is a wreck.',
    rarity: 'rare',
    tags: ['chaos', 'safety'],
    builds: ['gloves', 'wreck'],
    role: 'payoff',
    keywords: ['wrap', 'scrap'],
    maxStacks: 1,
    icon: '🎈',
    hooks: { 'wrap:pop': (ctx) => void ctx.world.wreckAround(11) },
  },
];

/** Percent of extra speed after so many seconds. */
function greenWave(seconds: number): number {
  return 2 * Math.min(12, Math.floor(seconds / 8));
}

const WALLET: PowerDef[] = [
  {
    id: 'money_clip',
    name: 'Money Clip',
    description: '+1% cash for every $15 in your wallet, up to +60%.',
    rarity: 'uncommon',
    tags: ['cash'],
    builds: ['wallet'],
    role: 'payoff',
    starter: true,
    maxStacks: 1,
    icon: '📎',
    atDropoff: ({ sense }) => 1 + Math.min(0.6, 0.01 * Math.floor(sense.wallet / 15)),
  },
  {
    id: 'coin_magnet',
    name: 'Coin Magnet',
    description: 'Coins fly to you, and each is worth $1 more for every $200 in your wallet, up to $5.',
    rarity: 'uncommon',
    tags: ['cash'],
    builds: ['wallet'],
    role: 'booster',
    maxStacks: 1,
    icon: '🧿',
  },
  {
    id: 'money_to_burn',
    name: 'Money to Burn',
    description: '+1% speed and acceleration for every $40 in your wallet, up to +20%.',
    rarity: 'uncommon',
    tags: ['speed', 'cash'],
    builds: ['wallet', 'flat'],
    role: 'payoff',
    maxStacks: 1,
    icon: '💸',
    badge: (share) => (share > 0 ? `+${share}%` : null),
    liveMods: ({ wallet }) => (wallet >= 40 ? faster(burnable(wallet) / 100) : null),
    onTick: (ctx) => ctx.setCounter('money_to_burn', burnable(ctx.sense.wallet)),
  },
  {
    id: 'time_is_money',
    name: 'Time Is Money',
    description: 'When the clock runs out, your wallet pays for more: $4 a second at first, a quarter dearer for every 10 s bought.',
    rarity: 'rare',
    tags: ['time', 'cash'],
    builds: ['wallet'],
    role: 'payoff',
    maxStacks: 1,
    icon: '⌛',
  },
];

function burnable(wallet: number): number {
  return Math.min(20, Math.floor(wallet / 40));
}

const HOUSE: PowerDef[] = [
  {
    id: 'folding_seat',
    name: 'Folding Seat',
    description: '+1 seat.',
    rarity: 'uncommon',
    tags: ['cash'],
    builds: ['house'],
    role: 'fuel',
    starter: true,
    maxStacks: 1,
    icon: '🪑',
  },
  {
    id: 'group_ticket',
    name: 'Group Ticket',
    description: '+12% cash for every other passenger on board at a drop-off.',
    rarity: 'uncommon',
    tags: ['cash'],
    builds: ['house'],
    role: 'payoff',
    starter: true,
    maxStacks: 1,
    icon: '🎟️',
    atDropoff: ({ others }) => 1 + 0.12 * others,
  },
  {
    id: 'carpool_lane',
    name: 'Carpool Lane',
    description: 'The clock runs 5% slower for each passenger on board.',
    rarity: 'rare',
    tags: ['time'],
    builds: ['house'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🛣️',
    liveMods: ({ fares }) => (fares > 0 ? [{ stat: 'timer.drainRate', mul: -0.05 * fares }] : null),
  },
  {
    id: 'party_bus',
    name: 'Party Bus',
    description: '+1 seat, and one stop picks up everyone waiting nearby.',
    rarity: 'legendary',
    tags: ['cash', 'time'],
    builds: ['house'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🚌',
  },
];

const DEVIL: PowerDef[] = [
  {
    id: 'black_cat',
    name: 'Black Cat',
    description: "Every draft comes with a Devil's Deal.",
    rarity: 'uncommon',
    tags: ['chaos'],
    builds: ['devil'],
    role: 'fuel',
    maxStacks: 1,
    icon: '🐈‍⬛',
    hooks: { 'draft:open': (ctx) => ctx.playSound('meow') },
  },
  {
    id: 'fine_print',
    name: 'Fine Print',
    description: 'Your curses only bite half as hard.',
    rarity: 'uncommon',
    tags: ['safety'],
    builds: ['devil'],
    role: 'booster',
    maxStacks: 1,
    icon: '📜',
  },
  {
    id: 'devils_tail',
    name: "Devil's Tail",
    description: '+8% cash and +2% speed and acceleration for every curse you carry.',
    rarity: 'rare',
    tags: ['cash', 'speed', 'chaos'],
    builds: ['devil'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🔱',
    badge: (curses) => (curses > 0 ? `${curses}` : null),
    atDropoff: ({ curses }) => 1 + 0.08 * curses,
    liveMods: (_sense, _stacks, curses) => (curses > 0 ? faster(0.02 * curses) : null),
    onTick: (ctx) => ctx.setCounter('devils_tail', ctx.curses),
  },
];

/** A drop-off with less than this on the clock is a photo finish. */
const PHOTO_SECONDS = 10;

const LAST: PowerDef[] = [
  {
    id: 'photo_finish',
    name: 'Photo Finish',
    description: 'A drop-off with less than 10 s left pays double and gives +8 s.',
    rarity: 'uncommon',
    tags: ['time', 'cash'],
    builds: ['last'],
    role: 'payoff',
    starter: true,
    maxStacks: 1,
    icon: '📷',
    atDropoff: ({ sense }) => (sense.timeLeft < PHOTO_SECONDS ? 2 : 1),
    hooks: {
      'fare:delivered': (ctx) => {
        if (ctx.sense.timeLeft >= PHOTO_SECONDS) return;
        const seconds = ctx.addTime(8, 'Photo Finish');
        ctx.setCounter('photo_finish', ctx.counter('photo_finish') + 1);
        ctx.playSound('camera');
        ctx.showPopup(t('📷 PHOTO FINISH +{seconds}s', { seconds: seconds.toFixed(1) }), '#ffab91', true);
      },
    },
  },
  {
    id: 'overtime',
    name: 'Overtime',
    description: 'Under 20 s the clock runs at half speed.',
    rarity: 'rare',
    tags: ['time'],
    builds: ['last'],
    role: 'booster',
    maxStacks: 1,
    icon: '🌃',
    liveMods: ({ timeLeft }) => (timeLeft < 20 ? [{ stat: 'timer.drainRate', mul: -0.5 }] : null),
  },
  {
    id: 'borrowed_time',
    name: 'Borrowed Time',
    description: 'At every drop-off, all time above 45 s is paid out: $3 a second.',
    rarity: 'legendary',
    tags: ['cash', 'time'],
    builds: ['last'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🕰️',
  },
];

const EVERYONE: PowerDef[] = [
  {
    id: 'club_jacket',
    name: 'Club Jacket',
    description: '+4% cash for every power of the build you own most of.',
    rarity: 'uncommon',
    tags: ['cash'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🧥',
    atDropoff: ({ biggestBuild }) => 1 + 0.04 * biggestBuild,
  },
];

export const COMBO_POWERS: PowerDef[] = [
  ...SIDEWAYS,
  ...AIR,
  ...SHAVE,
  ...WRECK,
  ...FLAT,
  ...BUTTON,
  ...GLOVES,
  ...WALLET,
  ...HOUSE,
  ...DEVIL,
  ...LAST,
  ...EVERYONE,
];
