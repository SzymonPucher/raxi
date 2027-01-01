import { afterEach, beforeAll, describe, expect, it } from 'vitest';
import { POLICE } from '../src/core/config/police';
import { PhysicsWorld } from '../src/physics/PhysicsWorld';
import type { Cloud } from '../src/police/Eyes';
import { ChaseScene, EVERYDAY } from './helpers/chase';

beforeAll(() => PhysicsWorld.initRapier());

let scene: ChaseScene;
/** A place on the flat square; north is ahead of the taxi */
const X = 0;
const Z = 300;

const open = (): ChaseScene => (scene = new ChaseScene(X, Z, 0));

afterEach(() => scene?.dispose());

/** Keeps the taxi at a speed for a while, as if the driver had it under control. */
function cruise(s: ChaseScene, seconds: number, speed: number, each?: (time: number) => void): void {
  s.step(seconds, (time) => {
    s.roll(speed);
    each?.(time);
  });
}

/** The speed from which on a patrol comes after the taxi, here. */
function allowed(s: ChaseScene): number {
  s.step(0.12);
  return s.police.warning!.allowed;
}

describe('What starts a chase', () => {
  it('going over 1.5 times the limit next to a patrol car', () => {
    const s = open();
    s.place('police', X + 3, Z - 15);
    const most = allowed(s);
    expect(most).toBeGreaterThan((40 / 3.6) * 1.5);
    cruise(s, 1, most * 0.97);
    expect(s.police.wanted.phase).toBe('clear');
    s.place('police', X + 3, s.taxi.currPosition.z - 15);
    cruise(s, 1, most * 1.06);
    expect(s.news[0]).toMatchObject({ kind: 'chase', crime: 'speeding' });
    expect(s.police.wanted.phase).toBe('chase');
    expect(s.police.cars.length).toBeGreaterThan(0);
  });

  it('but not far away from one, and not behind a house', () => {
    const far = open();
    far.place('police', X + POLICE.speedingRadius + 12, Z - 10);
    cruise(far, 1, 45);
    expect(far.news).toEqual([]);
    far.dispose();

    const hidden = open();
    hidden.place('police', X + 22, Z - 20);
    hidden.wall(X + 10, Z - 20, 2, 45);
    cruise(hidden, 1.2, 45);
    expect(hidden.news).toEqual([]);
  });

  it('hitting a patrol car', () => {
    const s = open();
    s.place('police', X, Z - 14);
    s.roll(12);
    s.step(1.5);
    expect(s.news[0]).toMatchObject({ kind: 'chase', crime: 'police' });
    expect(s.police.fine).toBeGreaterThanOrEqual(POLICE.fineHitPolice);
  });

  it('hitting another car while a patrol car looks on, and only then', () => {
    const s = open();
    s.place('sedan', X, Z - 14);
    s.place('police', X + 20, Z - 30, Math.PI / 2);
    s.roll(12);
    s.step(1.5);
    expect(s.collisions.length).toBeGreaterThan(0);
    expect(s.news[0]).toMatchObject({ kind: 'chase', crime: 'car' });
    s.dispose();

    const alone = open();
    alone.place('sedan', X, Z - 14);
    alone.place('police', X + 20, Z - 30, Math.PI / 2);
    alone.wall(X + 10, Z - 20, 1, 30);
    alone.roll(12);
    alone.step(1.5);
    expect(alone.collisions.length).toBeGreaterThan(0);
    expect(alone.news).toEqual([]);
  });

  it('running somebody over in their view', () => {
    const s = open();
    s.place('police', X + 10, Z + 10);
    s.step(0.2);
    s.police.ranOver(X, 0, Z - 5);
    s.step(0.1);
    expect(s.news[0]).toMatchObject({ kind: 'chase', crime: 'person' });
  });

  it('nothing at all as a ghost, or with a blue light of its own', () => {
    for (const disguise of ['ghost', 'siren'] as const) {
      const s = open();
      s.place('police', X + 4, Z - 15);
      s.taxi.isGhost = disguise === 'ghost';
      s.options = { ...EVERYDAY, disguised: disguise === 'siren' };
      cruise(s, 1.2, 50);
      s.police.ranOver(X, 0, s.taxi.currPosition.z - 2);
      s.step(0.1);
      expect(s.news, disguise).toEqual([]);
      s.dispose();
    }
  });

  it('from half as far with two Police Scanners, and twice as far with a Fake Mustache', () => {
    const noticed = (notice: number, aside: number) => {
      const s = open();
      s.options = { ...EVERYDAY, traits: { ...EVERYDAY.traits, notice } };
      s.place('police', X + aside, Z - 12);
      cruise(s, 0.8, 45);
      const chased = s.heard('chase');
      s.dispose();
      return chased;
    };
    expect(noticed(1, 22)).toBe(true);
    expect(noticed(0.5, 22)).toBe(false);
    expect(noticed(2, 45)).toBe(true);
    expect(noticed(1, 45)).toBe(false);
  });
});

