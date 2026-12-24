import { BANDIT_SPIN_SECONDS } from '../../powers/powers/gear';
import type { Moment } from './PowerParts';
import { Joint, Rig } from './Rig';

/** Moves the pieces of one part for the current frame, starting from where they rest. */
type Move = (rig: Rig, now: Moment) => void;

const TURN = Math.PI * 2;

/** 1 right after something happened, 0 once `seconds` have passed. */
function fresh(age: number, seconds: number): number {
  return Math.max(0, 1 - age / seconds);
}

/** Shakes that die down after `seconds`. */
function tremble(age: number, seconds: number, perSecond: number): number {
  return fresh(age, seconds) ** 2 * Math.sin(age * perSecond * TURN);
}

function clamp01(value: number): number {
  return Math.max(0, Math.min(1, value));
}

/** Sets off fast and comes to rest gently. */
function easeOut(t: number): number {
  return 1 - (1 - clamp01(t)) ** 3;
}

/** An ability that can be used right now. */
function isReady(now: Moment, id: string): boolean {
  const slot = now.powers.getSlot(id);
  return Boolean(slot && !slot.isActive && slot.cooldownRemaining <= 0);
}

function isOn(now: Moment, id: string): boolean {
  return now.powers.getSlot(id)?.isActive ?? false;
}

/** Turns towards `angle` the short way round. */
function turnTowards(rig: Rig, name: string, angle: number, rate: number, dt: number): number {
  const current = rig.memory[name] ?? angle;
  const way = Math.atan2(Math.sin(angle - current), Math.cos(angle - current));
  return (rig.memory[name] = current + way * (1 - Math.exp(-rate * dt)));
}

/** A flag, a wing or a sock in the wind: back and forth, faster and further with speed. */
function flutter(now: Moment, phase: number): number {
  const wind = Math.min(1, now.sense.speedKmh / 90);
  return Math.sin(now.time * (4 + wind * 22) + phase) * (0.12 + wind * 0.22);
}

function hangLoose(joint: Joint, now: Moment, share = 1): void {
  joint.rotation.x = now.sway.dangle.x.value * share;
  joint.rotation.z = now.sway.dangle.z.value * share;
}

function bendLikeAntenna(joint: Joint, now: Moment, share: number): void {
  joint.rotation.x = now.sway.whip.x.value * share;
  joint.rotation.z = now.sway.whip.z.value * share;
}

function sizeOf(joint: Joint, size: number): void {
  joint.stretch.setScalar(size);
}

/** Runs on the ground through the wheels: all four at once. */
function widen(rig: Rig, name: string, width: number, size: number): void {
  for (const wheel of rig.onWheels(name)) wheel.stretch.set(width, size, size);
}

/** Seconds the fist takes to get out, stays out and needs to come back. */
const PUNCH = { out: 0.08, stay: 0.1, back: 0.55, reach: 3.1, folded: 0.2 };

