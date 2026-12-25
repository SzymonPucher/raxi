import {
  type Move,
  TURN,
  clamp01,
  easeOut,
  flutter,
  fresh,
  hangLoose,
  sizeOf,
  tremble,
  widen,
} from './motion';

/** Money in the wallet at which the piles of cash are as big as they get */
const FULL_WALLET = 600;
const TILES = [1, 2, 3, 4];

/** The parts of the powers that work together. Most of them show the number that their build lives on. */
export const COMBO_MOVES: Record<string, Move> = {
  // --- Numbers that show whatever the powers are ---

  hot_glow(rig, now) {
    const heat = now.counter('heat');
    for (const wheel of rig.onWheels('wheel')) wheel.shown = heat >= 1;
    widen(rig, 'wheel', 1, 0.88 + Math.min(15, heat) * 0.02 + 0.02 * Math.sin(now.time * 30));
  },

  scrap_pile(rig, now) {
    const scrap = now.counter('scrap');
    const age = rig.sinceChange('scrap', Math.floor(scrap), now.dt);
    const heap = rig.at('heap');
    heap.shown = scrap >= 1;
    const size = 0.35 + 0.95 * Math.sqrt(Math.min(1, scrap / 100));
    heap.stretch.set(0.55 + size * 0.45, size * (1 + 0.25 * tremble(age, 0.5, 5)), 0.55 + size * 0.45);
  },

  wrap_film(rig, now) {
    rig.at('film').shown = now.counter('wrap') >= 1;
  },

  // --- Sideways ---

  hot_rims(rig, now) {
    const heat = Math.min(1, now.counter('heat') / 15);
    for (const wheel of rig.onWheels('spokes')) {
      wheel.shown = heat > 0.02;
      wheel.stretch.set(1, 0.6 + heat * 0.45, 0.6 + heat * 0.45);
    }
  },

  slide_in_service(rig, now) {
    const { slide } = now.sway;
    const dome = rig.at('dome');
    dome.position.x += slide.x.value * 0.6;
    dome.position.z += slide.z.value * 0.6;
    // Served!
    dome.position.y += 0.3 * Math.sin(Math.PI * clamp01(now.since.delivery / 1.1));
  },

  meltdown(rig, now) {
    const lava = rig.at('lava');
    lava.shown = now.counter('meltdown') > 0;
    lava.stretch.y = 1 + 0.004 * Math.sin(now.time * 13);
  },

  // --- Flying Taxi ---

  trampoline_tires(rig, now) {
    const bounce = now.sense.airborne ? 0.05 * Math.sin(now.time * 28) : 0;
    widen(rig, 'wheel', 1 + (rig.stacks - 1) * 0.12, 1 + (rig.stacks - 1) * 0.03 + bounce);
  },

  air_miles(rig, now) {
    const pace = rig.ease('pace', now.sense.airborne ? 9 : 0.9, 5, now.dt);
    const angle = rig.turn('angle', pace, now.dt) % TURN;
    rig.at('globe').rotation.y = -angle * 0.5;
    rig.at('plane').rotation.y = angle;
  },

  landing_party(rig, now) {
    const { airborne } = now.sense;
    if (rig.memory.flew && !airborne) rig.memory.landed = 0;
    rig.memory.flew = airborne ? 1 : 0;
    const age = (rig.memory.landed = (rig.memory.landed ?? 99) + now.dt);
    rig.at('still').position.y += 0.22 * Math.abs(tremble(age, 0.7, 2));
    rig.at('hat').position.y += 0.4 * Math.abs(tremble(age, 0.9, 1.6)) + rig.ease('lift', airborne ? 0.12 : 0, 8, now.dt);
  },

  first_class(rig, now) {
    hangLoose(rig.at('bottle'), now, 0.4);
    rig.at('bottle').position.y += 0.12 * Math.abs(tremble(now.since.delivery, 1, 2));
  },

  // --- Close Shave ---

  rush_hour_fm(rig, now) {
    rig.at('live').shown = now.sense.fares > 0 || Math.floor(now.time * 1.2) % 2 === 0;
    rig.at('still').stretch.y = 1 + 0.02 * Math.sin(now.time * 15);
  },

  nerves_of_steel(rig, now) {
    const nerve = Math.min(1, now.counter('nerve') / 15);
    const arm = rig.at('arm');
    sizeOf(arm, 0.85 + 0.25 * rig.ease('nerve', nerve, 5, now.dt));
    arm.position.y += 0.08 * fresh(now.since.nearMiss, 0.4);
    arm.rotation.z = tremble(now.since.crash, 0.8, 9) * 0.3;
  },

  danger_money(rig, now) {
    rig.at('still').position.y += 0.06 * Math.abs(tremble(now.since.nearMiss, 0.6, 3));
  },

  matador_cape(rig, now) {
    const flourish = fresh(now.since.nearMiss, 1.2);
    const cloth = rig.at('cloth');
    cloth.rotation.x = 0.25 * Math.min(1, now.sense.speedKmh / 100) + flutter(now, 0) * 0.5;
    cloth.rotation.y = Math.sin(now.since.nearMiss * 11) * 0.9 * flourish;
  },

  // --- Wrecking Crew ---

  scrap_dealer(rig, now) {
    const full = Math.min(1, now.counter('scrap') / 100);
    const age = rig.sinceChange('scrap', Math.floor(now.counter('scrap')), now.dt);
    const pile = rig.at('pile');
    pile.shown = full > 0;
    pile.stretch.set(0.7 + full * 0.35, 0.3 + full * 0.9 + 0.12 * tremble(age, 0.5, 5), 0.7 + full * 0.35);
    rig.at('needle').rotation.z = -5.2 * rig.ease('needle', full, 5, now.dt) + tremble(age, 0.8, 5) * 0.5;
  },

  spare_parts(rig, now) {
    const age = rig.sinceChange('scrap', Math.floor(now.counter('scrap')), now.dt);
    const angle = rig.turn('angle', 0.4 + 9 * fresh(age, 1), now.dt);
    rig.at('big').rotation.z = angle;
    rig.at('small').rotation.z = (-angle * 10) / 7 + 0.2;
  },

  domino_effect(rig, now) {
    const age = rig.sinceChange('scrap', Math.floor(now.counter('scrap')), now.dt);
    // One after the other they go over, and get up again together
    const up = clamp01((age - 1.6) / 0.4);
    for (const i of TILES) {
      const fall = clamp01((age - i * 0.11) / 0.22) ** 2;
      rig.at(`tile${i}`).rotation.z = -(i === TILES.length ? 1.5 : 1.05) * fall * (1 - up);
    }
  },

  wrecking_ball(rig, now) {
    const out = now.sense.drifting;
    const ball = rig.at('ball');
    if (out && ball.shown) ball.vanish();
    ball.shown = !out;
    ball.rotation.z = now.sway.whip.z.value * 0.6;
    rig.at('drum').rotation.x = rig.turn('angle', rig.ease('pace', out ? 16 : 0, 10, now.dt), now.dt) % TURN;
  },

  // --- Flat Out ---

  tailwind(rig, now) {
    const boosted = now.powers.activeSlots.some((slot) => slot?.isActive) || now.counter('flint_tires') > 0;
    const pace = rig.ease('pace', 4 + now.sense.speedKmh * 0.08 + (boosted ? 26 : 0), 3, now.dt);
    rig.at('blades').rotation.z = rig.turn('angle', pace, now.dt) % TURN;
  },

  fotoradar(rig, now) {
    // The counter holds the fastest moment so far, and starts again with every photo
    const peak = now.counter('fotoradar');
    if (peak < (rig.memory.peak ?? 0)) rig.memory.photo = 0;
    rig.memory.peak = peak;
    const age = (rig.memory.photo = (rig.memory.photo ?? 99) + now.dt);
    rig.at('flash').shown = age < 0.35;
    sizeOf(rig.at('flash'), 1 + 2 * fresh(age, 0.35));
  },

  sound_barrier(rig, now) {
    const cone = rig.at('cone');
    cone.shown = now.counter('sound_barrier') > 0;
    const shiver = 1 + 0.03 * Math.sin(now.time * 47);
    cone.stretch.set(shiver, shiver, 1 + 0.08 * Math.sin(now.time * 31));
  },

  // --- Button Masher ---

  egg_timer(rig, now) {
    const age = rig.sinceChange('charge', now.counter('charge'), now.dt);
    rig.at('top').rotation.y = rig.turn('angle', 0.4 + 14 * fresh(age, 0.7), now.dt) % TURN;
    rig.at('still').rotation.z = tremble(age, 1, 14) * 0.12;
    rig.at('top').rotation.z = tremble(age, 1, 14) * 0.12;
  },

  static_cling(rig, now) {
    const charge = Math.min(10, now.counter('charge'));
    rig.at('still').shown = Math.sin(now.time * (9 + charge)) > 0.55 - charge * 0.1;
    for (let i = 1; i <= 4; i++) rig.at(`sock${i}`).rotation.x = 0.55 * Math.min(1, now.sense.speedKmh / 90) + flutter(now, i * 1.7) * 0.7;
  },

  spare_battery(rig, now) {
    const spare = now.powers.activeSlots.filter((slot) => slot?.spare).length;
    const charge = rig.at('charge');
    charge.shown = spare > 0;
    sizeOf(charge, 1 + 0.03 * Math.sin(now.time * 5));
  },

  glovebox(rig, now) {
    rig.at('lid').rotation.x = 1.5 * rig.ease('open', now.powers.activeSlots[2] ? 1 : 0.25, 5, now.dt) + now.sway.whip.x.value * 0.3;
  },

  echo_chamber(rig, now) {
    const age = Math.min(rig.sinceChange('charge', now.counter('charge'), now.dt), now.since.horn);
    for (let i = 1; i <= 3; i++) {
      // The sound travels from the smallest horn to the biggest, twice
      const wave = tremble(Math.max(0, age - (3 - i) * 0.12), 1.1, 2);
      sizeOf(rig.at(`horn${i}`), 1 + 0.3 * Math.abs(wave) * (age < 1.5 ? 1 : 0));
    }
  },

  // --- White Gloves ---

  extra_layer(rig, now) {
    rig.at('roll').rotation.x = rig.turn('angle', 12 * fresh(now.since.pickup, 1.2), now.dt) % TURN;
  },

  sealed_delivery(rig, now) {
    const wrapped = rig.ease('wrapped', Math.min(1, now.counter('wrap') / 12), 5, now.dt);
    sizeOf(rig.at('still'), 0.9 + 0.2 * wrapped);
  },

  green_wave(rig, now) {
    const clean = now.counter('green_wave');
    rig.at('red').shown = clean < 8;
    rig.at('amber').shown = clean >= 8 && clean < 48;
    rig.at('green').shown = clean >= 48;
    if (clean >= 96) sizeOf(rig.at('green'), 1.15 + 0.12 * Math.sin(now.time * 6));
  },

  packing_peanuts(rig, now) {
    rig.at('nuts').position.y += Math.abs(now.sway.whip.x.value) * 0.15 + 0.05 * Math.abs(tremble(now.since.crash, 0.8, 4));
  },

  airbag_cannon(rig, now) {
    const wrap = Math.floor(now.counter('wrap'));
    if (wrap < (rig.memory.wrap ?? 0) && now.sense.fares > 0) rig.memory.bang = 0;
    rig.memory.wrap = wrap;
    const age = (rig.memory.bang = (rig.memory.bang ?? 99) + now.dt);
    const bag = rig.at('bag');
    bag.shown = wrap > 0 || age < 1.4;
    sizeOf(bag, age < 1.4 ? 0.35 + 1.5 * easeOut(age / 0.12) * fresh(age, 1.4) : 0.35);
  },

  // --- Fat Wallet ---

  money_clip(rig, now) {
    const thick = 0.35 + 1.5 * rig.ease('cash', Math.min(1, now.sense.wallet / FULL_WALLET), 4, now.dt);
    rig.at('wad').stretch.y = thick;
    rig.at('clip').stretch.y = Math.max(0.6, thick);
  },

  coin_magnet(rig, now) {
    const caught = fresh(rig.sinceChange('wallet', Math.round(now.sense.wallet), now.dt), 1);
    const coins = rig.at('coins');
    coins.rotation.y = rig.turn('angle', 1.5 + caught * 7, now.dt) % TURN;
    coins.stretch.set(1 - caught * 0.3, 1, 1 - caught * 0.3);
  },

  money_to_burn(rig, now) {
    const heat = rig.ease('heat', Math.min(1, now.sense.wallet / 800), 4, now.dt);
    const fire = rig.at('fire');
    fire.shown = heat > 0.02;
    fire.stretch.set(0.7 + heat * 0.5, (0.5 + heat) * (1 + 0.16 * Math.sin(now.time * 29) + 0.1 * Math.sin(now.time * 43)), 0.7 + heat * 0.5);
  },

  time_is_money(rig, now) {
    const paying = now.sense.timeLeft < 1 ? 1 : 0;
    rig.at('hand').rotation.z = -rig.turn('angle', 0.8 + paying * 12, now.dt) % TURN;
    rig.at('still').rotation.z = Math.sin(now.time * 60) * 0.05 * paying;
  },

  // --- Full House ---

  group_ticket(rig, now) {
    rig.at('roll').rotation.x = rig.turn('angle', 9 * fresh(Math.min(now.since.pickup, now.since.delivery), 0.9), now.dt) % TURN;
  },

  carpool_lane(rig, now) {
    rig.at('still').rotation.z = now.sway.whip.z.value * 0.3;
  },

  party_bus(rig, now) {
    const party = now.sense.fares > 1;
    const beat = Math.floor(now.time * (party ? 7 : 1.5)) % 2;
    rig.at('a').shown = beat === 0;
    rig.at('b').shown = beat === 1;
  },

  // --- Devil's Deal ---

  black_cat(rig, now) {
    rig.at('tail').rotation.z = Math.sin(now.time * 1.8) * 0.22;
    rig.at('head').rotation.y = Math.sin(now.time * 0.7) * 0.6;
    // Its fur stands on end
    sizeOf(rig.at('still'), 1 + 0.15 * fresh(now.since.crash, 0.8));
  },

  fine_print(rig, now) {
    const glass = rig.at('glass');
    glass.position.x += Math.sin(now.time * 1.3) * 0.08;
    glass.position.y += Math.sin(now.time * 0.37) * 0.1;
  },

  devils_tail(rig, now) {
    const curses = Math.min(5, now.counter('devils_tail'));
    const tail = rig.at('tail');
    sizeOf(tail, 0.75 + curses * 0.09);
    tail.rotation.y = Math.sin(now.time * 2.6) * 0.16 + now.sway.whip.z.value * 0.8;
    tail.rotation.x = Math.sin(now.time * 1.9) * 0.05;
  },

  // --- Last Minute ---

  photo_finish(rig, now) {
    const hurry = now.sense.timeLeft < 10 ? 1.6 : 1;
    rig.at('flag_l').rotation.y = flutter(now, 0.4) * hurry;
    rig.at('flag_r').rotation.y = flutter(now, 1.9) * hurry;
  },

  overtime(rig, now) {
    const late = now.sense.timeLeft < 20;
    rig.at('lit').shown = late || Math.floor(now.time * 0.5) % 4 !== 0;
    const moon = rig.at('moon');
    moon.position.y += 0.02 * Math.sin(now.time * 1.4);
    sizeOf(moon, rig.ease('late', late ? 1.5 : 1, 4, now.dt));
  },

  borrowed_time(rig, now) {
    rig.at('bob').rotation.z = Math.sin(now.time * (now.sense.timeLeft < 45 ? 8 : 3)) * 0.22;
  },

  club_jacket(rig, now) {
    rig.at('still').rotation.y = Math.sin(now.time * 0.9) * 0.18;
  },
};
