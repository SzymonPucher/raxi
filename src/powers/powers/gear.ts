import { BALANCE } from '../../core/config/balance';
import { PowerCtx, PowerDef } from '../PowerTypes';

/** Counts a power's timer down and returns true on the step it runs out. */
function countDown(ctx: PowerCtx, key: string, dt: number): boolean {
  const left = ctx.counter(key);
  if (left <= 0) return false;
  ctx.setCounter(key, Math.max(0, left - dt));
  return left - dt <= 0;
}

/** Adds up `amount` and returns how many times the sum has passed `every`. */
function meter(ctx: PowerCtx, key: string, amount: number, every: number): number {
  const total = ctx.counter(key) + amount;
  const times = Math.floor(total / every);
  ctx.setCounter(key, total - times * every);
  return times;
}

const CASH_GREEN = '#69f0ae';

/** Simple gear bolted onto the taxi. */
const COMMON_GEAR: PowerDef[] = [
  {
    id: 'barn_door_spoiler',
    name: 'Barn Door Spoiler',
    description: '+7% steering per stack, and up to +15% grip the faster you go.',
    rarity: 'common',
    tags: ['handling'],
    maxStacks: 3,
    icon: '🏁',
    statMods: [{ stat: 'car.steer', mul: 0.07 }],
    liveMods: ({ speedKmh }, stacks) => {
      const share = Math.floor(Math.min(1, Math.max(0, (speedKmh - 40) / 100)) * 5) / 5;
      return share > 0 ? [{ stat: 'car.grip', mul: 0.15 * share * stacks }] : null;
    },
  },
  {
    id: 'piggy_bank',
    name: 'Piggy Bank',
    description: 'Every delivery pays 5% interest on your wallet per stack (up to $15 each).',
    rarity: 'common',
    tags: ['cash'],
    maxStacks: 3,
    icon: '🐷',
    hooks: {
      'fare:delivered': (ctx, _ev, stacks) => {
        const interest = Math.round(Math.min(15, ctx.sense.wallet * 0.05) * stacks);
        if (interest <= 0) return;
        ctx.addCash(interest);
        ctx.showPopup(`🐷 INTEREST +$${interest}`, '#ff9ec4');
      },
    },
  },
  {
    id: 'duct_tape',
    name: 'Duct Tape',
    description: 'Damage slows you down 50% less per stack, and every delivery tapes 3% back together.',
    rarity: 'common',
    tags: ['safety'],
    maxStacks: 2,
    icon: '🩹',
    statMods: [{ stat: 'car.damageSlowdown', add: -0.5 }],
    hooks: {
      'fare:delivered': (ctx, _ev, stacks) => {
        if (ctx.sense.condition >= BALANCE.carConditionMax) return;
        ctx.repairCar(3 * stacks);
        ctx.playSound('tape');
      },
    },
  },
  {
    id: 'foam_finger',
    name: 'Foam Finger',
    description: 'Points at your next stop. Pick up and drop off from 3 m further away per stack.',
    rarity: 'common',
    tags: ['time'],
    maxStacks: 2,
    icon: '👆',
    statMods: [
      { stat: 'pickup.radius', add: 3 },
      { stat: 'dropoff.radius', add: 3 },
    ],
  },
  {
    id: 'jump_leads',
    name: 'Jump Leads',
    description: 'Ability cooldowns −12% per stack.',
    rarity: 'common',
    tags: ['speed', 'chaos'],
    maxStacks: 3,
    icon: '🔋',
    statMods: [{ stat: 'ability.cooldownMult', mul: -0.12 }],
  },
  {
    id: 'rainbow_tires',
    name: 'Rainbow Tires',
    description: 'Drifting earns +40% style per stack, in every color.',
    rarity: 'common',
    tags: ['style'],
    maxStacks: 2,
    icon: '🌈',
    statMods: [{ stat: 'style.driftMult', mul: 0.4 }],
  },
  {
    id: 'roof_billboard',
    name: 'Rooftop Billboard',
    description: 'Ads pay $1 for every 80 m you drive, per stack.',
    rarity: 'common',
    tags: ['cash'],
    maxStacks: 3,
    icon: '📣',
    onTick: (ctx, dt, stacks) => {
      const dollars = meter(ctx, 'roof_billboard', (ctx.sense.speedKmh / 3.6) * dt, 80 / stacks);
      if (dollars > 0) ctx.addCash(dollars);
    },
  },
  {
    id: 'coin_trail',
    name: 'Coin Trail',
    description: 'Every pickup lays 10 coins along your route, $1 each (+5 coins per stack). Get them all for +3 s.',
    rarity: 'common',
    tags: ['cash', 'time'],
    maxStacks: 3,
    icon: '🪙',
    badge: (left) => (left > 0 ? `${left}` : null),
    hooks: {
      'fare:pickup': (ctx, _ev, stacks) => ctx.world.layCoins(5 + 5 * stacks),
    },
  },
  {
    id: 'cb_radio',
    name: 'CB Radio',
    description: 'Truckers clear the road for you: 20% less traffic per stack.',
    rarity: 'common',
    tags: ['safety'],
    maxStacks: 2,
    icon: '📻',
    statMods: [{ stat: 'traffic.density', mul: -0.2 }],
  },
  {
    id: 'drag_chute',
    name: 'Drag Chute',
    description: 'Braking above 60 km/h is 90% stronger. The parachute helps.',
    rarity: 'common',
    tags: ['handling'],
    maxStacks: 1,
    icon: '🪂',
    liveMods: ({ braking, speedKmh }) =>
      braking && speedKmh > 60 ? [{ stat: 'car.brake', mul: 0.9 }] : null,
  },
];

