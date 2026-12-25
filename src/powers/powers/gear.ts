import { t } from '../../i18n';
import { BALANCE } from '../../core/config/balance';
import { PowerCtx, PowerDef } from '../PowerTypes';
import { CASH_GREEN, countDown, faster, meter } from './helpers';

/** The Kopciuch Stove gets something to burn. */
function stoke(ctx: PowerCtx): void {
  ctx.setCounter('kopciuch_stove', Math.min(3, ctx.counter('kopciuch_stove') + 1));
  ctx.setCounter('kopciuch_stove:burn', 6);
  ctx.showPopup(t('MORE FUEL!'), '#ff9e40');
}

/** Simple gear bolted onto the taxi. */
const COMMON_GEAR: PowerDef[] = [
  {
    id: 'barn_door_spoiler',
    name: 'Barn Door Spoiler',
    description: '+7% steering per stack, and up to +15% grip the faster you go.',
    rarity: 'common',
    tags: ['handling'],
    builds: ['sideways', 'flat'],
    role: 'fuel',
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
    builds: ['wallet'],
    role: 'payoff',
    starter: true,
    maxStacks: 3,
    icon: '🐷',
    hooks: {
      'fare:delivered': (ctx, _ev, stacks) => {
        const interest = Math.round(Math.min(15, ctx.sense.wallet * 0.05) * stacks);
        if (interest <= 0) return;
        ctx.addCash(interest);
        ctx.showPopup(t('🐷 INTEREST +${interest}', { interest }), '#ff9ec4');
      },
    },
  },
  {
    id: 'duct_tape',
    name: 'Duct Tape',
    description: 'Damage slows you down 50% less per stack, and every delivery tapes 3% back together.',
    rarity: 'common',
    tags: ['safety'],
    builds: ['wreck'],
    role: 'tool',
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
    builds: ['house'],
    role: 'fuel',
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
    builds: ['button', 'air'],
    role: 'fuel',
    maxStacks: 3,
    icon: '🔋',
    statMods: [{ stat: 'ability.cooldownMult', mul: -0.12 }],
  },
  {
    id: 'rainbow_tires',
    name: 'Rainbow Tires',
    description: 'Heat builds 25% faster per stack, and drifting earns +40% style.',
    rarity: 'common',
    tags: ['style'],
    builds: ['sideways'],
    role: 'fuel',
    keywords: ['heat'],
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
    builds: ['wallet', 'flat'],
    role: 'fuel',
    starter: true,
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
    builds: ['wallet'],
    role: 'fuel',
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
    builds: ['gloves'],
    role: 'tool',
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
    builds: ['flat'],
    role: 'tool',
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
    description: '+1 Wrap at every pickup. A Wrap that pops also fixes 2% of the car.',
    rarity: 'uncommon',
    tags: ['safety'],
    builds: ['gloves'],
    role: 'fuel',
    starter: true,
    keywords: ['wrap'],
    maxStacks: 1,
    icon: '🫧',
    hooks: { 'wrap:pop': (ctx) => ctx.repairCar(2) },
  },
  {
    id: 'dashcam',
    name: 'Dashcam Channel',
    description: 'A near miss pays $1, and $1 more for every 2 Nerve.',
    rarity: 'uncommon',
    tags: ['cash', 'style'],
    builds: ['shave'],
    role: 'payoff',
    starter: true,
    keywords: ['nerve'],
    maxStacks: 1,
    icon: '📹',
    hooks: {
      'style:nearMiss': (ctx) => {
        const viewers = Math.floor(ctx.counter('nerve') / 2);
        ctx.setCounter('dashcam', viewers);
        ctx.addCash(1 + viewers);
        ctx.showPopup(viewers >= 4 ? t('📹 GOING VIRAL +${viewers}', { viewers: 1 + viewers }) : `📹 +$${1 + viewers}`, CASH_GREEN);
      },
    },
  },
  {
    id: 'flint_tires',
    name: 'Flint Tires',
    description: 'End a drift for a boost of 0.2 s per Heat.',
    rarity: 'uncommon',
    tags: ['speed', 'style'],
    builds: ['sideways', 'flat'],
    role: 'payoff',
    starter: true,
    keywords: ['heat'],
    maxStacks: 1,
    icon: '🎇',
    onTick: (ctx, dt) => {
      const heat = ctx.counter('heat');
      if (ctx.sense.drifting) {
        ctx.setCounter('flint_tires:held', ctx.counter('flint_tires:held') + dt);
        ctx.setCounter('flint_tires:slack', 0.35);
        // The colour of the sparks: blue, orange, then purple
        ctx.setCounter('flint_tires', heat >= 10 ? 3 : heat >= 5 ? 2 : heat >= 1 ? 1 : 0);
      } else if (countDown(ctx, 'flint_tires:slack', dt)) {
        const held = ctx.counter('flint_tires:held');
        const level = ctx.counter('flint_tires');
        ctx.setCounter('flint_tires:held', 0);
        ctx.setCounter('flint_tires', 0);
        if (held < 0.6 || heat < 1) return;
        ctx.surge(0.2 * heat);
        ctx.showPopup(['', t('SPARK!'), t('SUPER SPARK!'), t('ULTRA SPARK!')][level], ['', '#4fc3f7', '#ffab40', '#d580ff'][level]);
      }
    },
  },
  {
    id: 'windsock',
    name: 'Windsock',
    description: 'Tuck in behind a car for 1.2 s, then slingshot past it with a 1.5 s boost.',
    rarity: 'uncommon',
    tags: ['speed'],
    builds: ['shave', 'flat'],
    role: 'fuel',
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
      ctx.showPopup(t('SLINGSHOT!'), '#80d8ff');
    },
  },
  {
    id: 'last_orders_bell',
    name: 'Last Orders Bell',
    description: 'Under 20 s on the clock: +20% top speed, +30% acceleration and +50% cash.',
    rarity: 'uncommon',
    tags: ['time', 'speed', 'cash'],
    builds: ['last'],
    role: 'payoff',
    starter: true,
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
      ctx.showPopup(t('LAST ORDERS!'), '#ffd54f', true);
    },
  },
  {
    id: 'storm_umbrella',
    name: 'Storm Umbrella',
    description: 'Rain, rush hour and road works pay +60% cash, and rain is no longer slippery.',
    rarity: 'uncommon',
    tags: ['cash', 'handling'],
    role: 'tool',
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
    description: 'Every wreck pays $1 more, and another $1 for every 40 Scrap, up to $4.',
    rarity: 'uncommon',
    tags: ['cash', 'chaos'],
    builds: ['wreck'],
    role: 'payoff',
    starter: true,
    keywords: ['scrap'],
    maxStacks: 1,
    icon: '🤕',
    badge: (pay) => (pay > 0 ? `$${pay}` : null),
    hooks: {
      'car:wrecked': (ctx) => {
        const pay = Math.min(4, 1 + Math.floor(ctx.counter('scrap') / 40));
        ctx.setCounter('crash_dummy', pay);
        ctx.addCash(pay);
      },
    },
  },
  {
    id: 'holiday_luggage',
    name: 'Holiday Luggage',
    description: 'Rides over 1.2 km: +5 s when you pick them up and +50% cash when you deliver.',
    rarity: 'uncommon',
    tags: ['cash', 'time'],
    builds: ['house'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🧳',
    hooks: {
      'fare:pickup': (ctx, ev) => {
        if (ev.routeLength <= BALANCE.passengerMediumDist) return;
        ctx.setCounter('holiday_luggage', 1);
        const seconds = ctx.addTime(5, 'Holiday Luggage');
        ctx.showPopup(t('🧳 LONG HAUL +{seconds}s', { seconds: seconds.toFixed(1) }), '#ffcc80');
      },
      'fare:delivered': (ctx, ev) => {
        if (ev.routeLength <= BALANCE.passengerMediumDist) return;
        ctx.setCounter('holiday_luggage', 0);
        const extra = Math.round(ev.cash * 0.5);
        ctx.addCash(extra);
        ctx.showPopup(t('🧳 LONG HAUL +${extra}', { extra }), '#ffcc80');
      },
    },
  },
  {
    id: 'five_star_rating',
    name: 'Five-Star Rating',
    description: 'Each A or S grade in a row adds a star worth +8% cash, up to ten. A lower grade costs two.',
    rarity: 'uncommon',
    tags: ['cash', 'safety'],
    builds: ['gloves'],
    role: 'payoff',
    starter: true,
    maxStacks: 1,
    icon: '⭐',
    badge: (stars) => (stars > 0 ? `★${stars}` : null),
    atDropoff: ({ counter }) => 1 + 0.08 * counter('five_star_rating'),
    hooks: {
      'fare:delivered': (ctx, ev) => {
        const before = ctx.counter('five_star_rating');
        const good = ev.grade === 'S' || ev.grade === 'A';
        const stars = good ? Math.min(10, before + 1) : Math.max(0, before - 2);
        ctx.setCounter('five_star_rating', stars);
        if (good) ctx.showPopup('★'.repeat(stars), '#ffd600');
        else if (before > 0) ctx.showPopup(t('STARS LOST'), '#ff8a80');
      },
    },
  },
  {
    id: 'wrong_way_license',
    name: 'Wrong-Way License',
    description: 'In the oncoming lane: +15% speed and acceleration, $1 a second, and near misses give 2 Nerve.',
    rarity: 'uncommon',
    tags: ['speed', 'chaos', 'cash'],
    builds: ['shave', 'flat'],
    role: 'fuel',
    starter: true,
    keywords: ['nerve'],
    maxStacks: 1,
    icon: '⛔',
    liveMods: ({ oncoming }) => (oncoming ? faster(0.15) : null),
    hooks: {
      'style:nearMiss': (ctx) => {
        if (ctx.sense.oncoming) ctx.gain('nerve', 1);
      },
    },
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
    role: 'tool',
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
    builds: ['last'],
    role: 'fuel',
    maxStacks: 3,
    icon: '🗝️',
    statMods: [{ stat: 'timer.drainRate', mul: -0.07 }],
  },
  {
    id: 'bison_horns',
    name: 'Bison Horns',
    description: 'Ram cars at 70 km/h or more: no damage, no penalty, and your combo lives on.',
    rarity: 'uncommon',
    tags: ['chaos', 'cash'],
    builds: ['wreck'],
    role: 'fuel',
    starter: true,
    keywords: ['scrap'],
    maxStacks: 1,
    icon: '🦬',
    softenCrash: (ctx, crash) => {
      if (crash.kind !== 'traffic' || crash.speedKmh < 70) return null;
      ctx.world.ramThrough();
      ctx.addStyle(10, t('RAM'));
      ctx.setCounter('bison_horns', ctx.counter('bison_horns') + 1);
      return { damage: 0, penalty: 0, shrugOff: true };
    },
  },
  {
    id: 'hamster_drive',
    name: 'Hamster Drive',
    description: '+2% speed and acceleration for each Momentum.',
    rarity: 'uncommon',
    tags: ['speed'],
    builds: ['flat'],
    role: 'payoff',
    starter: true,
    keywords: ['momentum'],
    maxStacks: 1,
    icon: '🐹',
    badge: (run) => (run >= 1 ? `+${Math.floor(run)}%` : null),
    liveMods: (_sense, _stacks, run) => (run >= 1 ? faster(run / 100) : null),
    onTick: (ctx) => ctx.setCounter('hamster_drive', 2 * Math.floor(ctx.counter('momentum'))),
  },
  {
    id: 'garden_gnome',
    name: 'Garden Gnome',
    description: 'Fixes 1% of the car every 2.5 s, and adds 1 Wrap every 20 s.',
    rarity: 'uncommon',
    tags: ['safety'],
    builds: ['gloves', 'wreck'],
    role: 'fuel',
    keywords: ['wrap'],
    maxStacks: 1,
    icon: '🍄',
    onTick: (ctx, dt) => {
      if (meter(ctx, 'garden_gnome:wrap', dt, 20) > 0) ctx.gain('wrap', 1);
      const working = ctx.sense.condition < BALANCE.carConditionMax;
      ctx.setCounter('garden_gnome', working ? 1 : 0);
      if (working && meter(ctx, 'garden_gnome:work', dt, 2.5) > 0) ctx.repairCar(1);
    },
  },
  {
    id: 'pinball_bumpers',
    name: 'Pinball Bumpers',
    description: 'Walls bounce you back without damage or penalty, and shake 1 Scrap loose.',
    rarity: 'uncommon',
    tags: ['chaos', 'style'],
    builds: ['wreck'],
    role: 'fuel',
    keywords: ['scrap'],
    maxStacks: 1,
    icon: '🕹️',
    softenCrash: (ctx, crash) => {
      if (crash.kind !== 'wall') return null;
      ctx.bounceOff();
      ctx.playSound('ding');
      // Leaning on a wall is one long bounce, and shakes loose no more than one
      if (ctx.counter('pinball_bumpers:rest') <= 0) {
        ctx.gain('scrap', 1);
        ctx.addStyle(10, t('BUMPER'));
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
    description: 'Punches the car you are about to hit out of the way. Reloads in 6 s, and 1 s sooner with every wreck.',
    rarity: 'uncommon',
    tags: ['chaos', 'safety'],
    builds: ['wreck'],
    role: 'fuel',
    maxStacks: 1,
    icon: '👊',
    badge: (reload) => (reload > 0 ? `${Math.ceil(reload)}s` : '✓'),
    hooks: {
      'car:wrecked': (ctx) => {
        const reload = ctx.counter('spring_fist');
        if (reload > 0) ctx.setCounter('spring_fist', Math.max(0.1, reload - 1));
      },
    },
    onTick: (ctx, dt) => {
      if (ctx.counter('spring_fist') > 0) {
        countDown(ctx, 'spring_fist', dt);
      } else if (ctx.world.punchCarAhead()) {
        ctx.setCounter('spring_fist', 6);
        ctx.playSound('spring');
        ctx.addStyle(15, t('K.O.'));
      }
    },
  },
  {
    id: 'kopciuch_stove',
    name: 'Kopciuch Stove',
    description: 'Burns whatever you smash, cars too: +8% speed and acceleration for 6 s, up to 3 at once.',
    rarity: 'uncommon',
    tags: ['speed', 'chaos'],
    builds: ['wreck', 'flat'],
    role: 'payoff',
    maxStacks: 1,
    icon: '♨️',
    badge: (logs) => (logs > 0 ? `+${logs * 8}%` : null),
    liveMods: (_sense, _stacks, logs) =>
      logs > 0
        ? faster(0.08 * logs)
        : null,
    onTick: (ctx, dt) => {
      if (countDown(ctx, 'kopciuch_stove:burn', dt)) ctx.setCounter('kopciuch_stove', 0);
    },
    hooks: {
      'style:propSmash': stoke,
      'car:wrecked': stoke,
    },
  },
  {
    id: 'fireworks_rack',
    name: 'Fireworks Rack',
    description: 'An S grade sets them off: +6 s, and every ability is ready again.',
    rarity: 'uncommon',
    tags: ['style', 'time'],
    builds: ['button', 'gloves'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🎆',
    hooks: {
      'fare:delivered': (ctx, ev) => {
        if (ev.grade !== 'S') return;
        ctx.setCounter('fireworks_rack', ctx.counter('fireworks_rack') + 1);
        ctx.world.fireworks(6);
        const seconds = ctx.addTime(6, 'Fireworks');
        ctx.rechargeAbilities();
        ctx.showPopup(t('🎆 FIREWORKS +{seconds}s', { seconds: seconds.toFixed(1) }), '#ff80ab', true);
      },
    },
  },
  {
    id: 'one_armed_bandit',
    name: 'One-Armed Bandit',
    description: 'Every delivery pulls the lever: win cash, time, a repair, or the $100 jackpot.',
    rarity: 'uncommon',
    tags: ['cash'],
    builds: ['wallet'],
    role: 'fuel',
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
      ctx.showPopup(`⏰⏰⏰ +${ctx.addTime(5, 'One-Armed Bandit').toFixed(1)}s`, '#80d8ff');
      ctx.playSound('cash');
      break;
    case BANDIT_PRIZES.wrench:
      ctx.repairCar(12);
      ctx.playSound('cash');
      ctx.showPopup(t('🔧🔧🔧 +12% REPAIR'), '#b0bec5');
      break;
    case BANDIT_PRIZES.seven:
      ctx.addCash(100);
      ctx.playSound('jackpot');
      ctx.showPopup(t('7️⃣7️⃣7️⃣ JACKPOT +$100'), '#ffd600', true);
      break;
    default:
      ctx.showPopup(t('🍋🍋🍋 NOTHING'), '#cfd8dc');
  }
}

/** Gear a whole shift can be built around. */
const RARE_GEAR: PowerDef[] = [
  {
    id: 'disco_ball',
    name: 'Disco Ball',
    description: 'Style combos last three times longer and climb to ×5. Heat and Momentum fade three times slower.',
    rarity: 'rare',
    tags: ['style'],
    builds: ['sideways', 'air', 'shave', 'flat'],
    role: 'booster',
    maxStacks: 1,
    icon: '🪩',
  },
  {
    id: 'moon_springs',
    name: 'Moon Springs',
    description: 'Half the gravity in the air, and landings never hurt.',
    rarity: 'rare',
    tags: ['style'],
    builds: ['air'],
    role: 'booster',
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
    builds: ['gloves'],
    role: 'payoff',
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
        ctx.showPopup(t('DUCK DOWN!'), '#ffeb3b');
      },
    },
  },
  {
    id: 'golden_ticket',
    name: 'Golden Ticket',
    description: 'Your next 3 drafts hold nothing but rare and legendary cards.',
    rarity: 'rare',
    tags: [],
    role: 'tool',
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
    builds: ['flat', 'house'],
    role: 'booster',
    maxStacks: 1,
    icon: '💺',
  },
  {
    id: 'tractor_beam',
    name: 'Tractor Beam',
    description: 'Pick up at any speed, from up to 14 m away.',
    rarity: 'rare',
    tags: ['time', 'chaos'],
    builds: ['flat', 'house'],
    role: 'booster',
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
    builds: ['button'],
    role: 'booster',
    maxStacks: 1,
    icon: '🔁',
    hooks: {
      'power:activated': (ctx) => {
        ctx.setCounter('newtons_cradle', ctx.counter('newtons_cradle') + 1);
        if (!ctx.rng.chance(0.35)) return;
        ctx.rechargeAbilities();
        ctx.playSound('ding');
        ctx.showPopup(t('ONE MORE TIME!'), '#b2ebf2');
      },
    },
  },
  {
    id: 'tesla_coil',
    name: 'Tesla Coil',
    description: 'Every 4 s lightning wrecks the nearest car within 16 m. Every 25 Scrap makes it 0.25 s faster, down to 3 s.',
    rarity: 'rare',
    tags: ['chaos'],
    builds: ['wreck'],
    role: 'fuel',
    keywords: ['scrap'],
    maxStacks: 1,
    icon: '🌩️',
    onTick: (ctx, dt) => {
      // Counts to 4 however fast it loads
      const seconds = Math.max(3, 4 - 0.25 * Math.floor(ctx.counter('scrap') / 25));
      const charge = ctx.counter('tesla_coil') + (dt * 4) / seconds;
      if (charge < 4) {
        ctx.setCounter('tesla_coil', charge);
        return;
      }
      ctx.setCounter('tesla_coil', 4);
      if (!ctx.world.zapNearestCar(16)) return;
      ctx.setCounter('tesla_coil', 0);
      ctx.playSound('zap');
      ctx.addStyle(10, t('ZAP'));
    },
  },
  {
    id: 'time_gates',
    name: 'Time Gates',
    description: 'Two gates on the way to every stop: +2 s, a short boost and 3 Momentum each.',
    rarity: 'rare',
    tags: ['time', 'speed'],
    builds: ['flat'],
    role: 'fuel',
    keywords: ['momentum'],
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
    role: 'tool',
    maxStacks: 1,
    icon: '🎁',
    onAcquire: (ctx) => {
      for (const found of ctx.grantRandomPowers(2)) {
        ctx.showPopup(`${found.icon} ${t(found.name).toUpperCase()}!`, '#ffcc00');
      }
    },
  },
  {
    id: 'mini_raxi',
    name: 'Mini Raxi',
    description: 'A tiny taxi follows you with fares of its own: every delivery pays 35% again.',
    rarity: 'legendary',
    tags: ['cash'],
    builds: ['wallet', 'house'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🚕',
    hooks: {
      'fare:delivered': (ctx, ev) => {
        const share = Math.round(ev.cash * 0.35);
        if (share <= 0) return;
        ctx.addCash(share);
        ctx.setCounter('mini_raxi', ctx.counter('mini_raxi') + 1);
        ctx.showPopup(t('🚕 MINI RAXI +${share}', { share }), '#ffd600');
      },
    },
  },
];

export const GEAR_POWERS: PowerDef[] = [...COMMON_GEAR, ...UNCOMMON_GEAR, ...RARE_GEAR];
