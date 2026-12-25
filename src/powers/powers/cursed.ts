import { t } from '../../i18n';
import { PowerDef } from '../PowerTypes';

/**
 * Cursed ("Devil's Deal") powers (§10.3 #30-32).
 * Upside and `curse` downside are strictly separated so Garage Cleanse disables only `curse`.
 */
export const CURSED_POWERS: PowerDef[] = [
  {
    id: 'glass_cannon',
    name: 'Glass Cannon Engine',
    description: '+25% top speed & acceleration.',
    rarity: 'cursed',
    tags: ['speed', 'chaos'],
    builds: ['flat', 'devil'],
    role: 'fuel',
    maxStacks: 1,
    minTier: 2,
    icon: '💀',
    statMods: [
      { stat: 'car.topSpeed', mul: 0.25 },
      { stat: 'car.accel', mul: 0.25 },
    ],
    curse: {
      description: 'CURSE: Every crash costs 2 s of timer and +50% car damage taken.',
      statMods: [{ stat: 'car.damageTaken', mul: 0.5 }],
      hooks: {
        'safety:collision': (ctx, ev) => {
          if (ev.kind === 'traffic' || ev.kind === 'wall') {
            const seconds = 2 * ctx.curseBite;
            ctx.subtractTime(seconds);
            ctx.showPopup(t('GLASS CANNON −{seconds}s!', { seconds }), '#ff3d00');
          }
        },
      },
    },
  },
  {
    id: 'daredevil_license',
    name: 'Daredevil License',
    description: 'Style points ×2 and style weight +0.3 for all passengers.',
    rarity: 'cursed',
    tags: ['style', 'chaos'],
    builds: ['sideways', 'air', 'devil'],
    role: 'fuel',
    maxStacks: 1,
    minTier: 2,
    icon: '😈',
    statMods: [{ stat: 'style.mult', mul: 1.0 }],
    curse: {
      description: 'CURSE: Safety rating is always 0.',
    },
  },
  {
    id: 'lone_wolf',
    name: 'Lone Wolf',
    description: 'Pickup & delivery time bonuses +30%.',
    rarity: 'cursed',
    tags: ['time'],
    builds: ['devil'],
    role: 'fuel',
    maxStacks: 1,
    minTier: 2,
    icon: '🐺',
    statMods: [
      { stat: 'timer.pickupMult', mul: 0.3 },
      { stat: 'timer.deliveryMult', mul: 0.3 },
    ],
    curse: {
      description: 'CURSE: Minimap is disabled for the rest of the shift.',
    },
  },
  {
    id: 'loan_shark',
    name: 'Loan Shark',
    description: '$250 in your wallet, right now.',
    rarity: 'cursed',
    tags: ['cash'],
    builds: ['wallet', 'devil'],
    role: 'fuel',
    maxStacks: 1,
    minTier: 2,
    icon: '🦈',
    onAcquire: (ctx) => ctx.lendCash(250),
    curse: {
      description: 'CURSE: The shark bites off 20% of every delivery.',
      hooks: {
        'fare:delivered': (ctx, ev) => {
          const bite = ctx.takeCash(ev.cash * 0.2 * ctx.curseBite);
          if (bite <= 0) return;
          ctx.setCounter('loan_shark', ctx.counter('loan_shark') + 1);
          ctx.playSound('chomp');
          ctx.showPopup(`🦈 −$${bite}`, '#90a4ae');
        },
      },
    },
  },
  {
    id: 'vampire_cab',
    name: 'Vampire Cab',
    description: 'Every near miss gives +1.2 s and repairs 1% of the car.',
    rarity: 'cursed',
    tags: ['time', 'style'],
    builds: ['shave', 'devil'],
    role: 'payoff',
    maxStacks: 1,
    minTier: 2,
    icon: '🦇',
    hooks: {
      'style:nearMiss': (ctx) => {
        ctx.addTime(1.2, 'Vampire Cab');
        ctx.repairCar(1);
        ctx.setCounter('vampire_cab', ctx.counter('vampire_cab') + 1);
      },
    },
    curse: {
      description: 'CURSE: Pickups give 40% less time.',
      statMods: [{ stat: 'timer.pickupMult', mul: -0.4 }],
    },
  },
  {
    id: 'brick_on_pedal',
    name: 'Brick on the Pedal',
    description: '+20% top speed and +40% acceleration.',
    rarity: 'cursed',
    tags: ['speed', 'chaos'],
    builds: ['flat', 'devil'],
    role: 'fuel',
    maxStacks: 1,
    minTier: 2,
    icon: '🧱',
    statMods: [
      { stat: 'car.topSpeed', mul: 0.2 },
      { stat: 'car.accel', mul: 0.4 },
    ],
    curse: {
      description: 'CURSE: The throttle is stuck. Brake to stop!',
    },
  },
  {
    id: 'fake_mustache',
    name: 'Fake Mustache',
    description: '+35% cash from every delivery.',
    rarity: 'cursed',
    tags: ['cash', 'chaos'],
    builds: ['wallet', 'devil'],
    role: 'payoff',
    maxStacks: 1,
    minTier: 2,
    icon: '🥸',
    statMods: [{ stat: 'score.cashMult', mul: 0.35 }],
    curse: {
      description: 'CURSE: No license! Passing a police car above 70 km/h costs a $12 fine.',
      onTick: (ctx, dt) => {
        const wait = ctx.counter('fake_mustache:wait');
        if (wait > 0) {
          ctx.setCounter('fake_mustache:wait', wait - dt);
          return;
        }
        if (ctx.sense.speedKmh <= 70 || !ctx.world.policeNearby(14)) return;
        ctx.setCounter('fake_mustache:wait', 5);
        ctx.setCounter('fake_mustache', ctx.counter('fake_mustache') + 1);
        const fine = ctx.takeCash(12 * ctx.curseBite);
        ctx.playSound('alarm');
        ctx.showPopup(fine > 0 ? t('👮 FINE −${fine}', { fine }) : t('👮 JUST A WARNING'), '#ff5252');
      },
    },
  },
  {
    id: 'ticking_bomb',
    name: 'Ticking Bomb',
    description: '+60% cash from every delivery.',
    rarity: 'cursed',
    tags: ['cash', 'time'],
    builds: ['last', 'devil', 'flat'],
    role: 'payoff',
    maxStacks: 1,
    minTier: 2,
    icon: '💣',
    badge: (fuse) => (fuse > 0 ? `${Math.max(0, 100 - fuse)}%` : null),
    statMods: [{ stat: 'score.cashMult', mul: 0.6 }],
    curse: {
      description: 'CURSE: Every ride is on a fuse. A quarter over par time it blows: −15% condition, −5 s.',
      onTick: (ctx) => {
        const { fares, parUsed } = ctx.sense;
        const burnt = fares > 0 ? Math.min(100, Math.floor((parUsed / BOMB_FUSE) * 100)) : 0;
        const before = ctx.counter('ticking_bomb');
        // Negative: it already went off on this ride
        if (before < 0) {
          if (burnt < 100) ctx.setCounter('ticking_bomb', burnt);
          return;
        }
        if (burnt < 100) {
          ctx.setCounter('ticking_bomb', burnt);
          return;
        }
        ctx.setCounter('ticking_bomb', -1);
        ctx.world.bombBlast();
        ctx.playSound('boom');
        ctx.damageCar(15 * ctx.curseBite);
        const seconds = 5 * ctx.curseBite;
        ctx.subtractTime(seconds);
        ctx.showPopup(t('💥 BOOM! −{seconds}s', { seconds }), '#ff3d00', true);
      },
    },
  },
];

/** Share of par time after which the bomb goes off. */
export const BOMB_FUSE = 1.25;