/** Gear that reacts to how you drive. */
const UNCOMMON_GEAR: PowerDef[] = [
  {
    id: 'bubble_wrap',
    name: 'Bubble Wrap',
    description: 'The first crash after every pickup pops the wrap instead of hurting you.',
    rarity: 'uncommon',
    tags: ['safety'],
    maxStacks: 1,
    icon: '🫧',
    badge: (wrapped) => (wrapped ? '✓' : '✗'),
    onAcquire: (ctx) => ctx.setCounter('bubble_wrap', 1),
    hooks: { 'fare:pickup': (ctx) => ctx.setCounter('bubble_wrap', 1) },
    softenCrash: (ctx, crash) => {
      if (crash.kind === 'landing' || !ctx.counter('bubble_wrap')) return null;
      ctx.setCounter('bubble_wrap', 0);
      ctx.playSound('pop');
      ctx.showPopup('POP! NO HARM DONE', '#b3e5fc');
      return { damage: 0, penalty: 0, shrugOff: true };
    },
  },
  {
    id: 'dashcam',
    name: 'Dashcam Channel',
    description: 'Near misses pay $2, and $1 more for each one within 6 s of the last (up to $8).',
    rarity: 'uncommon',
    tags: ['cash', 'style'],
    maxStacks: 1,
    icon: '📹',
    badge: (streak) => (streak > 1 ? `×${streak}` : null),
    onTick: (ctx, dt) => {
      if (countDown(ctx, 'dashcam:timer', dt)) ctx.setCounter('dashcam', 0);
    },
    hooks: {
      'style:nearMiss': (ctx) => {
        const streak = Math.min(7, ctx.counter('dashcam') + 1);
        ctx.setCounter('dashcam', streak);
        ctx.setCounter('dashcam:timer', 6);
        ctx.addCash(1 + streak);
        ctx.showPopup(streak >= 4 ? `📹 GOING VIRAL +$${1 + streak}` : `📹 +$${1 + streak}`, CASH_GREEN);
      },
    },
  },
  {
    id: 'flint_tires',
    name: 'Flint Tires',
    description: 'Hold a drift to strike blue, orange, then purple sparks. Let go for a 0.6, 1.2 or 2 s boost.',
    rarity: 'uncommon',
    tags: ['speed', 'style'],
    maxStacks: 1,
    icon: '🎇',
    onTick: (ctx, dt) => {
      if (ctx.sense.drifting) {
        const held = ctx.counter('flint_tires:held') + dt;
        ctx.setCounter('flint_tires:held', held);
        ctx.setCounter('flint_tires:slack', 0.35);
        ctx.setCounter('flint_tires', held > 1.4 ? 3 : held > 0.8 ? 2 : held > 0.35 ? 1 : 0);
      } else if (countDown(ctx, 'flint_tires:slack', dt)) {
        const level = ctx.counter('flint_tires');
        ctx.setCounter('flint_tires:held', 0);
        ctx.setCounter('flint_tires', 0);
        if (level === 0) return;
        ctx.surge([0, 0.6, 1.2, 2][level]);
        ctx.showPopup(['', 'SPARK!', 'SUPER SPARK!', 'ULTRA SPARK!'][level], ['', '#4fc3f7', '#ffab40', '#d580ff'][level]);
      }
    },
  },
  {
    id: 'windsock',
    name: 'Windsock',
    description: 'Tuck in behind a car for 1.2 s, then slingshot past it with a 1.5 s boost.',
    rarity: 'uncommon',
    tags: ['speed'],
    maxStacks: 1,
    icon: '🎏',
    badge: (charge) => (charge > 0 ? `${Math.round(charge)}%` : null),
    onTick: (ctx, dt) => {
      if (ctx.counter('windsock:rest') > 0) {
        countDown(ctx, 'windsock:rest', dt);
        return;
      }
      const tuckedIn = ctx.sense.speedKmh > 45 && ctx.world.slipstreamGap() !== null;
      const charge = Math.max(0, ctx.counter('windsock') + (tuckedIn ? dt / 1.2 : -dt) * 100);
      if (charge < 100) {
        ctx.setCounter('windsock', charge);
        return;
      }
      ctx.setCounter('windsock', 0);
      ctx.setCounter('windsock:rest', 3);
      ctx.surge(1.5);
      ctx.playSound('whoosh');
      ctx.showPopup('SLINGSHOT!', '#80d8ff');
    },
  },
  {
    id: 'last_orders_bell',
    name: 'Last Orders Bell',
    description: 'Under 20 s on the clock: +20% top speed, +30% acceleration and +50% cash.',
    rarity: 'uncommon',
    tags: ['time', 'speed', 'cash'],
    maxStacks: 1,
    icon: '🔔',
    badge: (ringing) => (ringing ? 'ON' : null),
    liveMods: (_sense, _stacks, ringing) =>
      ringing
        ? [
            { stat: 'car.topSpeed', mul: 0.2 },
            { stat: 'car.accel', mul: 0.3 },
            { stat: 'score.cashMult', mul: 0.5 },
          ]
        : null,
    onTick: (ctx) => {
      const ringing = ctx.sense.timeLeft < 20 ? 1 : 0;
      if (ringing === ctx.counter('last_orders_bell')) return;
      ctx.setCounter('last_orders_bell', ringing);
      if (!ringing) return;
      ctx.playSound('bell');
      ctx.showPopup('LAST ORDERS!', '#ffd54f', true);
    },
  },
  {
    id: 'storm_umbrella',
    name: 'Storm Umbrella',
    description: 'Rain, rush hour and road works pay +60% cash, and rain is no longer slippery.',
    rarity: 'uncommon',
    tags: ['cash', 'handling'],
    maxStacks: 1,
    minTier: 2,
    icon: '☔',
    badge: (open) => (open ? 'ON' : null),
    onTick: (ctx) => ctx.setCounter('storm_umbrella', ctx.sense.event ? 1 : 0),
    liveMods: ({ event }) => {
      if (!event) return null;
      const cash = { stat: 'score.cashMult', mul: 0.6 } as const;
      return event === 'rain' ? [cash, { stat: 'car.grip', mul: 1 / BALANCE.rainGripMult - 1 }] : [cash];
    },
  },
  {
    id: 'crash_dummy',
    name: 'Crash Test Dummy',
    description: 'Every crash pays $4 of insurance, up to 6 claims per ride.',
    rarity: 'uncommon',
    tags: ['cash', 'chaos'],
    maxStacks: 1,
    icon: '🤕',
    badge: (claims) => `${claims}`,
    onAcquire: (ctx) => ctx.setCounter('crash_dummy', 6),
    hooks: {
      'fare:pickup': (ctx) => ctx.setCounter('crash_dummy', 6),
      'safety:collision': (ctx) => {
        const claims = ctx.counter('crash_dummy');
        if (claims <= 0) return;
        ctx.setCounter('crash_dummy', claims - 1);
        ctx.addCash(4);
        ctx.showPopup('INSURANCE +$4', CASH_GREEN);
      },
    },
  },
  {
    id: 'holiday_luggage',
    name: 'Holiday Luggage',
    description: 'Rides over 1.2 km: +5 s when you pick them up and +50% cash when you deliver.',
    rarity: 'uncommon',
    tags: ['cash', 'time'],
    maxStacks: 1,
    icon: '🧳',
    hooks: {
      'fare:pickup': (ctx, ev) => {
        if (ev.routeLength <= BALANCE.passengerMediumDist) return;
        ctx.setCounter('holiday_luggage', 1);
        ctx.addTime(5, 'Holiday Luggage');
        ctx.showPopup('🧳 LONG HAUL +5s', '#ffcc80');
      },
      'fare:delivered': (ctx, ev) => {
        if (ev.routeLength <= BALANCE.passengerMediumDist) return;
        ctx.setCounter('holiday_luggage', 0);
        const extra = Math.round(ev.cash * 0.5);
        ctx.addCash(extra);
        ctx.showPopup(`🧳 LONG HAUL +$${extra}`, '#ffcc80');
      },
    },
  },
  {
    id: 'five_star_rating',
    name: 'Five-Star Rating',
    description: 'Each A or S grade in a row adds a star worth +8% cash, up to five. Anything less starts over.',
    rarity: 'uncommon',
    tags: ['cash', 'safety'],
    maxStacks: 1,
    icon: '⭐',
    badge: (stars) => (stars > 0 ? `★${stars}` : null),
    liveMods: (_sense, _stacks, stars) => (stars > 0 ? [{ stat: 'score.cashMult', mul: 0.08 * stars }] : null),
    hooks: {
      'fare:delivered': (ctx, ev) => {
        const stars = ctx.counter('five_star_rating');
        const good = ev.grade === 'S' || ev.grade === 'A';
        ctx.setCounter('five_star_rating', good ? Math.min(5, stars + 1) : 0);
        if (good) ctx.showPopup('★'.repeat(Math.min(5, stars + 1)), '#ffd600');
        else if (stars > 0) ctx.showPopup('STARS LOST', '#ff8a80');
      },
    },
  },
  {
    id: 'wrong_way_license',
    name: 'Wrong-Way License',
    description: 'The oncoming lane is yours: +15% top speed and $1 a second while you are in it.',
    rarity: 'uncommon',
    tags: ['speed', 'chaos', 'cash'],
    maxStacks: 1,
    icon: '⛔',
    liveMods: ({ oncoming }) => (oncoming ? [{ stat: 'car.topSpeed', mul: 0.15 }] : null),
    onTick: (ctx, dt) => {
      if (ctx.sense.oncoming && meter(ctx, 'wrong_way_license', dt, 1) > 0) {
        ctx.addCash(1);
        ctx.playSound('coin');
      }
    },
  },
  {
    id: 'fuzzy_dice',
    name: 'Fuzzy Dice',
    description: 'Every draft comes with a free reroll.',
    rarity: 'uncommon',
    tags: [],
    maxStacks: 1,
    icon: '🎲',
    hooks: { 'draft:open': (ctx) => ctx.addDraftRerolls(1) },
  },
  {
    id: 'wind_up_key',
    name: 'Wind-Up Key',
    description: 'The shift clock runs 7% slower per stack.',
    rarity: 'uncommon',
    tags: ['time'],
    maxStacks: 3,
    icon: '🗝️',
    statMods: [{ stat: 'timer.drainRate', mul: -0.07 }],
  },
  {
    id: 'bison_horns',
    name: 'Bison Horns',
    description: 'Ram cars at 70 km/h or more: no damage, no penalty, +$3, and your combo lives on.',
    rarity: 'uncommon',
    tags: ['chaos', 'cash'],
    maxStacks: 1,
    icon: '🦬',
    softenCrash: (ctx, crash) => {
      if (crash.kind !== 'traffic' || crash.speedKmh < 70) return null;
      ctx.world.ramThrough();
      ctx.addCash(3);
      ctx.addStyle(10, 'RAM');
      ctx.setCounter('bison_horns', ctx.counter('bison_horns') + 1);
      return { damage: 0, penalty: 0, shrugOff: true };
    },
  },
  {
    id: 'hamster_drive',
    name: 'Hamster Drive',
    description: 'Above 60 km/h the hamster speeds up: +2% speed every second, up to +24%. A crash stops the wheel.',
    rarity: 'uncommon',
    tags: ['speed'],
    maxStacks: 1,
    icon: '🐹',
    badge: (run) => (run >= 1 ? `+${Math.floor(run)}%` : null),
    liveMods: (_sense, _stacks, run) => {
      const bonus = (Math.floor(run / 2) * 2) / 100;
      return bonus > 0
        ? [
            { stat: 'car.topSpeed', mul: bonus },
            { stat: 'car.accel', mul: bonus },
          ]
        : null;
    },
    onTick: (ctx, dt) => {
      const change = ctx.sense.speedKmh > 60 ? 2 : -6;
      ctx.setCounter('hamster_drive', Math.max(0, Math.min(24, ctx.counter('hamster_drive') + change * dt)));
    },
    hooks: { 'safety:collision': (ctx) => ctx.setCounter('hamster_drive', 0) },
  },
  {
    id: 'garden_gnome',
    name: 'Garden Gnome',
    description: 'Fixes 1% of the car every 2.5 s, unless you crashed in the last 8 s.',
    rarity: 'uncommon',
    tags: ['safety'],
    maxStacks: 1,
    icon: '🍄',
    onTick: (ctx, dt) => {
      const hiding = ctx.counter('garden_gnome:hiding') > 0;
      countDown(ctx, 'garden_gnome:hiding', dt);
      const working = !hiding && ctx.sense.condition < BALANCE.carConditionMax;
      ctx.setCounter('garden_gnome', working ? 1 : 0);
      if (working && meter(ctx, 'garden_gnome:work', dt, 2.5) > 0) ctx.repairCar(1);
    },
    hooks: { 'safety:collision': (ctx) => ctx.setCounter('garden_gnome:hiding', 8) },
  },
  {
    id: 'pinball_bumpers',
    name: 'Pinball Bumpers',
    description: 'Walls bounce you back for $2 and style, without damage or penalty.',
    rarity: 'uncommon',
    tags: ['chaos', 'style'],
    maxStacks: 1,
    icon: '🕹️',
    softenCrash: (ctx, crash) => {
      if (crash.kind !== 'wall') return null;
      ctx.bounceOff();
      ctx.playSound('ding');
      // Leaning on a wall is one long bounce, and pays like one
      if (ctx.counter('pinball_bumpers:rest') <= 0) {
        ctx.addCash(2);
        ctx.addStyle(10, 'BUMPER');
      }
      ctx.setCounter('pinball_bumpers:rest', 2);
      ctx.setCounter('pinball_bumpers', ctx.counter('pinball_bumpers') + 1);
      return { damage: 0, penalty: 0, shrugOff: true };
    },
    onTick: (ctx, dt) => void countDown(ctx, 'pinball_bumpers:rest', dt),
  },
  {
    id: 'spring_fist',
    name: 'Spring Fist',
    description: 'Punches the car you are about to hit out of the way. Reloads in 6 s.',
    rarity: 'uncommon',
    tags: ['chaos', 'safety'],
    maxStacks: 1,
    icon: '👊',
    badge: (reload) => (reload > 0 ? `${Math.ceil(reload)}s` : '✓'),
    onTick: (ctx, dt) => {
      if (ctx.counter('spring_fist') > 0) {
        countDown(ctx, 'spring_fist', dt);
      } else if (ctx.world.punchCarAhead()) {
        ctx.setCounter('spring_fist', 6);
        ctx.playSound('spring');
        ctx.addStyle(15, 'K.O.');
      }
    },
  },
  {
    id: 'kopciuch_stove',
    name: 'Kopciuch Stove',
    description: 'Burns whatever you smash: each bench, bin or lamp gives +8% speed for 6 s, up to 3 at once.',
    rarity: 'uncommon',
    tags: ['speed', 'chaos'],
    maxStacks: 1,
    icon: '♨️',
    badge: (logs) => (logs > 0 ? `+${logs * 8}%` : null),
    liveMods: (_sense, _stacks, logs) =>
      logs > 0
        ? [
            { stat: 'car.topSpeed', mul: 0.08 * logs },
            { stat: 'car.accel', mul: 0.08 * logs },
          ]
        : null,
    onTick: (ctx, dt) => {
      if (countDown(ctx, 'kopciuch_stove:burn', dt)) ctx.setCounter('kopciuch_stove', 0);
    },
    hooks: {
      'style:propSmash': (ctx) => {
        ctx.setCounter('kopciuch_stove', Math.min(3, ctx.counter('kopciuch_stove') + 1));
        ctx.setCounter('kopciuch_stove:burn', 6);
        ctx.showPopup('MORE FUEL!', '#ff9e40');
      },
    },
  },
  {
    id: 'fireworks_rack',
    name: 'Fireworks Rack',
    description: 'An S grade sets them off: +6 s, and every ability is ready again.',
    rarity: 'uncommon',
    tags: ['style', 'time'],
    maxStacks: 1,
    icon: '🎆',
    hooks: {
      'fare:delivered': (ctx, ev) => {
        if (ev.grade !== 'S') return;
        ctx.setCounter('fireworks_rack', ctx.counter('fireworks_rack') + 1);
        ctx.world.fireworks(6);
        ctx.addTime(6, 'Fireworks');
        ctx.rechargeAbilities();
        ctx.showPopup('🎆 FIREWORKS +6s', '#ff80ab', true);
      },
    },
  },
  {
    id: 'one_armed_bandit',
    name: 'One-Armed Bandit',
    description: 'Every delivery pulls the lever: win cash, time, a repair, or the $100 jackpot.',
    rarity: 'uncommon',
    tags: ['cash'],
    maxStacks: 1,
    icon: '🎰',
    onTick: (ctx, dt) => {
      if (countDown(ctx, 'one_armed_bandit:spin', dt)) payOut(ctx);
    },
    hooks: {
      'fare:delivered': (ctx) => {
        // Two drop-offs in quick succession: pay the first one out before the reels spin again
        if (ctx.counter('one_armed_bandit:spin') > 0) payOut(ctx);
        ctx.setCounter('one_armed_bandit', rollBandit(ctx.rng.next()));
        ctx.setCounter('one_armed_bandit:spin', BANDIT_SPIN_SECONDS);
        ctx.playSound('lever');
      },
    },
  },
];

