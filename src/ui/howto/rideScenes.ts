import { msg, num, t } from '../../i18n';
import { BALANCE } from '../../core/config/balance';
import { PASSENGER_TYPES, PassengerTypeId } from '../../gameplay/Passenger';
import { COLOR, HEIGHT, Point, WIDTH, ease, lerp } from './Painter';
import { Scene, covered, step } from './Scene';

const FARE_ROAD: readonly Point[] = [
  [-20, 200],
  [370, 200],
  [370, -20],
];

/** A ride from the ring to the green light. */
export const fareScene: Scene = {
  steps: [
    step(2.4, msg('Stop inside a colored ring')),
    step(1.8, msg('Your passenger gets in and the clock gains time'), 'good'),
    step(3.2, msg('Follow the green arrow')),
    step(1.8, msg('Stop in the green light: paid!'), 'good'),
  ],
  draw(p, index, k, time) {
    p.grass();
    for (const [x, y, w, h] of [
      [40, 30, 90, 76],
      [160, 40, 120, 66],
      [420, 40, 80, 80],
      [200, 240, 130, 60],
      [420, 160, 80, 90],
    ]) {
      p.box(x, y, w, h, 5, '#8a6f5c', '#5d493c', 3);
      p.line(
        [
          [x, y + h / 2],
          [x + w, y + h / 2],
        ],
        '#6f5848',
        3
      );
    }
    p.road(FARE_ROAD, 58);

    const start: Point = [150, 200];
    const goal: Point = [370, 62];
    let x = start[0];
    let y = start[1];
    let angle = Math.PI / 2;
    if (index === 0) x = lerp(20, start[0], ease(k, 0, 0.75));
    if (index === 2) {
      const way = ease(k) * (220 + 138);
      x = Math.min(goal[0], start[0] + way);
      y = Math.min(200, 200 - (way - 220));
      angle = (Math.PI / 2) * (1 - ease(way, 195, 245));
    }
    if (index === 3) [x, y, angle] = [goal[0], goal[1], 0];

    if (index >= 1) {
      const rest: Point[] = y < 200 ? [[x, y], goal] : [[x, y], [370, 200], goal];
      p.line(rest, 'rgba(0,230,118,0.85)', 7, [16, 9], -time * 40);
      p.ring(goal[0], goal[1], 30, COLOR.green, time);
    }
    if (index <= 1) p.ring(start[0], start[1], 34, COLOR.green, time);
    p.car(x, y, { angle, braking: index === 0 ? k > 0.45 : index === 3 });

    if (index === 0) p.person(150, 158, '#42a5f5', time);
    if (index === 1 && k < 0.5) p.person(150, lerp(158, 192, ease(k, 0.05, 0.45)), '#42a5f5');
    if (index === 1) p.popup('+14 s', 150, 160, (k - 0.45) / 0.55, COLOR.green, 26);
    if (index === 2) p.arrow(x, y - (y > 190 ? 48 : 58), y > 190 ? angle : 0, COLOR.green, 1.1);
    if (index === 3) {
      p.person(lerp(370, 330, ease(k, 0.05, 0.4)), 62, '#42a5f5');
      p.popup('+$22', 330, 112, (k - 0.2) / 0.8, COLOR.yellow, 28);
      p.popup('+12 s', 420, 112, (k - 0.3) / 0.7, COLOR.green, 26);
    }

    // What the colours of the rings say
    const metres = (m: number): string => (m >= 1000 ? `${num(m / 1000)} km` : `${m} m`);
    const [near, far] = [metres(BALANCE.passengerShortDist), metres(BALANCE.passengerMediumDist)];
    const legend = [
      [COLOR.green, `< ${near}`],
      [COLOR.yellow, `< ${far}`],
      [COLOR.red, `> ${far}`],
    ];
    p.box(8, 236, 262, 28, 9, 'rgba(10,14,20,0.85)');
    legend.forEach(([color, text], i) => {
      p.circle(24 + i * 84, 250, 6, '', color, 3);
      p.text(text, 35 + i * 84, 251, 14, COLOR.white, { align: 'left' });
    });
  },
};