describe('A chase', () => {
  it('ends with a ticket once the taxi stands still next to the police', () => {
    const s = open();
    s.place('police', X + 3, Z + 12);
    s.step(0.1);
    s.police.call();
    s.step(6);
    expect(s.heard('busted')).toBe(true);
    expect(s.police.fine).toBeGreaterThanOrEqual(20);
    s.police.letGo();
    expect(s.police.wanted.phase).toBe('clear');
    expect(s.police.bust).toBe(0);
    // They leave the taxi in peace for a while
    s.news.length = 0;
    cruise(s, 2, 45);
    expect(s.news).toEqual([]);
  });

  it.each([0, 1, 2, 3])('makes way for a taxi that has paid, without touching it again (%i)', (variant) => {
    const s = open();
    const around = [
      [3, 12, 0],
      [-9, -3, -1.2],
      [2, -14, Math.PI],
      [13, 2, 1.7],
    ].slice(0, 1 + variant);
    for (const [x, z, yaw] of around) s.place('police', X + x, Z + z, yaw);
    s.step(0.1);
    s.police.call();
    s.step(8, () => s.heard('busted') && (s.input.handbrake = true));
    expect(s.heard('busted')).toBe(true);
    s.police.letGo();
    s.wait(4);
    s.roll(0);
    s.collisions.length = 0;
    const { x, z } = s.taxi.currPosition;
    s.step(7);
    expect(s.collisions.filter(({ by, joltA }) => !by && joltA > 0.5)).toEqual([]);
    expect(Math.hypot(s.taxi.currPosition.x - x, s.taxi.currPosition.z - z)).toBeLessThan(0.3);
    for (const { car } of s.police.cars) expect(Math.hypot(car.x - x, car.z - z)).toBeGreaterThan(6);
  });

  it('lets go of a taxi that drives away in time', () => {
    const s = open();
    s.place('police', X + 3, Z + 12);
    s.step(0.1);
    s.police.call();
    let most = 0;
    s.step(6, () => (most = Math.max(most, s.police.bust)) > 0.5 && s.roll(14));
    expect(most).toBeGreaterThan(0.5);
    expect(most).toBeLessThan(1);
    expect(s.heard('busted')).toBe(false);
  });

  it('never catches a taxi that stops where no officer is', () => {
    const s = open();
    s.police.call();
    s.step(4);
    expect(s.police.bust).toBe(0);
  });

  it('is taken up by a patrol car that the taxi has left behind', () => {
    const s = open();
    const car = s.place('police', X + 2, Z + 55, 0, 10);
    s.roll(22);
    s.step(0.1);
    s.police.call();
    cruise(s, 1, 22);
    expect(s.police.cars.map((u) => u.car)).toEqual([car]);
    expect(car.active).toBe(true);
  });

  it('draws in every patrol car that gets to see the taxi, but none behind a house', () => {
    const s = open();
    s.wall(X - 12, Z - 15, 1, 12);
    const first = s.place('police', X + 3, Z + 14);
    s.step(0.1);
    s.police.call();
    s.step(2);
    expect(s.police.cars.map((u) => u.car)).toEqual([first]);
    expect(s.heard('joined')).toBe(false);

    const hidden = s.place('police', X - 24, Z - 30, Math.PI);
    // Somebody in uniform looks round, even while driving away
    const passing = s.place('police', X + 20, Z + 25, Math.PI);
    s.step(0.2);
    expect(s.police.cars.map((u) => u.car)).toEqual([first, passing]);
    expect(s.news.filter((n) => n.kind === 'joined')).toHaveLength(1);
    expect(hidden.driver).toBeNull();
  });

  it('notices nothing of the chase from far behind, but joins in when the taxi comes towards it', () => {
    const s = open();
    s.place('police', X + 3, Z + 14);
    s.step(0.1);
    s.police.call();
    const ahead = POLICE.seeAhead - 5;
    const away = s.place('police', X + 4, s.taxi.currPosition.z - ahead, 0);
    s.step(0.2);
    expect(away.driver).toBeNull();
    away.despawn();
    const towards = s.place('police', X + 4, s.taxi.currPosition.z - ahead, Math.PI);
    s.step(0.2);
    expect(s.police.cars.map((u) => u.car)).toContain(towards);
  });

  it('brings more patrol cars into the streets near by, out of sight, and not too many', () => {
    const s = open();
    s.place('police', X + 3, Z + 14);
    s.step(0.1);
    s.police.call();
    const around = () => s.traffic.everyone.filter((c) => c.active && c.spec.kind === 'police').length;
    const most: number[] = [];
    const seen = new Set<number>();
    cruise(s, POLICE.patrolEvery * 9, 3, () => {
      most.push(around());
      for (const car of s.traffic.backup) {
        if (!car.active || seen.has(car.id)) continue;
        seen.add(car.id);
        // Nobody appears right next to the taxi
        expect(Math.hypot(car.x - s.taxi.currPosition.x, car.z - s.taxi.currPosition.z)).toBeGreaterThan(60);
      }
    });
    expect(most[0]).toBe(1);
    expect(seen.size).toBeGreaterThan(1);
    expect(Math.max(...most)).toBeLessThanOrEqual(POLICE.mostAround);
  });

  it('has the road blocked when it drags on, where the taxi cannot see how', () => {
    const s = open();
    // Beyond the next bend, so to speak
    s.wall(X, Z - 70, 40, 1);
    s.place('police', X + 2, Z + 12, 0, 16);
    s.roll(16);
    s.step(0.1);
    s.police.call();
    cruise(s, 1, 16);
    expect(s.heard('roadblock')).toBe(false);
    s.police.wanted.duration = POLICE.roadblockAfter;
    cruise(s, 0.2, 16);
    expect(s.heard('roadblock')).toBe(true);
    const block = s.police.cars.filter((u) => u.order === 'block');
    expect(block).toHaveLength(2);
    const { x, z } = s.taxi.currPosition;
    for (const { car } of block) {
      expect(z - car.z).toBeGreaterThan(80);
      expect(Math.abs(car.x - x)).toBeLessThan(8);
      // Across the road, more or less
      expect(Math.abs(car.dirX)).toBeGreaterThan(0.9);
    }
    // They are not news of their own
    expect(s.heard('joined')).toBe(false);
    cruise(s, 1, 16);
    expect(s.news.filter((n) => n.kind === 'roadblock')).toHaveLength(1);
  });

  it('brings the police cars up to the taxi, and into it', () => {
    const s = open();
    s.place('police', X + 2, Z + 14, 0, 16);
    s.roll(16);
    s.step(0.1);
    s.police.call();
    cruise(s, 10, 16);
    const nearest = Math.min(...s.police.cars.map((u) => u.distance));
    expect(nearest).toBeLessThan(25);
    expect(s.collisions.some(({ car }) => car?.spec.kind === 'police')).toBe(true);
    // Being rammed is not the fault of the taxi
    expect(s.news.some((n) => n.kind === 'crime' && n.crime === 'police')).toBe(false);
  });

  it('tells the driver about speeding once, and not every time it gets worse', () => {
    const s = open();
    s.place('police', X + 2, Z + 20, 0, 20);
    s.roll(20);
    s.step(0.1);
    s.police.call();
    cruise(s, 1.5, 24);
    cruise(s, 1.5, 32);
    const told = s.news.filter((n) => n.kind === 'crime' && n.crime === 'speeding');
    expect(told).toHaveLength(1);
    expect(told[0]).toMatchObject({ dollars: expect.any(Number) });
    expect((told[0] as { dollars: number }).dollars).toBeGreaterThanOrEqual(20);
  });

  it('turns round on the spot in a narrow street, towards the side with more room', () => {
    for (const [left, right] of [[3, 7], [7, 3], [3.2, 3.2]]) {
      const s = open();
      // It drives away from the taxi, with a wall on either side
      s.wall(X - left - 0.5, Z - 20, 0.5, 40);
      s.wall(X + right + 0.5, Z - 20, 0.5, 40);
      const car = s.place('police', X, Z - 8, 0, 11);
      s.step(0.1);
      s.police.call();
      const [unit] = s.police.cars;
      let round = Infinity;
      s.step(2.5, (time) => {
        if (car.dirZ > 0.8 && round === Infinity) round = time;
      });
      expect(round, `${left} m to the left`).toBeLessThan(2);
      expect(unit.drive.battered, 'hit by the wall').toBe(0);
      s.dispose();
    }
  });

  it('is over when nobody has seen the taxi for long enough', () => {
    const s = open();
    const car = s.place('police', X + 3, Z + 20);
    s.step(0.1);
    s.police.call();
    s.step(0.3);
    expect(s.police.wanted.phase).toBe('chase');
    // Far away from everybody, and the next patrol does not turn up yet
    s.taxi.setPositionAndYaw(X + 900, 0.66, Z - 900, 0);
    s.step(2);
    expect(s.heard('lostSight')).toBe(true);
    expect(s.police.searchArea).not.toBeNull();
    expect(car.active && s.police.cars.some((u) => u.sees)).toBe(false);
    for (const spare of s.traffic.backup) if (spare.active) spare.despawn();
    s.step(POLICE.searchSeconds + 1, () => {
      for (const spare of s.traffic.backup) if (spare.active) spare.despawn();
    });
    expect(s.news.find((n) => n.kind === 'escaped')).toMatchObject({ seconds: expect.any(Number) });
    expect(s.police.wanted.phase).toBe('clear');
  });

  it('loses a ghost, and cannot arrest one', () => {
    const s = open();
    s.place('police', X + 3, Z + 10);
    s.step(0.1);
    s.police.call();
    s.step(0.5);
    s.taxi.isGhost = true;
    s.step(3.5);
    expect(s.heard('lostSight')).toBe(true);
    expect(s.heard('busted')).toBe(false);
    // And finds it again as soon as it is solid
    s.taxi.isGhost = false;
    s.step(1);
    expect(s.heard('spotted')).toBe(true);
  });

  it('charges less for a taxi with friends at the station', () => {
    const s = open();
    s.place('police', X + 3, Z + 12);
    s.options = { ...EVERYDAY, traits: { ...EVERYDAY.traits, fine: 0.4 } };
    s.step(0.1);
    s.police.call();
    s.step(0.1);
    for (let i = 0; i < 4; i++) s.police.ranOver(X, 0, Z - 3);
    const full = s.police.wanted.ticket.fine();
    expect(full).toBeGreaterThan(200);
    expect(s.police.fine).toBe(Math.round(s.police.wanted.ticket.total * 0.4));
  });

  it('goes on around the taxi after the page was closed', () => {
    const s = open();
    s.place('police', X + 3, Z + 12);
    s.step(0.1);
    s.police.call();
    s.step(1);
    const saved = JSON.parse(JSON.stringify(s.police.save()));
    const fine = s.police.wanted.ticket.fine();
    s.police.restore(saved);
    expect(s.police.cars).toHaveLength(0);
    expect(s.police.wanted.phase).toBe('search');
    expect(s.police.wanted.ticket.fine()).toBe(fine);
    expect(s.police.searchArea).toMatchObject({ x: s.taxi.currPosition.x });
  });
});