export const BANDIT_SPIN_SECONDS = 1.5;

/** What the reels can stop on; the number is the power's counter. */
export const BANDIT_PRIZES = { lemon: 1, cherry: 2, clock: 3, wrench: 4, seven: 5 } as const;

/** Turns a random number from 0 to 1 into the prize the reels stop on. */
export function rollBandit(roll: number): number {
  if (roll < 0.14) return BANDIT_PRIZES.lemon;
  if (roll < 0.5) return BANDIT_PRIZES.cherry;
  if (roll < 0.75) return BANDIT_PRIZES.clock;
  if (roll < 0.94) return BANDIT_PRIZES.wrench;
  return BANDIT_PRIZES.seven;
}

function payOut(ctx: PowerCtx): void {
  switch (ctx.counter('one_armed_bandit')) {
    case BANDIT_PRIZES.cherry:
      ctx.addCash(8);
      ctx.playSound('cash');
      ctx.showPopup('🍒🍒🍒 +$8', '#ff8a80');
      break;
    case BANDIT_PRIZES.clock:
      ctx.addTime(5, 'One-Armed Bandit');
      ctx.playSound('cash');
      ctx.showPopup('⏰⏰⏰ +5s', '#80d8ff');
      break;
    case BANDIT_PRIZES.wrench:
      ctx.repairCar(12);
      ctx.playSound('cash');
      ctx.showPopup('🔧🔧🔧 +12% REPAIR', '#b0bec5');
      break;
    case BANDIT_PRIZES.seven:
      ctx.addCash(100);
      ctx.playSound('jackpot');
      ctx.showPopup('7️⃣7️⃣7️⃣ JACKPOT +$100', '#ffd600', true);
      break;
    default:
      ctx.showPopup('🍋🍋🍋 NOTHING', '#cfd8dc');
  }
}