/** What the shift clock does in the course of a shift. */
export const clockScene: Scene = {
  steps: [
    step(2, msg('It waits for your first passenger')),
    step(2, msg('Every pickup adds time'), 'good'),
    step(2.2, msg('Then it runs, whatever you do')),
    step(2, msg('Every delivery adds time, more for a good grade'), 'good'),
    step(2.6, msg('Above 3:00 the rest turns into cash'), 'good'),
    step(2.4, msg('At 0:00 the shift is over'), 'bad'),
  ],
  draw(p, index, k, time) {
    p.g.fillStyle = '#16202c';
    p.g.fillRect(0, 0, WIDTH, HEIGHT);
    const speeds = [0, 0, 260, 0, 0, 260];
    const scroll = covered(clockScene, speeds, index, k);
    p.road(
      [
        [-20, 218],
        [500, 218],
      ],
      56,
      scroll
    );
    const over = index === 5 && k > 0.55;
    p.car(200, 218, { angle: Math.PI / 2, braking: over || index === 1 || index === 3 });
    if (index === 0) p.person(268, 176, '#42a5f5', time);
    if (index === 1 && k < 0.35)
      p.person(lerp(268, 212, ease(k, 0, 0.3)), lerp(176, 208, ease(k, 0, 0.3)), '#42a5f5');
    if (index === 3 || index === 4) p.ring(200, 218, 34, COLOR.green, time);

    const start = BALANCE.shiftStartTime;
    const limit = BALANCE.payOutTimeAbove;
    const seconds = [
      start,
      lerp(start, start + 14, ease(k, 0.2, 0.6)),
      lerp(start + 14, 52, k),
      lerp(52, 71, ease(k, 0.2, 0.6)),
      lerp(limit + 24, limit, ease(k, 0.35, 0.85)),
      lerp(6, 0, Math.min(1, k / 0.55)),
    ][index];
    const low = index === 5;
    const gains = index === 1 || index === 3;
    const beat = low && !over ? 1 + 0.05 * Math.abs(Math.sin(time * 9)) : 1;
    p.clock(seconds, 240, 92, 62 * beat, low ? COLOR.red : gains ? COLOR.green : COLOR.yellow);
    if (index === 0) p.text('⏸', 352, 92, 34, COLOR.muted);
    if (index === 1) p.popup('+14 s', 380, 100, (k - 0.15) / 0.85, COLOR.green, 32);
    if (index === 3) p.popup('+19 s', 380, 100, (k - 0.15) / 0.85, COLOR.green, 32);
    if (index === 4)
      p.popup(`+$${24 * BALANCE.payOutPerSecond}`, 380, 100, (k - 0.35) / 0.65, COLOR.yellow, 34);
    if (over) {
      p.box(0, 141, WIDTH, 42, 0, 'rgba(10,14,20,0.75)');
      p.text(t('SHIFT OVER!'), 240, 163, 32, COLOR.red);
    }
  },
};

/** How a ride earns style, and what a crash does to the combo. */
export const styleScene: Scene = {
  steps: [
    step(2.4, msg('Drift'), 'good'),
    step(2.2, msg('Pass another car by a hair'), 'good'),
    step(2.4, msg('Fly over a hill'), 'good'),
    step(2.4, msg('Take a bend at 120 km/h or more'), 'good'),
    step(2, msg('A crash breaks the combo'), 'bad'),
  ],
  draw(p, index, k, time) {
    p.grass();
    const scroll = time * 330;
    // In the bend the road itself swings aside
    const bend = index === 3 ? Math.sin(k * Math.PI) : 0;
    const road: Point[] = [];
    for (let y = -30; y <= 300; y += 15)
      road.push([200 + bend * 0.0011 * (y - 175) ** 2 * (y < 175 ? 1 : 0.2), y]);
    p.road(road, 150, -scroll);
    for (let i = 0; i < 6; i++)
      p.circle(i % 2 ? 88 : 322 + bend * 40, ((scroll + i * 60) % 340) - 30, 15, '#3f6b49');

    let x = 232;
    let angle = 0;
    let height = 0;
    if (index === 0) {
      angle = 0.8 * ease(k, 0, 0.2) * (1 - ease(k, 0.85, 1));
      p.line(
        [
          [x - 16, 200],
          [x - 26, 290],
        ],
        'rgba(10,12,16,0.75)',
        6
      );
      p.line(
        [
          [x + 12, 206],
          [x + 2, 290],
        ],
        'rgba(10,12,16,0.75)',
        6
      );
      p.smoke(x - 14, 205, time);
      p.popup(`${t('DRIFT')} +12`, x, 118, (k - 0.25) / 0.75, COLOR.orange);
    }
    if (index === 1) {
      const y = lerp(-60, 340, k);
      p.car(x - 34, y, { color: '#5c8fd6', taxi: false, angle: Math.PI, scale: 1.2 });
      p.popup(`${t('NEAR MISS')} +17`, x, 118, (k - 0.55) / 0.45, COLOR.cyan);
    }
    if (index === 2) {
      height = Math.sin(Math.PI * ease(k, 0.12, 0.72)) * 3;
      p.box(158, lerp(60, 330, ease(k, 0, 0.35)), 84, 16, 4, '#d8c08a', '#8d7a4d', 3);
      p.popup(t('AIRTIME {airtime}s', { airtime: '1.4' }), x, 118, (k - 0.5) / 0.5, COLOR.yellow);
    }
    if (index === 3) {
      angle = 0.42 * bend;
      p.popup(t('CORNER {speed} KM/H', { speed: 134 }), 200, 100, (k - 0.45) / 0.55, COLOR.green);
    }
    if (index === 4) {
      const y = Math.min(118, lerp(-60, 118, k / 0.3));
      p.car(x + 2, y, {
        color: '#c8d0da',
        taxi: false,
        scale: 1.2,
        braking: true,
        angle: k > 0.3 ? 0.3 : 0,
      });
      p.crash(x, 142, (k - 0.3) / 0.5);
      if (k > 0.3) x += Math.sin(k * 90) * 3 * (1 - k);
    }
    p.car(x, 175, { angle, scale: 1.2, height, braking: index === 4 });

    const broken = index === 4 && k > 0.3;
    const links = [2, 4, 7, 12, 12][index];
    const mult = broken ? 1 : Math.min(BALANCE.styleComboMax, 1 + links * BALANCE.styleComboStep);
    p.box(352, 78, 116, 96, 14, 'rgba(10,14,20,0.88)', broken ? COLOR.red : COLOR.yellow, 3);
    p.text(t('COMBO'), 410, 100, 17, COLOR.muted);
    p.text(`×${num(mult.toFixed(1))}`, 410, 138, 40, broken ? COLOR.red : COLOR.yellow);
  },
};

