import { msg, t } from '../../i18n';
import { COLOR, Painter, Point, ease, lerp } from './Painter';
import { Scene, covered, step } from './Scene';

const BLUE = '#2f7bff';

/** A silver patrol car with its blue band, and the light on its roof if it is after somebody. */
function patrol(p: Painter, x: number, y: number, angle: number, time: number, lit = true): void {
  const { g } = p;
  const flash = (time * 3.2) % 1 < 0.5;
  if (lit) {
    g.save();
    g.globalAlpha = 0.28;
    p.circle(x, y, 44, flash ? BLUE : '#8db6ff');
    g.restore();
  }
  p.car(x, y, { angle, color: '#dfe4ea', taxi: false });
  g.save();
  g.translate(x, y);
  g.rotate(angle);
  for (const side of [-12.5, 8.5]) p.box(side, -14, 4, 30, 1, '#1d56c9');
  p.box(-9, -2, 18, 6, 2, '#14181f');
  p.box(-8, -1, 7, 4, 1, lit && flash ? '#6fa8ff' : '#1d4fb3');
  p.box(1, -1, 7, 4, 1, lit && !flash ? '#6fa8ff' : '#1d4fb3');
  g.restore();
}

/** What an officer can see: a wedge of light in front of the car. */
function gaze(p: Painter, x: number, y: number, angle: number, reach: number): void {
  const { g } = p;
  g.save();
  g.globalAlpha = 0.3;
  g.beginPath();
  g.moveTo(x, y);
  g.arc(x, y, reach, angle - Math.PI / 2 - 0.5, angle - Math.PI / 2 + 0.5);
  g.closePath();
  g.fillStyle = '#8db6ff';
  g.fill();
  g.restore();
}

/** What the top of the screen shows: the star flashes while they have to search. */
function wanted(p: Painter, fine: number, time: number, hiding = false): void {
  p.box(150, 10, 180, 40, 12, 'rgba(10,14,20,0.88)', BLUE, 2);
  const shown = !hiding || (time * 2.2) % 1 < 0.55;
  p.text('★', 178, 31, 30, shown ? COLOR.white : '#44506a');
  p.text(t('FINE ${fine}', { fine }), 260, 31, 19, '#dce8ff', { maxWidth: 124 });
}

const ALLEY = 330;
const STREET = 196;

/** Two streets and the houses between them. */
function block(p: Painter): void {
  p.grass();
  p.road(
    [
      [ALLEY, STREET],
      [ALLEY, -20],
    ],
    54
  );
  p.road(
    [
      [-20, STREET],
      [500, STREET],
    ],
    60
  );
  for (const [x, y, w, h] of [
    [30, 62, 110, 84],
    [166, 62, 122, 84],
    [374, 62, 96, 84],
  ])
    p.box(x, y, w, h, 5, '#8a6f5c', '#5d493c', 3);
}

