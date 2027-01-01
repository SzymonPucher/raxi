import { describe, expect, it } from 'vitest';
import { POLICE } from '../src/core/config/police';
import { CRIMES, Ticket, speedingPrice } from '../src/police/crimes';
import { Trail } from '../src/police/Trail';
import { Wanted, WantedNews, escapeBonus } from '../src/police/Wanted';

const DT = 1 / 60;

/** Lets time pass and collects what happens. */
function wait(wanted: Wanted, seconds: number, inSight: boolean, patience = 1): WantedNews[] {
  const news: WantedNews[] = [];
  for (let i = 0; i < Math.round(seconds / DT); i++) news.push(wanted.update(DT, inSight, patience));
  return news.filter(Boolean);
}

describe('The ticket', () => {
  it('costs $20 at least and $500 at most', () => {
    const ticket = new Ticket();
    ticket.add('speeding', POLICE.speedingMult);
    expect(ticket.fine()).toBe(20);
    expect(ticket.fine(0.25)).toBe(20);
    for (let i = 0; i < 40; i++) ticket.add('person');
    expect(ticket.fine()).toBe(500);
    expect(ticket.fine(3)).toBe(500);
  });

  it('asks more for worse crimes, and counts the one that started the chase', () => {
    const cost = (...crimes: Array<(typeof CRIMES)[number]>) => {
      const ticket = new Ticket();
      for (const crime of crimes) ticket.add(crime, crime === 'speeding' ? 2 : 1);
      return ticket.fine();
    };
    expect(cost('speeding')).toBeGreaterThanOrEqual(POLICE.fineSpeeding);
    expect(cost('car')).toBeLessThan(cost('police'));
    expect(cost('police')).toBeLessThan(cost('person'));
    expect(cost('speeding', 'car')).toBeCloseTo(cost('car') + speedingPrice(2), 0);
    expect(cost('car', 'car')).toBeGreaterThan(cost('car'));
  });

  it('asks more the faster the taxi was, but only once', () => {
    expect(speedingPrice(POLICE.speedingMult)).toBe(POLICE.fineSpeeding);
    expect(speedingPrice(9)).toBe(POLICE.fineSpeedingMax);
    const ticket = new Ticket();
    for (let i = 0; i < 50; i++) ticket.add('speeding', 2);
    const once = ticket.total;
    ticket.add('speeding', 1.6);
    expect(ticket.total).toBe(once);
    ticket.add('speeding', 2.6);
    expect(ticket.total).toBeGreaterThan(once);
  });

  it('knows what is on it, and what came first', () => {
    const ticket = new Ticket();
    expect(ticket.has('car')).toBe(false);
    ticket.add('car');
    ticket.add('police');
    expect(ticket.has('car') && ticket.has('police')).toBe(true);
    expect(ticket.first).toBe('car');
    ticket.clear();
    expect(ticket).toMatchObject({ first: null, total: 0 });
  });

  it('lists whole dollars that add up to the fine', () => {
    const ticket = new Ticket();
    ticket.add('speeding', 1.9);
    ticket.add('car');
    ticket.add('car');
    ticket.add('vandalism');
    ticket.add('fleeing', 23.4);
    for (const mult of [1, 0.4, 0.7, 1.5]) {
      const lines = ticket.list(mult);
      expect(lines.reduce((sum, { dollars }) => sum + dollars, 0)).toBe(ticket.fine(mult));
      for (const { dollars } of lines) expect(Number.isInteger(dollars) && dollars > 0).toBe(true);
    }
    expect(ticket.list().map(({ crime }) => crime)).toEqual(['speeding', 'car', 'vandalism', 'fleeing']);
    expect(ticket.list().find(({ crime }) => crime === 'car')!.count).toBe(2);
  });
});