/** What a passenger looks at, and how that turns into a grade. */
export function passengerScene(id: PassengerTypeId): Scene {
  const type = PASSENGER_TYPES[id];
  const shirt = `#${type.shirtColor.toString(16).padStart(6, '0')}`;
  const bars = [
    { name: msg('Speed'), share: type.weights.speed, color: COLOR.cyan },
    { name: msg('Style'), share: type.weights.style, color: COLOR.orange },
    { name: msg('Safety'), share: type.weights.safety, color: COLOR.green },
  ];
  return {
    steps: [
      step(2.6, msg('What counts for this passenger')),
      step(2.8, msg('Drive that way for a top grade'), 'good'),
    ],
    draw(p, index, k, time) {
      p.g.fillStyle = '#16202c';
      p.g.fillRect(0, 0, WIDTH, HEIGHT);
      p.circle(100, 100, 58, '#2b3a50', shirt, 6);
      p.text(type.emoji, 100, 104 + Math.sin(time * 3) * 3, 62);
      p.text(t(type.name), 100, 182, 24, COLOR.white, { maxWidth: 180 });
      if (type.cashMult >= 1.3)
        p.text(t('Fare ×{mult}', { mult: type.cashMult }), 100, 212, 20, COLOR.green);
      bars.forEach(({ name, share, color }, i) => {
        const y = 62 + i * 54;
        const main = share === Math.max(...bars.map((b) => b.share));
        p.text(t(name), 206, y, 19, main ? COLOR.white : COLOR.muted, { align: 'left' });
        p.text(`${Math.round(share * 100)}%`, 456, y, 19, main ? color : COLOR.muted, {
          align: 'right',
        });
        p.bar(
          206,
          y + 14,
          250,
          12,
          index === 0 ? share * ease(k, 0.1 + i * 0.1, 0.5 + i * 0.1) : share,
          color
        );
      });
      const line = type.lines[index === 0 ? 'pickup' : 'happy'][0];
      p.box(190, 212, 280, 42, 12, COLOR.white);
      p.text(t(line), 330, 234, 17, '#111', { body: true, maxWidth: 262 });
      if (index === 1) {
        const land = ease(k, 0.1, 0.25);
        p.g.save();
        p.g.globalAlpha = land;
        p.g.translate(146, 52);
        p.g.rotate(-0.2);
        p.g.scale(2 - land, 2 - land);
        p.circle(0, 0, 30, COLOR.dark, COLOR.yellow, 5);
        p.text('S', 0, 2, 40, COLOR.yellow);
        p.g.restore();
      }
    },
  };
}
