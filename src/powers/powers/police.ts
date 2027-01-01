import { t } from '../../i18n';
import { PowerDef } from '../PowerTypes';
import { CASH_GREEN, faster, meter } from './helpers';

const POLICE_BLUE = '#82b1ff';
const POSTER_CASH = 0.4;
const GETAWAY_CASH = 40;
const FILM_CASH = 3;

/** For those the police are after. They buy a head start or make a chase pay, but none of them ends one. */
export const POLICE_POWERS: PowerDef[] = [
  {
    id: 'police_scanner',
    name: 'Police Scanner',
    description:
      'Every patrol car in town shows on the minimap, and patrols notice you speeding from 25% less far per stack.',
    rarity: 'common',
    tags: ['safety'],
    builds: ['wanted'],
    role: 'tool',
    starter: true,
    maxStacks: 2,
    icon: '📡',
    statMods: [{ stat: 'police.notice', mul: -0.25 }],
  },
  {
    id: 'uncle_in_uniform',
    name: 'Uncle in Uniform',
    description: 'He knows someone at the station: fines are 30% lower per stack.',
    rarity: 'common',
    tags: ['cash', 'safety'],
    builds: ['wanted', 'wallet'],
    role: 'tool',
    maxStacks: 2,
    icon: '👮',
    statMods: [{ stat: 'police.fine', mul: -0.3 }],
  },
  {
    id: 'fake_plates',
    name: 'Fake Plates',
    description: 'Once you are out of sight, the police give up 30% sooner.',
    rarity: 'uncommon',
    tags: ['safety'],
    builds: ['wanted'],
    role: 'booster',
    maxStacks: 1,
    icon: '🔁',
    statMods: [{ stat: 'police.patience', mul: -0.3 }],
  },
  {
    id: 'smoke_screen',
    name: 'Smoke Screen',
    description:
      'Active: 3 s of thick smoke behind you. The police cannot see through it, unless they are on your bumper. 16 s cooldown.',
    rarity: 'uncommon',
    tags: ['safety', 'chaos'],
    builds: ['wanted', 'button'],
    role: 'fuel',
    starter: true,
    maxStacks: 1,
    icon: '🌫️',
    active: {
      cooldown: 16,
      duration: 3,
      onActivate(ctx) {
        ctx.world.setSmoke(true);
        ctx.playSound('hiss');
        ctx.showPopup(t('SMOKE SCREEN!'), '#cfd8dc');
      },
      onEnd(ctx) {
        ctx.world.setSmoke(false);
      },
    },
  },
  {
    id: 'oil_slick',
    name: 'Oil Slick',
    description:
      'Active: spills oil behind you. Police cars spin round on it, and everybody else ends up wrecked. 14 s cooldown.',
    rarity: 'uncommon',
    tags: ['chaos'],
    builds: ['wanted', 'wreck', 'button'],
    role: 'fuel',
    maxStacks: 1,
    icon: '💧',
    active: {
      cooldown: 14,
      duration: 0.4,
      onActivate(ctx) {
        ctx.world.spillOil();
        ctx.playSound('splat');
        ctx.showPopup(t('OIL SLICK!'), '#b39ddb');
      },
    },
  },
  {
    id: 'doughnut_box',
    name: 'Box of Doughnuts',
    description:
      'Active: throws doughnuts on the road. The nearest police car on your tail stops and eats for 5 s. 20 s cooldown.',
    rarity: 'uncommon',
    tags: ['safety', 'chaos'],
    builds: ['wanted', 'button'],
    role: 'tool',
    maxStacks: 1,
    icon: '🍩',
    active: {
      cooldown: 20,
      duration: 0.5,
      onActivate(ctx) {
        if (!ctx.world.throwDoughnuts()) {
          ctx.showPopup(t('NOBODY HUNGRY AROUND'), '#cfd8dc');
          return false;
        }
        ctx.playSound('whoosh');
        ctx.showPopup(t('🍩 DOUGHNUT BREAK!'), '#f48fb1');
        return true;
      },
    },
  },
  {
    id: 'getaway_driver',
    name: 'Getaway Driver',
    description: '+15% top speed and acceleration while the police are after you. Losing them pays $40.',
    rarity: 'rare',
    tags: ['speed', 'cash'],
    builds: ['wanted', 'flat'],
    role: 'payoff',
    maxStacks: 1,
    icon: '💰',
    liveMods: ({ wanted }) => (wanted ? faster(0.15) : null),
    hooks: {
      'police:escaped': (ctx) => {
        if (ctx.sense.onBreak) return;
        ctx.addCash(GETAWAY_CASH);
        ctx.playSound('cash');
        ctx.showPopup(t('GETAWAY +${cash}', { cash: GETAWAY_CASH }), CASH_GREEN);
      },
    },
  },
  {
    id: 'wanted_poster',
    name: 'Wanted Poster',
    description: '+40% cash from a delivery while the police are after you.',
    rarity: 'uncommon',
    tags: ['cash', 'chaos'],
    builds: ['wanted', 'wallet'],
    role: 'payoff',
    starter: true,
    maxStacks: 1,
    icon: '📜',
    badge: (wanted) => (wanted > 0 ? `+${POSTER_CASH * 100}%` : null),
    atDropoff: ({ sense }) => (sense.wanted ? 1 + POSTER_CASH : 1),
    onTick: (ctx) => {
      const wanted = ctx.sense.wanted ? 1 : 0;
      if (ctx.counter('wanted_poster') !== wanted) ctx.setCounter('wanted_poster', wanted);
    },
  },
  {
    id: 'breaking_news',
    name: 'Breaking News',
    description: 'A TV helicopter films you while the police have you in sight. It pays $3 a second.',
    rarity: 'legendary',
    tags: ['cash', 'chaos'],
    builds: ['wanted'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🚁',
    badge: (earned) => (earned > 0 ? `$${earned}` : null),
    onTick: (ctx, dt) => {
      const { hunted, onBreak } = ctx.sense;
      if (!hunted || onBreak) return;
      const dollars = meter(ctx, 'breaking_news:film', dt * FILM_CASH, 1);
      if (dollars === 0) return;
      ctx.addCash(dollars);
      ctx.setCounter('breaking_news', ctx.counter('breaking_news') + dollars);
    },
    hooks: {
      'police:chase': (ctx) => {
        ctx.setCounter('breaking_news', 0);
        ctx.showPopup(t('📺 YOU ARE ON TV!'), POLICE_BLUE);
      },
      'police:escaped': (ctx) => ctx.setCounter('breaking_news', 0),
      'police:busted': (ctx) => ctx.setCounter('breaking_news', 0),
    },
  },
];