/** Gear a whole shift can be built around. */
const RARE_GEAR: PowerDef[] = [
  {
    id: 'disco_ball',
    name: 'Disco Ball',
    description: 'Style combos last three times longer and climb to ×5.',
    rarity: 'rare',
    tags: ['style'],
    maxStacks: 1,
    icon: '🪩',
  },
  {
    id: 'moon_springs',
    name: 'Moon Springs',
    description: 'Half the gravity in the air, and landings never hurt.',
    rarity: 'rare',
    tags: ['style'],
    maxStacks: 1,
    icon: '🌙',
    statMods: [{ stat: 'car.airGravity', mul: -0.5 }],
    softenCrash: (_ctx, crash) =>
      crash.kind === 'landing' ? { damage: 0, penalty: 0, shrugOff: true } : null,
  },
  {
    id: 'duck_squad',
    name: 'Duck Squad',
    description: 'Every delivery adds a duck to your convoy, worth +4% cash, up to 8. A crash loses the last one.',
    rarity: 'rare',
    tags: ['cash', 'safety'],
    maxStacks: 1,
    icon: '🦆',
    badge: (ducks) => `×${ducks}`,
    onAcquire: (ctx) => ctx.setCounter('duck_squad', 1),
    liveMods: (_sense, _stacks, ducks) => (ducks > 0 ? [{ stat: 'score.cashMult', mul: 0.04 * ducks }] : null),
    hooks: {
      'fare:delivered': (ctx) => {
        const ducks = ctx.counter('duck_squad');
        if (ducks >= 8) return;
        ctx.setCounter('duck_squad', ducks + 1);
        ctx.playSound('quack');
      },
      'safety:collision': (ctx) => {
        const ducks = ctx.counter('duck_squad');
        if (ducks <= 0) return;
        ctx.setCounter('duck_squad', ducks - 1);
        ctx.playSound('quack');
        ctx.showPopup('DUCK DOWN!', '#ffeb3b');
      },
    },
  },
  {
    id: 'golden_ticket',
    name: 'Golden Ticket',
    description: 'Your next 3 drafts hold nothing but rare and legendary cards.',
    rarity: 'rare',
    tags: [],
    maxStacks: 1,
    icon: '🎫',
    badge: (drafts) => (drafts > 0 ? `${drafts}` : null),
    onAcquire: (ctx) => ctx.setCounter('golden_ticket', 3),
  },
  {
    id: 'ejector_seat',
    name: 'Ejector Seat',
    description: 'Drop off at any speed. Your passenger takes the parachute.',
    rarity: 'rare',
    tags: ['time', 'chaos'],
    maxStacks: 1,
    icon: '💺',
  },
  {
    id: 'tractor_beam',
    name: 'Tractor Beam',
    description: 'Pick up at any speed, from up to 14 m away.',
    rarity: 'rare',
    tags: ['time', 'chaos'],
    maxStacks: 1,
    icon: '🛸',
    statMods: [{ stat: 'pickup.radius', add: 8 }],
  },
  {
    id: 'newtons_cradle',
    name: "Newton's Cradle",
    description: 'Using an ability has a 35% chance to make all of them ready again.',
    rarity: 'rare',
    tags: ['chaos', 'speed'],
    maxStacks: 1,
    icon: '🔁',
    hooks: {
      'power:activated': (ctx) => {
        ctx.setCounter('newtons_cradle', ctx.counter('newtons_cradle') + 1);
        if (!ctx.rng.chance(0.35)) return;
        ctx.rechargeAbilities();
        ctx.playSound('ding');
        ctx.showPopup('ONE MORE TIME!', '#b2ebf2');
      },
    },
  },
  {
    id: 'tesla_coil',
    name: 'Tesla Coil',
    description: 'Every 4 s lightning throws the nearest car within 16 m aside: +$2 and style.',
    rarity: 'rare',
    tags: ['chaos'],
    maxStacks: 1,
    icon: '🌩️',
    onTick: (ctx, dt) => {
      const charge = ctx.counter('tesla_coil') + dt;
      if (charge < 4) {
        ctx.setCounter('tesla_coil', charge);
        return;
      }
      ctx.setCounter('tesla_coil', 4);
      if (!ctx.world.zapNearestCar(16)) return;
      ctx.setCounter('tesla_coil', 0);
      ctx.playSound('zap');
      ctx.addCash(2);
      ctx.addStyle(10, 'ZAP');
    },
  },
  {
    id: 'time_gates',
    name: 'Time Gates',
    description: 'Two gates stand on the way to every stop: +2 s and a short boost each.',
    rarity: 'rare',
    tags: ['time', 'speed'],
    maxStacks: 1,
    icon: '⛩️',
    badge: (left) => (left > 0 ? `${left}` : null),
    hooks: { 'fare:pickup': (ctx) => ctx.world.layGates(2) },
  },
  {
    id: 'mystery_crate',
    name: 'Mystery Crate',
    description: 'Opens at once: two random powers. No refunds.',
    rarity: 'rare',
    tags: ['chaos'],
    maxStacks: 1,
    icon: '🎁',
    onAcquire: (ctx) => {
      for (const found of ctx.grantRandomPowers(2)) {
        ctx.showPopup(`${found.icon} ${found.name.toUpperCase()}!`, '#ffcc00');
      }
    },
  },
  {
    id: 'mini_raxi',
    name: 'Mini Raxi',
    description: 'A tiny taxi follows you with fares of its own: every delivery pays 35% again.',
    rarity: 'legendary',
    tags: ['cash'],
    maxStacks: 1,
    icon: '🚕',
    hooks: {
      'fare:delivered': (ctx, ev) => {
        const share = Math.round(ev.cash * 0.35);
        if (share <= 0) return;
        ctx.addCash(share);
        ctx.setCounter('mini_raxi', ctx.counter('mini_raxi') + 1);
        ctx.showPopup(`🚕 MINI RAXI +$${share}`, '#ffd600');
      },
    },
  },
];

export const GEAR_POWERS: PowerDef[] = [...COMMON_GEAR, ...UNCOMMON_GEAR, ...RARE_GEAR];
