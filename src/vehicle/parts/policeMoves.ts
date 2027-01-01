import * as THREE from 'three';
import {
  type Move,
  TURN,
  bendLikeAntenna,
  easeOut,
  flutter,
  hangLoose,
  isOn,
  showWhenReady,
  sizeOf,
  tremble,
} from './motion';

const UP = new THREE.Vector3(0, 1, 0);
/** Metres that the TV helicopter flies to the side of its pad and above it, out of the driver's view */
const ASIDE = 1.15;
const HIGH = 0.95;

const spin = new THREE.Quaternion();

/** The parts of the powers for a taxi that the police are after. */
export const POLICE_MOVES: Record<string, Move> = {
  police_scanner(rig, now) {
    const { wanted } = now.sense;
    bendLikeAntenna(rig.at('whip'), now, 1);
    sizeOf(rig.at('led'), wanted && (now.time * 2.2) % 1 < 0.5 ? 1 : 0);
    rig.at('2.dish').rotation.y = rig.turn('angle', wanted ? 4 : 1.2, now.dt) % TURN;
  },

  uncle_in_uniform(rig, now) {
    const wanted = Number(now.sense.wanted);
    const head = rig.at('head');
    hangLoose(head, now, 0.55);
    // Tut, tut: he shakes his head over every chase
    head.rotation.y = tremble(rig.sinceChange('wanted', wanted, now.dt), 1.8, 2.2) * 0.8;
    const signals = rig.ease('signals', wanted, 4, now.dt);
    rig.at('2.paddle').rotation.z = (0.12 + 0.2 * Math.sin(now.time * 8)) * signals;
  },

  fake_plates(rig, now) {
    const { wanted, hunted } = now.sense;
    const unseen = wanted && !hunted ? 1 : 0;
    // A new one every time that nobody is looking
    if (rig.sinceChange('unseen', unseen, now.dt) === 0 && unseen) rig.turn('plate', 1, 1);
    rig.at('plate').rotation.x = (rig.ease('roll', rig.memory.plate ?? 0, 6, now.dt) * TURN) / 3;
  },

  smoke_screen(rig, now) {
    showWhenReady(rig, now, 'smoke_screen', 'tops');
    const smoke = rig.at('smoke');
    smoke.shown = isOn(now, 'smoke_screen');
    const puff = 0.14 * Math.sin(now.time * 31);
    smoke.stretch.set(1 + puff, 1.15 - puff, 1 + puff);
  },

  oil_slick(rig, now) {
    const pouring = isOn(now, 'oil_slick');
    const tipped = rig.ease('tipped', pouring ? 1 : 0, pouring ? 14 : 3.5, now.dt);
    rig.at('drum').rotation.x = tipped * 1.15;
  },

  doughnut_box(rig, now) {
    for (const name of ['still', 'lid']) showWhenReady(rig, now, 'doughnut_box', name);
    rig.at('lid').rotation.x = Math.abs(now.sway.dangle.x.value) * 0.5;
    // The officers get the doughnuts, the driver keeps the coffee
    const coffee = rig.at('coffee');
    coffee.shown = !rig.at('still').shown;
    coffee.position.set(0, 0, 0);
  },

  getaway_driver(rig, now) {
    const wanted = Number(now.sense.wanted);
    const age = rig.sinceChange('wanted', wanted, now.dt);
    const size = rig.ease('size', 1 + wanted * 0.22, 5, now.dt);
    const bag = rig.at('bag');
    const jolt = 0.16 * tremble(age, 0.7, 4);
    bag.stretch.set(size * (1 - jolt * 0.5), size * (1 + jolt), size * (1 - jolt * 0.5));
    const notes = rig.at('notes');
    notes.position.y *= bag.stretch.y;
    notes.rotation.z = flutter(now, 0) * 0.5;
  },

  wanted_poster(rig, now) {
    const { wanted, hunted } = now.sense;
    const star = rig.at('star');
    star.shown = wanted;
    // It flashes while the police have to look for the taxi, just like the one at the top of the screen
    sizeOf(star, hunted ? 1.06 + 0.1 * Math.sin(now.time * 9) : 0.8 + 0.3 * Math.sin(now.time * 7));
  },

  breaking_news(rig, now) {
    const { hunted, onBreak, speedKmh } = now.sense;
    const filming = hunted && !onBreak;
    const up = rig.ease('up', filming ? 1 : 0, filming ? 1.8 : 1.3, now.dt);
    const pace = rig.ease('pace', filming ? 38 : 1, 2.5, now.dt);
    const aside = rig.place.x < 0 ? -1 : 1;
    const heli = rig.at('heli');
    const rotor = rig.at('rotor');
    const shaft = rotor.rest.clone().sub(heli.rest);
    heli.position.x += aside * ASIDE * easeOut(up) * up + Math.sin(now.time * 1.3) * 0.16 * up;
    heli.position.y += HIGH * up + Math.sin(now.time * 2.1) * 0.06 * up;
    heli.position.z += Math.sin(now.time * 0.9) * 0.2 * up;
    // At ease it shows its side, in the air it looks where the taxi is going
    heli.rotation.y = aside * (1 - up) * 1.1 + Math.sin(now.time * 0.8) * 0.3 * up;
    heli.rotation.x = -Math.min(0.35, speedKmh / 400) * up;
    heli.rotation.z = -Math.cos(now.time * 1.3) * 0.16 * up;
    rotor.position.copy(shaft).applyEuler(heli.rotation).add(heli.position);
    spin.setFromAxisAngle(UP, rig.turn('angle', pace, now.dt) % TURN);
    rotor.quaternion.copy(heli.quaternion).multiply(spin);
  },
};