describe('Being wanted', () => {
  it('starts with the first crime that they see', () => {
    const wanted = new Wanted();
    expect(wait(wanted, 5, false)).toEqual([]);
    expect(wanted.phase).toBe('clear');
    expect(wanted.report('car')).toBe(true);
    expect(wanted.phase).toBe('chase');
    expect(wanted.ticket.first).toBe('car');
    expect(wanted.report('police')).toBe(false);
  });

  it('goes on for as long as they see the taxi, and the fine grows', () => {
    const wanted = new Wanted();
    wanted.report('speeding', 1.6);
    const before = wanted.ticket.total;
    expect(wait(wanted, 60, true)).toEqual([]);
    expect(wanted.phase).toBe('chase');
    expect(wanted.ticket.total).toBeCloseTo(before + 60 * POLICE.fineFleeingPerSecond, 1);
  });

  it('ends once the taxi has been out of sight for long enough', () => {
    const wanted = new Wanted();
    wanted.report('speeding', 1.6);
    expect(wait(wanted, POLICE.loseSight - 0.1, false)).toEqual([]);
    expect(wait(wanted, 0.2, false)).toEqual(['lostSight']);
    expect(wanted.phase).toBe('search');
    expect(wait(wanted, POLICE.searchSeconds - 0.5, false)).toEqual([]);
    expect(wait(wanted, 1, false)).toEqual(['escaped']);
    expect(wanted.phase).toBe('clear');
    expect(wanted.calm).toBeGreaterThan(POLICE.calmAfterEscape - 1);
  });

  it('starts all over again when they see the taxi during the search', () => {
    const wanted = new Wanted();
    wanted.report('speeding', 1.6);
    wait(wanted, POLICE.loseSight + POLICE.searchSeconds * 0.8, false);
    expect(wanted.searchLeft).toBeLessThan(0.25);
    expect(wait(wanted, POLICE.spot * 0.5, true)).toEqual([]);
    expect(wait(wanted, POLICE.spot, true)).toEqual(['spotted']);
    expect(wanted.phase).toBe('chase');
    expect(wait(wanted, POLICE.loseSight + POLICE.searchSeconds * 0.8, false)).toEqual(['lostSight']);
    expect(wanted.phase).toBe('search');
  });

  it('takes less long with other number plates', () => {
    const seconds = (patience: number) => {
      const wanted = new Wanted();
      wanted.report('police');
      wait(wanted, POLICE.loseSight + 0.1, false);
      let time = 0;
      while (wanted.phase === 'search') {
        wanted.update(DT, false, patience);
        time += DT;
      }
      return time;
    };
    expect(seconds(1)).toBeCloseTo(POLICE.searchSeconds, 0);
    expect(seconds(0.7)).toBeCloseTo(POLICE.searchSeconds * 0.7, 0);
  });

  it('gives back more of the clock after a long chase than after a short one', () => {
    expect(escapeBonus(11)).toBe(3);
    expect(escapeBonus(32)).toBe(8);
    expect(escapeBonus(300)).toBe(12);
  });

  it('is still wanted after the page was closed', () => {
    const wanted = new Wanted();
    wanted.report('car');
    for (let i = 0; i < 4; i++) wanted.report('police');
    wait(wanted, 4, false);
    const back = new Wanted();
    back.restore(JSON.parse(JSON.stringify(wanted.save())));
    expect(back.phase).toBe('search');
    expect(back.ticket.fine()).toBe(wanted.ticket.fine());
    expect(back.ticket.first).toBe('car');
    expect(back.searchLeft).toBeCloseTo(wanted.searchLeft, 5);

    wait(back, 40, false);
    expect(back.save()).toBeNull();
    back.restore(undefined);
    expect(back.phase).toBe('clear');
  });

  it('survives a broken save', () => {
    const wanted = new Wanted();
    wanted.restore({ ticket: { car: ['x', null] } } as never);
    expect(wanted.phase).toBe('clear');
    wanted.restore({ ticket: { car: [1, 25] }, search: NaN } as never);
    expect(wanted).toMatchObject({ phase: 'search', searchLeft: 1 });
  });
});

describe('The trail of the taxi', () => {
  it('leads round the corner that it took', () => {
    const trail = new Trail();
    for (let i = 0; i <= 50; i++) trail.mark(i, 0);
    for (let i = 0; i <= 50; i++) trail.mark(50, i);
    const from = trail.nearest(21, 3, 10);
    expect(trail.at(from)).toMatchObject({ z: 0 });
    expect(trail.nearest(0, 200, 10)).toBe(-1);
    // Whoever only sees the first street drives to its end
    const corner = trail.at(trail.furthest(from, (p) => p.z < 1));
    expect(corner.x).toBeGreaterThan(44);
    expect(trail.at(trail.length + 5)).toEqual(trail.at(trail.length - 1));
  });

  it('breaks off when the taxi jumps through a wormhole', () => {
    const trail = new Trail();
    for (let i = 0; i <= 50; i++) trail.mark(i, 0);
    trail.mark(300, 0);
    expect(trail.length).toBe(1);
  });
});