describe('Tricks against the police', () => {
  const cloud = (z: number): Cloud => ({ x: X, z, radius: 4 });

  it('smoke hides the taxi, but not from somebody on its bumper', () => {
    const s = open();
    const car = s.place('police', X, Z + 30);
    const { eyes } = s.police;
    const roof = { x: X, y: 1.2, z: Z };
    expect(eyes.sees(car, roof, 24, 60, 0.5)).toBe(true);
    s.police.setClouds([cloud(Z + 10)]);
    expect(eyes.sees(car, roof, 24, 60, 0.5)).toBe(false);
    s.police.setClouds([cloud(Z + 45)]);
    expect(eyes.sees(car, roof, 24, 60, 0.5)).toBe(true);
    const close = s.place('police', X, Z + 6.5);
    s.police.setClouds([cloud(Z + 2)]);
    expect(eyes.sees(close, roof, 24, 60, 0.5)).toBe(true);
  });

  it('doughnuts stop the one police car that is nearest, for a while', () => {
    const s = open();
    s.place('police', X + 2, Z + 14);
    s.place('police', X - 2, Z + 28);
    s.step(0.1);
    s.police.call();
    s.step(0.3);
    const guest = s.police.hungry(45)!;
    expect(guest).toBe([...s.police.cars].sort((a, b) => a.distance - b.distance)[0]);
    guest.tempt({ x: guest.car.x, z: guest.car.z - 6, seconds: 3 });
    expect(guest).toMatchObject({ alert: false, lit: false, peckish: true });
    expect(s.police.hungry(45)).not.toBe(guest);
    s.step(2.5);
    expect(guest.eating).toBeGreaterThan(0);
    expect(guest.drive.speed).toBeLessThan(2);
    s.step(3.5);
    expect(guest).toMatchObject({ alert: true, peckish: false });
  });

  it('nobody is hungry without a chase', () => {
    const s = open();
    s.place('police', X + 2, Z + 14);
    s.step(0.2);
    expect(s.police.hungry(45)).toBeNull();
  });

  it('oil sends a police car into a spin, and it comes out of it', () => {
    const s = open();
    s.place('police', X + 1, Z + 30);
    s.step(0.1);
    s.police.call();
    cruise(s, 2.5, 18);
    const [unit] = s.police.cars;
    const yaw = unit.car.yaw;
    unit.drive.slip(1.8);
    expect(unit.drive.slipping).toBeGreaterThan(0);
    let turned = 0;
    let last = yaw;
    s.step(2, () => {
      turned += Math.abs(Math.atan2(Math.sin(unit.car.yaw - last), Math.cos(unit.car.yaw - last)));
      last = unit.car.yaw;
    });
    expect(turned).toBeGreaterThan(Math.PI);
    expect(unit.drive.slipping).toBeLessThanOrEqual(0);
    expect(unit.fit).toBe(true);
  });

  it('keeps time with the town when the world runs slower', () => {
    const way = (pace: number) => {
      const s = open();
      s.options = { ...EVERYDAY, pace };
      s.place('police', X + 2, Z + 60);
      s.step(0.1);
      s.police.call();
      const [unit] = s.police.cars;
      const from = unit.car.z;
      s.step(2.5);
      s.dispose();
      return from - unit.car.z;
    };
    expect(way(0.4)).toBeLessThan(way(1) * 0.7);
  });
});