/** From the first blue light to the ticket. */
export const policeScene: Scene = {
  steps: [
    step(2.6, msg('Drive too fast past a patrol car, and it comes after you'), 'bad'),
    step(3, msg('Every patrol car that sees you then joins in'), 'bad'),
    step(2.6, msg('Get out of their sight, and the star flashes')),
    step(2.4, msg('Stay hidden until they give up'), 'good'),
    step(2.6, msg('Stand still next to them, and you get a ticket'), 'bad'),
  ],
  draw(p, index, k, time) {
    if (index <= 1) {
      p.grass();
      const scroll = covered(policeScene, [330, 430, 0, 0, 0], index, k);
      p.road(
        [
          [240, -40],
          [240, 320],
        ],
        150,
        -scroll
      );
      for (let i = 0; i < 6; i++) p.circle(i % 2 ? 110 : 372, ((scroll + i * 60) % 340) - 30, 15, '#3f6b49');
      if (index === 0) {
        // The patrol car drives in the same direction, only slower
        const y = lerp(40, 232, ease(k, 0, 0.8));
        const noticed = k > 0.5;
        const ring = noticed ? COLOR.red : '#8db6ff';
        p.g.save();
        p.g.globalAlpha = 0.2;
        p.circle(276, y, 92, ring);
        p.g.restore();
        p.circle(276, y, 92, '', ring, 2);
        patrol(p, 276, y, 0, time, noticed);
        p.car(206, 150);
        p.box(14, 12, 196, 34, 10, 'rgba(10,14,20,0.88)');
        p.text(t('🚓 PATROL CAR • MAX {speed}', { speed: '75 KM/H' }), 112, 30, 15, COLOR.white, { maxWidth: 180 });
        p.box(14, 50, 96, 30, 10, 'rgba(10,14,20,0.88)');
        p.text('98 KM/H', 62, 66, 17, COLOR.red);
        p.popup(`🚨 ${t('SPEEDING')}!`, 240, 126, (k - 0.5) / 0.5, COLOR.red, 27);
        return;
      }
      const sway = Math.sin(time * 2.6) * 16;
      patrol(p, 284, 226 + Math.sin(time * 4) * 4, -0.06, time);
      // Another one comes the other way, sees the taxi, turns round and joins in
      const noticed = k > 0.34;
      const turned = ease(k, 0.38, 0.62);
      const y = lerp(-60, 96, ease(k, 0, 0.4)) + 210 * ease(k, 0.38, 0.66) - 76 * ease(k, 0.68, 0.95);
      if (k > 0.12 && !noticed) gaze(p, 196, y, Math.PI, 110);
      patrol(p, 196 - 26 * Math.sin(turned * Math.PI), y, Math.PI * (1 - turned), time + 0.3, noticed);
      p.car(246 + sway, 148, { angle: Math.cos(time * 2.6) * 0.16 });
      p.popup(t('🚓 ANOTHER PATROL JOINS IN!'), 240, 122, (k - 0.36) / 0.6, COLOR.red, 23);
      wanted(p, 38 + Math.round(k * 4), time);
      return;
    }

    if (index === 4) {
      p.grass();
      p.road(
        [
          [-20, 166],
          [500, 166],
        ],
        96
      );
      const [x, y] = [lerp(150, 236, ease(k, 0, 0.22)), 168];
      patrol(p, lerp(40, 168, ease(k, 0, 0.3)), 152, Math.PI / 2 + 0.25, time);
      patrol(p, lerp(470, 296, ease(k, 0.02, 0.3)), 184, -Math.PI / 2 + 0.45, time + 0.3);
      p.car(x, y, { angle: Math.PI / 2, braking: true });
      const caught = ease(k, 0.3, 0.68);
      p.box(128, 14, 224, 44, 12, 'rgba(10,14,20,0.88)');
      p.text(t('🚔 THEY HAVE YOU — DRIVE!'), 240, 28, 14, COLOR.white, { maxWidth: 204 });
      p.bar(144, 41, 192, 9, caught, COLOR.red);
      if (k > 0.7) {
        const come = ease(k, 0.7, 0.78);
        p.g.save();
        p.g.globalAlpha = come;
        p.g.translate(240, 166);
        p.g.rotate(-0.06);
        p.box(-104, -46, 208, 92, 8, '#fdf6df', '#1d56c9', 4);
        p.box(-104, -46, 208, 24, 8, '#1d56c9');
        p.text(t('PENALTY TICKET'), 0, -33, 15, COLOR.white, { maxWidth: 190 });
        p.text('$120', 0, 14, 44, '#c62828');
        p.g.restore();
      }
      return;
    }

    block(p);
    const hidden: Point = [ALLEY, 92];
    if (index === 2) {
      const way = ease(k, 0, 0.62) * (270 + 104);
      const x = Math.min(ALLEY, 60 + way);
      const y = Math.min(STREET, STREET - (way - 270));
      const chaser = lerp(-60, 540, ease(k, 0.02, 1));
      if (k < 0.45) gaze(p, chaser, STREET, Math.PI / 2, 120);
      patrol(p, chaser, STREET, Math.PI / 2, time);
      p.car(x, y, { angle: (Math.PI / 2) * (1 - ease(way, 246, 294)) });
      p.popup(t('OUT OF SIGHT — STAY HIDDEN'), 240, 130, (k - 0.5) / 0.5, '#b3c7ff', 21);
      wanted(p, 45, time, k > 0.45);
      return;
    }
    const x = lerp(560, -90, ease(k, 0, 0.9));
    gaze(p, x, STREET, -Math.PI / 2 + 0.12 * Math.sin(time * 3), 130);
    patrol(p, x, STREET, -Math.PI / 2, time, false);
    p.car(hidden[0], hidden[1], { braking: true });
    const free = k > 0.72;
    if (!free) wanted(p, 45, time, true);
    p.bar(hidden[0] - 24, hidden[1] + 36, 48, 7, 1 - ease(k, 0, 0.72), '#8db6ff');
    p.popup(t('YOU LOST THE POLICE!'), 240, 140, (k - 0.7) / 0.3, COLOR.green, 27);
    if (free) p.circle(hidden[0], hidden[1], 34 + 20 * ((time * 1.4) % 1), '', COLOR.green, 3);
  },
};