export const MOVES: Record<string, Move> = {
  // --- Bolted into the bodywork ---

  turbocharger(rig, now) {
    const speed = rig.ease('speed', 8 + now.sense.throttle * 55, 2.5, now.dt);
    rig.at('fan').rotation.z = rig.turn('angle', speed, now.dt) % TURN;
  },

  nitro_tank(rig, now) {
    const shake = isOn(now, 'nitro_tank') ? 0.012 : 0;
    rig.at('still').position.y += Math.sin(now.time * 97) * shake;
    rig.at('still').position.x += Math.sin(now.time * 71) * shake;
  },

  rocket_booster(rig, now) {
    const burning = now.counter('rocket_booster') ? 1 : 0;
    const joint = rig.at('still');
    joint.position.z -= rig.ease('push', burning * 0.1, 12, now.dt);
    joint.position.x += Math.sin(now.time * 83) * 0.014 * burning;
    joint.position.y += Math.sin(now.time * 101) * 0.014 * burning;
  },

  hydraulics(rig, now) {
    rig.onWheels('ram').forEach((ram, i) => (ram.stretch.y = Math.max(0.1, now.wheelGap[i])));
  },

  moon_springs(rig, now) {
    rig.onWheels('spring').forEach((spring, i) => (spring.stretch.y = Math.max(0.1, now.wheelGap[i])));
  },

  monster_raxi(rig, now) {
    const big = now.vehicle.isMonster;
    for (const wheel of rig.onWheels('wheel')) wheel.shown = big;
    rig.onWheels('spring').forEach((spring, i) => {
      spring.shown = big;
      spring.stretch.set(1.5, Math.max(0.1, now.wheelGap[i]), 1.5);
    });
    for (const axle of rig.onWheels('axle')) {
      axle.shown = big;
      axle.rotation.z = Math.PI / 2;
      axle.position.y += 0.17;
      axle.stretch.set(1.4, 1, 1.4);
    }
  },

  sticky_tires(rig) {
    widen(rig, 'wheel', 0.92 + rig.stacks * 0.16, 0.99 + rig.stacks * 0.012);
  },

  rainbow_tires(rig, now) {
    const lively = now.sense.drifting ? 1 + 0.06 * Math.sin(now.time * 30) : 1;
    widen(rig, 'wheel', 0.9 + rig.stacks * 0.12, lively);
  },

  flint_tires(rig, now) {
    const level = now.counter('flint_tires');
    for (const wheel of rig.onWheels('wheel')) wheel.shown = level > 0;
    widen(rig, 'wheel', 1, 1 + 0.08 * level + 0.05 * Math.sin(now.time * 40));
  },

  bison_horns(rig, now) {
    const age = rig.sinceChange('rams', now.counter('bison_horns'), now.dt);
    rig.at('still').position.z -= 0.3 * Math.sin(Math.PI * clamp01(age / 0.28));
  },

  spring_fist(rig, now) {
    const reload = now.counter('spring_fist');
    const punched = reload > (rig.memory.reload ?? 0) + 1;
    rig.memory.reload = reload;
    if (punched) rig.memory.punch = 0;
    const age = (rig.memory.punch = (rig.memory.punch ?? 99) + now.dt);
    const { out, stay, back, reach, folded } = PUNCH;
    let extension = folded;
    if (age < out) extension += (reach - folded) * easeOut(age / out);
    else if (age < out + stay) extension = reach;
    else if (age < out + stay + back) extension = reach - (reach - folded) * clamp01((age - out - stay) / back) ** 0.6;
    // Loaded and itching for a car
    else if (reload <= 0) extension += 0.025 * Math.sin(now.time * 7);
    rig.at('arm').stretch.z = extension;
    rig.at('glove').position.z -= extension;
    sizeOf(rig.at('glove'), 1 + 0.5 * fresh(age, 0.3));
  },

  loan_shark(rig, now) {
    const bite = fresh(rig.sinceChange('bites', now.counter('loan_shark'), now.dt), 0.5);
    rig.at('still').stretch.set(1 + bite * 0.12, 1 + Math.sin(bite * Math.PI * 3) * 0.12, 1 + bite * 0.06);
  },

  fake_mustache(rig, now) {
    const caught = rig.sinceChange('fines', now.counter('fake_mustache'), now.dt);
    // Twitches when the driver is nervous
    rig.at('still').rotation.z = tremble(caught, 1.6, 7) * 0.12 + Math.sin(now.time * 1.7) * 0.012;
  },

  celebrity_chauffeur(rig, now) {
    rig.at('flag_l').rotation.y = flutter(now, 0);
    rig.at('flag_r').rotation.y = flutter(now, 1.3);
  },

  air_freshener(rig, now) {
    hangLoose(rig.at('tree'), now);
    hangLoose(rig.at('2.tree'), now, 0.85);
  },

  fuzzy_dice(rig, now) {
    hangLoose(rig.at('l'), now, 0.8);
    hangLoose(rig.at('r'), now, 1.05);
  },

  quick_hands(rig, now) {
    const { since, time, dt } = now;
    const busy = Math.min(since.pickup, since.delivery, since.nearMiss) < 1.6;
    const up = rig.ease('up', busy ? 1 : 0, 9, dt);
    const wave = Math.sin(time * 15) * 0.32 * up;
    rig.at('r').rotation.z = -0.55 + 0.6 * up + wave;
    rig.at('l').rotation.z = 0.55 - 0.6 * up - wave;
    rig.at('r').rotation.y = -0.5 * (1 - up);
    rig.at('l').rotation.y = 0.5 * (1 - up);
  },

  chain_reaction(rig, now) {
    const running = now.shift.deliveryComboTimer > 0 || now.shift.deliveryComboMult > 1;
    const glow = rig.at('glow');
    glow.shown = running;
    glow.stretch.y = 1 + 0.12 * Math.sin(now.time * (now.shift.deliveryComboTimer < 4 ? 26 : 9));
  },

  frequent_flyer(rig, now) {
    const { sense, time, dt } = now;
    // Folded up in town traffic, spread at speed, flapping in the air
    const spread = rig.ease('spread', sense.airborne || sense.speedKmh > 55 ? 1 : 0, 6, dt);
    const flap = rig.ease('flap', sense.airborne ? 1 : 0, 9, dt) * Math.sin(time * 19) * 0.42;
    const lift = (1 - spread) * 1.05 + flap;
    rig.at('wing_r').rotation.z = lift;
    rig.at('wing_l').rotation.z = -lift;
  },

  bubble_wrap(rig, now) {
    const film = rig.at('film');
    const wrapped = now.counter('bubble_wrap') > 0;
    if (!wrapped && film.shown) film.vanish();
    film.shown = wrapped;
  },

  pinball_bumpers(rig, now) {
    const age = rig.sinceChange('hits', now.counter('pinball_bumpers'), now.dt);
    const hit = age < 0.9;
    rig.at('lit').shown = hit ? Math.floor(age * 14) % 2 === 0 : Math.floor(now.time * 1.5) % 2 === 0;
    const jolt = 1 + 0.05 * tremble(age, 0.5, 9);
    rig.at('still').stretch.set(jolt, 1, jolt);
  },

  wind_up_key(rig, now) {
    const running = now.shift.timer.frozen ? 0 : 1;
    const key = rig.at('key');
    key.rotation.z = rig.turn('angle', -1.6 * rig.ease('running', running, 3, now.dt), now.dt) % TURN;
    sizeOf(key, 0.85 + rig.stacks * 0.22);
  },

  loud_horn(rig, now) {
    const blast = fresh(now.since.horn, 0.55);
    const horns = rig.at('horns');
    horns.stretch.set(1 + blast * 0.3, 1 + blast * 0.3, 1 + 0.35 * blast);
    horns.rotation.x = tremble(now.since.horn, 0.55, 18) * 0.12;
  },

  glass_cannon(rig, now) {
    // Fires a salute with every crash and every delivery
    const age = Math.min(now.since.crash, now.since.delivery);
    const barrel = rig.at('barrel');
    barrel.position.z += 0.24 * fresh(age, 0.5) ** 2;
    barrel.rotation.x = 0.06 * Math.sin(now.time * 1.3);
  },

  daredevil_license(rig, now) {
    const tail = rig.at('tail');
    tail.rotation.y = Math.sin(now.time * 3.1) * 0.35 + now.sway.whip.z.value;
    tail.rotation.x = Math.sin(now.time * 2.3) * 0.12;
  },

  lone_wolf(rig, now) {
    const { pickup, delivery } = now.since;
    const happy = fresh(Math.min(pickup, delivery), 4);
    const angle = rig.turn('wag', 4 + happy * 18, now.dt);
    rig.at('tail').rotation.y = Math.sin(angle) * (0.22 + happy * 0.35);
  },

  midas_meter(rig, now) {
    const crown = rig.at('crown');
    const triple = now.shift.deliveries % 3 === 2;
    const eager = rig.ease('eager', triple ? 1 : 0, 4, now.dt);
    if (now.powers.has('roof_billboard')) crown.position.y = now.powers.getStacks('roof_billboard') >= 3 ? 2.6 : 2.27;
    crown.position.y += eager * (0.07 + 0.05 * Math.sin(now.time * 4));
    crown.rotation.y = rig.turn('angle', 0.5 + eager * 2.5, now.dt) % TURN;
    sizeOf(crown, 1 + eager * 0.35);
  },

  roof_billboard(rig, now) {
    // Three sides: shows each one for a while, then turns to the next
    const seconds = 4.5;
    const side = Math.floor(now.time / seconds);
    const turning = easeOut((now.time % seconds) / 0.9);
    rig.at('prism').rotation.x = ((side + turning) * TURN) / 3;
  },

  foam_finger(rig, now) {
    const cheer = fresh(Math.min(now.since.nearMiss, now.since.delivery), 1.5);
    const aim = rig.ease('aim', now.stopBearing === null ? 0 : 1, 4, now.dt);
    const bearing = turnTowards(rig, 'bearing', now.stopBearing ?? 0, 6, now.dt);
    ['hand', '2.hand'].forEach((name, i) => {
      const hand = rig.at(name);
      // Leans over towards the stop: forwards for one straight ahead, to the side for one round the corner
      hand.rotation.x = -Math.cos(bearing) * 0.75 * aim + now.sway.whip.x.value * 0.6;
      hand.rotation.z = -Math.sin(bearing) * 0.95 * aim + Math.sin(now.time * 13 + i * Math.PI) * 0.4 * cheer;
    });
  },

  cb_radio(rig, now) {
    bendLikeAntenna(rig.at('whip'), now, 1);
    bendLikeAntenna(rig.at('2.whip'), now, 1.2);
  },

  lucky_charm(rig, now) {
    bendLikeAntenna(rig.at('clover'), now, 0.9);
  },

  windsock(rig, now) {
    const sock = rig.at('sock');
    const wind = Math.min(1, now.sense.speedKmh / 70);
    const charge = now.counter('windsock') / 100;
    // Hangs down when there is no wind, stands straight out at speed
    sock.rotation.x = 1.25 * (1 - rig.ease('wind', wind, 3, now.dt)) + flutter(now, 0) * 0.35;
    sock.rotation.y = flutter(now, 0.7) * 0.6 - now.sway.whip.z.value;
    sock.stretch.set(1 + charge * 0.5, 1 + charge * 0.5, 1 + charge * 0.25);
  },

  vampire_cab(rig, now) {
    const beat = fresh(rig.sinceChange('sips', now.counter('vampire_cab'), now.dt), 1.2);
    const folded = Math.min(1, now.sense.speedKmh / 110) * (1 - beat);
    const flap = Math.sin(now.time * (2.2 + beat * 22)) * (0.07 + beat * 0.5);
    rig.at('wing_r').rotation.set(0, -folded * 0.75, flap);
    rig.at('wing_l').rotation.set(0, folded * 0.75, -flap);
  },

  borrowed_siren(rig, now) {
    const on = isOn(now, 'borrowed_siren');
    const lamp = rig.at('lamp');
    lamp.rotation.y = rig.turn('angle', on ? 14 : 0, now.dt) % TURN;
    sizeOf(lamp, on ? 1.35 + 0.25 * Math.sin(now.time * 25) : 0.7);
  },

  five_star_rating(rig, now) {
    const stars = now.counter('five_star_rating');
    for (let i = 1; i <= 5; i++) rig.at(`star${i}`).shown = i <= stars;
  },

  drag_chute(rig, now) {
    const { sense, dt, time } = now;
    const canopy = rig.at('canopy');
    if (sense.braking && sense.speedKmh > 60) rig.memory.open = 1;
    else if (!sense.braking || sense.speedKmh < 25) rig.memory.open = 0;
    const open = rig.ease('size', rig.memory.open ?? 0, rig.memory.open ? 14 : 5, dt);
    canopy.shown = open > 0.04;
    canopy.stretch.set(open, open, 0.35 + 0.65 * open);
    canopy.rotation.x = Math.sin(time * 9) * 0.05 + (1 - open) * 0.3;
    canopy.rotation.y = Math.sin(time * 7) * 0.09;
  },

  // --- Standing on the boot, the roof or the bonnet ---

  generous_meter(rig, now) {
    // Flag up: free. Flag down: the meter is running.
    rig.at('flag').rotation.z = -1.75 * rig.ease('down', now.sense.fares > 0 ? 1 : 0, 9, now.dt);
  },

  smooth_operator(rig, now) {
    const { x, z } = now.sway.slide;
    const glass = rig.at('glass');
    glass.position.x += x.value;
    glass.position.z += z.value;
    glass.rotation.set(-z.value * 1.6, 0, x.value * 1.6);
  },

  tip_jar(rig, now) {
    const jar = rig.at('still');
    jar.position.y += 0.1 * Math.abs(tremble(now.since.delivery, 0.7, 2.5));
  },

  local_knowledge(rig, now) {
    // The arrow points the way; with nowhere to go it looks around
    const looking = Math.sin(now.time * 0.8) * 0.9;
    rig.at('arrow').rotation.y = turnTowards(rig, 'yaw', now.stopBearing === null ? looking : -now.stopBearing, 7, now.dt);
  },

  double_booking(rig, now) {
    const guest = rig.at('guest');
    guest.shown = now.sense.fares > 1;
    guest.rotation.z = now.sway.whip.z.value * 0.9;
    guest.position.y += Math.abs(Math.sin(now.time * 3)) * 0.012;
  },

  time_bank(rig, now) {
    const saving = now.sense.fares > 0 && now.sense.parUsed < 1;
    rig.at('dial').rotation.z = rig.turn('dial', saving ? -4 : 0, now.dt) % TURN;
    rig.at('wheel').rotation.z = -TURN * 2 * easeOut(now.since.delivery / 1.4);
  },

  second_shift(rig, now) {
    const turned = rig.ease('turned', now.powers.secondShiftConsumed ? 1 : 0, 5, now.dt);
    const nervous = !now.powers.secondShiftConsumed && now.sense.timeLeft < 10 ? 0.09 : 0;
    rig.at('glass').rotation.z = turned * Math.PI + Math.sin(now.time * 34) * nervous;
  },

  ghost_cab(rig, now) {
    const ghost = rig.at('ghost');
    const out = rig.ease('out', isOn(now, 'ghost_cab') ? 1 : 0, 5, now.dt);
    const awake = rig.ease('awake', isOn(now, 'ghost_cab') || isReady(now, 'ghost_cab') ? 1 : 0, 3, now.dt);
    ghost.position.y += -0.16 * (1 - awake) + 0.02 * Math.sin(now.time * 2.6) + out * (0.28 + 0.07 * Math.sin(now.time * 5));
    ghost.rotation.y = Math.sin(now.time * 1.3) * 0.5 + out * now.time * 3;
    sizeOf(ghost, 0.75 + awake * 0.25 + out * 0.7);
  },

  shockwave(rig, now) {
    const ready = isReady(now, 'shockwave');
    const fired = isOn(now, 'shockwave') ? 1 : 0;
    rig.at('ready').shown = ready;
    const beat = ready ? Math.max(0, Math.sin(now.time * 13)) * 0.014 : 0;
    rig.at('cone').position.z += beat + rig.ease('punch', fired * 0.12, 20, now.dt);
    sizeOf(rig.at('still'), 1 + 0.12 * (rig.memory.punch / 0.12) * Math.sin(now.time * 60));
  },

  flux_capacitor(rig, now) {
    const on = isOn(now, 'flux_capacitor');
    const ready = isReady(now, 'flux_capacitor');
    const flow = rig.at('flow');
    flow.shown = on || ready || Math.floor(now.time * 2) % 3 === 0;
    sizeOf(flow, on ? 1.15 + 0.25 * Math.sin(now.time * 45) : 1 + 0.08 * Math.sin(now.time * 6));
  },

  piggy_bank(rig, now) {
    const { wallet } = now.sense;
    const pig = rig.at('pig');
    const fed = rig.sinceChange('wallet', Math.round(wallet), now.dt);
    const size = rig.ease('size', 0.8 + 0.5 * Math.min(1, wallet / 300), 4, now.dt);
    const gulp = 0.12 * tremble(fed, 0.5, 4);
    pig.stretch.set(size * (1 + gulp), size * (1 - gulp), size * (1 + gulp));
  },

  coin_trail(rig, now) {
    rig.at('lid').rotation.x = -1.2 * rig.ease('open', now.counter('coin_trail') > 0 ? 1 : 0, 8, now.dt);
  },

  dashcam(rig, now) {
    const streak = now.counter('dashcam');
    const angle = rig.turn('film', 1.5 + streak * 3.5, now.dt);
    rig.at('reel_a').rotation.z = -angle;
    rig.at('reel_b').rotation.z = -angle * 1.25;
    rig.at('rec').shown = Math.floor(now.time * (streak > 0 ? 6 : 1.4)) % 2 === 0;
    sizeOf(rig.at('rec'), 1 + streak * 0.12);
  },

  last_orders_bell(rig, now) {
    const bell = rig.at('bell');
    const ringing = rig.ease('ringing', now.counter('last_orders_bell') > 0 ? 1 : 0, 6, now.dt);
    hangLoose(bell, now, 0.5);
    bell.rotation.z += Math.sin(now.time * 12) * 0.8 * ringing;
  },

  storm_umbrella(rig, now) {
    const open = now.counter('storm_umbrella') > 0;
    const canopy = rig.at('canopy');
    rig.at('closed').shown = !open;
    canopy.shown = open;
    canopy.rotation.y = rig.turn('angle', 0.7, now.dt) % TURN;
    canopy.rotation.x = 0.16 * Math.min(1, now.sense.speedKmh / 100);
  },

  crash_dummy(rig, now) {
    const body = rig.at('body');
    const hurt = rig.ease('hurt', now.counter('crash_dummy') > 0 ? 0 : 1, 5, now.dt);
    body.rotation.x = 1.15 * hurt + now.sway.whip.x.value * 1.4 + tremble(now.since.crash, 1.2, 3) * 0.7;
    body.rotation.z = now.sway.whip.z.value * 1.4 + 0.35 * hurt;
  },

  holiday_luggage(rig, now) {
    rig.at('top').shown = now.counter('holiday_luggage') > 0;
    rig.at('top').rotation.z = now.sway.whip.z.value * 0.4;
  },

  wrong_way_license(rig, now) {
    const { oncoming } = now.sense;
    const angle = rig.turn('angle', oncoming ? 11 : 0, now.dt);
    // Back in the right lane it comes to rest facing the camera
    if (!oncoming) rig.memory.angle = angle + (Math.ceil(angle / TURN - 0.02) * TURN - angle) * (1 - Math.exp(-6 * now.dt));
    rig.at('sign').rotation.y = angle;
    sizeOf(rig.at('sign'), 1 + 0.25 * rig.ease('proud', oncoming ? 1 : 0, 8, now.dt));
  },

  hamster_drive(rig, now) {
    const { sense, since, dt } = now;
    const tumbling = since.crash < 0.9;
    const pace = rig.ease('pace', tumbling ? 3 : 1.5 + sense.speedKmh * 0.13, 4, dt);
    const angle = rig.turn('angle', pace, dt);
    rig.at('wheel').rotation.z = -angle % TURN;
    const hamster = rig.at('hamster');
    const feet = rig.at('feet');
    const step = Math.sin(angle * 2.6);
    hamster.position.y += Math.abs(step) * 0.014;
    hamster.rotation.z = Math.sin(angle * 1.3) * 0.05;
    feet.stretch.set(1 + step * 0.35, 1, 1);
    if (!tumbling) return;
    // Round and round it goes
    const around = (since.crash / 0.9) * TURN;
    hamster.rotation.z = -around;
    hamster.position.x -= Math.sin(around) * 0.1;
    hamster.position.y += 0.1 - Math.cos(around) * 0.1;
    feet.stretch.setScalar(0);
  },

  garden_gnome(rig, now) {
    const working = rig.ease('working', now.counter('garden_gnome') > 0 ? 1 : 0, 6, now.dt);
    rig.at('arm').rotation.z = Math.sin(now.time * 9) * 0.6 * working + Math.sin(now.time * 1.6) * 0.12 * (1 - working);
    rig.at('still').rotation.z = Math.sin(now.time * 4.5) * 0.05 * working;
  },

  kopciuch_stove(rig, now) {
    const logs = now.counter('kopciuch_stove');
    const fire = rig.at('fire');
    fire.shown = logs > 0;
    const lick = 1 + 0.18 * Math.sin(now.time * 31) + 0.12 * Math.sin(now.time * 47);
    fire.stretch.set(0.9 + logs * 0.1, (0.8 + logs * 0.15) * lick, 1);
    rig.at('still').stretch.y = 1 + logs * 0.012 * Math.sin(now.time * 38);
  },

  fireworks_rack(rig, now) {
    const rockets = rig.at('rockets');
    const age = rig.sinceChange('shows', now.counter('fireworks_rack'), now.dt);
    if (age === 0) rockets.vanish();
    rockets.shown = age > 6;
  },

  one_armed_bandit(rig, now) {
    const left = now.counter('one_armed_bandit:spin');
    const prize = Math.max(1, now.counter('one_armed_bandit'));
    const age = BANDIT_SPIN_SECONDS - left;
    rig.at('lever').rotation.x = left > 0 ? 1.35 * Math.sin(Math.PI * clamp01(age / 0.5)) : 0;
    for (let i = 0; i < 3; i++) {
      // One reel after the other comes to rest on the prize; five pictures, 72° apart
      const stopsAt = BANDIT_SPIN_SECONDS * (0.55 + i * 0.2);
      const rest = ((prize - 1) * TURN) / 5;
      const spin = left > 0 ? 1 - easeOut(age / stopsAt) : 0;
      rig.at(`reel${i + 1}`).rotation.x = rest + spin * TURN * (4 + i);
    }
  },

  disco_ball(rig, now) {
    const party = Math.min(3, now.shift.style.comboMult - 1);
    rig.at('ball').rotation.y = rig.turn('angle', 0.9 + party * 1.6, now.dt) % TURN;
  },

  ejector_seat(rig, now) {
    const seat = rig.at('seat');
    const age = rig.sinceChange('used', now.counter('ejector_seat'), now.dt);
    if (age === 0) seat.vanish();
    seat.shown = age > 5;
  },

  tractor_beam(rig, now) {
    const ufo = rig.at('ufo');
    const busy = fresh(now.since.pickup, 1.5);
    ufo.position.y += 0.05 + 0.035 * Math.sin(now.time * 2.2) + busy * 0.12;
    ufo.rotation.set(Math.sin(now.time * 1.7) * 0.09, rig.turn('angle', 1.4 + busy * 14, now.dt) % TURN, Math.cos(now.time * 1.4) * 0.09, 'ZXY');
  },

  newtons_cradle(rig, now) {
    const age = rig.sinceChange('uses', now.counter('newtons_cradle'), now.dt);
    const swing = 0.12 + 0.75 * fresh(age, 6) + Math.abs(now.sway.whip.z.value) * 0.8;
    const phase = Math.sin(now.time * 6.5);
    rig.at('left').rotation.z = -swing * Math.max(0, phase);
    rig.at('right').rotation.z = swing * Math.max(0, -phase);
  },

  tesla_coil(rig, now) {
    const charge = now.counter('tesla_coil') / 4;
    const ring = rig.at('charge');
    ring.shown = charge > 0.08;
    ring.rotation.y = now.time * 9;
    sizeOf(ring, 0.45 + charge * 0.6 + Math.sin(now.time * 53) * 0.08 * charge);
  },

  time_gates(rig, now) {
    const waving = now.counter('time_gates') > 0 ? 1 : 0.35;
    rig.at('flag_l').rotation.z = 0.1 + Math.sin(now.time * 8) * 0.28 * waving;
    rig.at('flag_r').rotation.z = -0.1 - Math.sin(now.time * 8 + 0.6) * 0.28 * waving;
  },

  mystery_crate(rig, now) {
    const age = rig.turn('age', 1, now.dt) - 0.7;
    const open = age < 0 ? 0 : 1 + 0.35 * tremble(age, 0.8, 2.2);
    rig.at('lid').rotation.x = -1.95 * open * easeOut(age / 0.25);
    rig.at('light').shown = age > 0;
    sizeOf(rig.at('light'), 1 + 0.06 * Math.sin(now.time * 9));
  },

  ticking_bomb(rig, now) {
    const burnt = now.counter('ticking_bomb');
    const bomb = rig.at('bomb');
    const spark = rig.at('spark');
    if (burnt < 0) {
      // It went off; the next one arrives with the next ride
      if (bomb.shown) bomb.vanish();
      bomb.shown = false;
      spark.shown = false;
      return;
    }
    bomb.shown = true;
    const heat = burnt / 100;
    const beat = Math.max(0, Math.sin(rig.turn('beat', 5 + heat * heat * 32, now.dt)));
    const size = 1 + heat * heat * 0.35 + beat * (0.02 + heat * 0.09);
    sizeOf(bomb, size);
    spark.shown = burnt > 0;
    // Creeps along the fuse towards the bomb
    const creep = 1 - heat * 0.55;
    spark.position.set(spark.rest.x * size * creep, 0.02 + (spark.rest.y - 0.02) * size * (1 - heat * 0.12), spark.rest.z * size);
    sizeOf(spark, 1 + 0.5 * Math.sin(now.time * 60) + heat);
  },

  pocket_ramp(rig, now) {
    showWhenReady(rig, now, 'pocket_ramp', 'folded');
  },

  bowling_ball(rig, now) {
    showWhenReady(rig, now, 'bowling_ball', 'ball');
    rig.at('ball').rotation.set(now.sway.slide.z.value * 6, now.time * 0.4, -now.sway.slide.x.value * 6);
  },

  yoink_magnet(rig, now) {
    const magnet = rig.at('magnet');
    const pulling = rig.ease('pulling', isOn(now, 'yoink_magnet') ? 1 : 0, 14, now.dt);
    magnet.rotation.y = Math.sin(now.time * 1.1) * 0.5 * (1 - pulling);
    magnet.rotation.x = -0.35 * pulling + Math.sin(now.time * 70) * 0.1 * pulling;
    sizeOf(magnet, isReady(now, 'yoink_magnet') || pulling > 0.1 ? 1 + pulling * 0.45 : 0.82);
  },

  deep_freeze(rig, now) {
    const on = isOn(now, 'deep_freeze');
    rig.at('lid').rotation.x = -1.25 * rig.ease('open', on ? 1 : 0, 9, now.dt);
    rig.at('glow').shown = on || isReady(now, 'deep_freeze');
    if (on) rig.at('still').rotation.z = Math.sin(now.time * 41) * 0.02;
  },

  snooze_button(rig, now) {
    const slot = now.powers.getSlot('snooze_button');
    const on = slot?.isActive ?? false;
    const age = slot && on ? (slot.def.active?.duration ?? 0) - slot.activeRemaining : 99;
    const clock = rig.at('clock');
    const hands = rig.at('hands');
    clock.rotation.z = tremble(age, 1.1, 16) * 0.4;
    clock.position.y += 0.05 * Math.abs(tremble(age, 1.1, 8));
    // Time stands still while it snoozes
    const second = Math.floor(rig.turn('time', on ? 0 : 1, now.dt));
    hands.rotation.z = (-second * TURN) / 12 + clock.rotation.z;
    if (on && age > 1.1) sizeOf(clock, 1 + 0.05 * Math.sin(now.time * 3));
    // One snore after the other drifts up and away
    ['z1', 'z2', 'z3'].forEach((name, i) => {
      const snore = rig.at(name);
      const way = (now.time * 0.45 + i / 3) % 1;
      snore.shown = on && age > 0.6;
      snore.position.set(snore.position.x + 0.1 + Math.sin(way * 9) * 0.07, snore.position.y + 0.45 + way * 0.95, snore.position.z);
      snore.rotation.z = Math.sin(way * 7 + i) * 0.3;
      sizeOf(snore, Math.sin(Math.PI * Math.min(1, way * 1.15)) * (0.8 + way * 0.7));
    });
  },

  wormhole(rig, now) {
    const ready = isReady(now, 'wormhole');
    const swirl = rig.at('swirl');
    const pace = rig.ease('pace', ready ? 3.2 : 0.7, 3, now.dt);
    swirl.rotation.z = -rig.turn('angle', pace, now.dt) % TURN;
    rig.at('ring').rotation.z = (rig.memory.angle * 0.3) % TURN;
    sizeOf(swirl, isOn(now, 'wormhole') ? 1.6 : rig.ease('size', ready ? 1 : 0.55, 4, now.dt));
  },
};

/** What has been thrown on the road comes back once the ability is ready again. */
function showWhenReady(rig: Rig, now: Moment, id: string, name: string): void {
  const joint = rig.at(name);
  const ready = isReady(now, id);
  if (!ready && joint.shown) joint.vanish();
  joint.shown = ready;
}
