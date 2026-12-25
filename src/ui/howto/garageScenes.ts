import { msg, t } from '../../i18n';
import { BUILDS, BuildId } from '../../powers/builds';
import { defaultPowerRegistry } from '../../powers/PowerRegistry';
import { drawPowerPicture } from '../PowerPicture';
import { COLOR, HEIGHT, Painter, Point, WIDTH, ease, lerp } from './Painter';
import { Scene, step } from './Scene';

const CARD = { w: 118, h: 158 };

function card(
  p: Painter,
  id: string,
  x: number,
  y: number,
  look: { chosen?: boolean; scale?: number; build?: BuildId } = {}
): void {
  const power = defaultPowerRegistry.get(id);
  if (!power) return;
  const { chosen = false, scale = 1 } = look;
  const { g } = p;
  g.save();
  g.translate(x + CARD.w / 2, y + CARD.h / 2);
  g.scale(scale, scale);
  g.translate(-CARD.w / 2, -CARD.h / 2);
  p.box(0, 0, CARD.w, CARD.h, 10, '#1b2230', chosen ? COLOR.yellow : '#4a5a74', chosen ? 4 : 2);
  g.save();
  g.beginPath();
  g.roundRect(3, 3, CARD.w - 6, 92, 7);
  g.clip();
  p.box(0, 0, CARD.w, 96, 0, '#2a3547');
  drawPowerPicture(g, id, 3, 3, CARD.w - 6, 92);
  g.restore();
  p.text(t(power.name), CARD.w / 2, 112, 15, COLOR.white, { maxWidth: CARD.w - 14 });
  const build = look.build ?? power.builds?.[0];
  if (build) {
    const { icon, name, color } = BUILDS[build];
    p.box(10, 126, CARD.w - 20, 22, 11, 'rgba(255,255,255,0.08)', color, 1.5);
    p.text(`${icon} ${t(name)}`, CARD.w / 2, 138, 12, color, { body: true, maxWidth: CARD.w - 34 });
  }
  g.restore();
}

/** A draft, a second card of the same colour, and the pair the two make. */
export const powerScene: Scene = {
  steps: [
    step(2.2, msg('Some rides end with three cards')),
    step(2, msg('Pick one, and it is yours for the shift'), 'good'),
    step(2.4, msg('Cards of one color belong together')),
    step(2.8, msg('Some of them make a pair that does even more'), 'good'),
  ],
  draw(p, index, k, time) {
    const { g } = p;
    g.fillStyle = '#141b26';
    g.fillRect(0, 0, WIDTH, HEIGHT);
    const xs = [42, 181, 320];
    if (index <= 1) {
      p.text(t('⚡ POWER DRAFT #{number}', { number: 1 }), 240, 26, 22, COLOR.yellow);
      ['tip_jar', 'hot_rims', 'sticky_tires'].forEach((id, i) => {
        const come = index === 0 ? ease(k, 0.08 + i * 0.12, 0.35 + i * 0.12) : 1;
        const picked = index === 1 && i === 1;
        const gone = index === 1 && !picked ? ease(k, 0.35, 0.6) : 0;
        g.save();
        g.globalAlpha = come * (1 - gone);
        const lift = picked ? 1 + 0.12 * ease(k, 0.1, 0.35) : 1;
        card(p, id, xs[i], 56 + (1 - come) * 60 + gone * 40, { chosen: picked, scale: lift });
        g.restore();
      });
      if (index === 1 && k < 0.6) p.finger(240, lerp(250, 190, ease(k, 0, 0.25)));
      return;
    }
    const join = index === 3 ? ease(k, 0, 0.25) : 0;
    const left = lerp(70, 116, join);
    const right = lerp(292, 246, join);
    const come = index === 2 ? ease(k, 0.05, 0.35) : 1;
    const { color, icon } = BUILDS.sideways;
    p.text(index === 2 ? `${icon} ${t(BUILDS.sideways.name)}` : '', 240, 26, 22, color);
    if (index === 2) {
      const pulse = 0.5 + 0.5 * Math.sin(time * 6);
      p.line(
        [
          [left + CARD.w, 128],
          [right, 128],
        ],
        color,
        3 + 3 * pulse * come,
        [8, 7],
        -time * 30
      );
    }
    card(p, 'hot_rims', left, 48, { chosen: index === 3 });
    g.save();
    g.globalAlpha = come;
    card(p, 'wrecking_ball', right + (1 - come) * 70, 48, {
      chosen: index === 3,
      build: 'sideways',
    });
    g.restore();
    if (index === 3) {
      const land = ease(k, 0.25, 0.4);
      g.save();
      g.globalAlpha = land;
      p.box(74, 214, 332, 46, 12, COLOR.yellow);
      p.text(`📓 ${t('Swing Dance')}`, 240, 238, 25, '#111', { maxWidth: 312 });
      g.restore();
    }
  },
};

/** From the first bump to the garage and back. */
export const garageScene: Scene = {
  steps: [
    step(2.2, msg('Every crash damages the taxi'), 'bad'),
    step(2.2, msg('Under 50% it gets slower and smokes'), 'bad'),
    step(2, msg('Start a break with an empty cab: the clock stops'), 'good'),
    step(2.6, msg('Follow the cyan line into a garage')),
    step(2.6, msg('Repair the taxi and buy powers'), 'good'),
  ],
  draw(p, index, k, time) {
    p.grass();
    const garage: Point = [410, 88];
    p.box(180, 30, 110, 70, 5, '#8a6f5c', '#5d493c', 3);
    p.road(
      [
        [-20, 190],
        [410, 190],
        [410, 60],
      ],
      60
    );
    p.box(362, 6, 96, 56, 6, '#ffcc00', '#14181f', 3);
    p.box(382, 26, 56, 38, 3, '#222b38');
    p.text('RAXI', 410, 17, 16, '#111');

    const drive = index === 3 ? ease(k) * 422 : index === 4 ? 422 : 0;
    const base = [lerp(20, 96, ease(k, 0, 0.35)), lerp(96, 110, k), 110, 110, 110][index];
    const x = Math.min(410, base + drive);
    const y = index >= 3 ? Math.max(garage[1], 190 - Math.max(0, drive - 300)) : 190;
    const angle = (Math.PI / 2) * (1 - ease(drive, 280, 325));
    if (index === 0)
      p.car(130, 190, { angle: Math.PI / 2, color: '#c8d0da', taxi: false, braking: true });
    if (index >= 2) {
      const way: Point[] = y < 190 ? [[x, y], garage] : [[x, y], [410, 190], garage];
      if (index < 4) p.line(way, COLOR.cyan, 7, [16, 9], -time * 40);
      p.ring(garage[0], garage[1], 28, COLOR.cyan, time);
    }
    if (index >= 1 && index <= 3) p.smoke(x - 6, y - 20, time, 'rgba(190,196,204,0.55)', 6);
    p.car(index === 0 && k > 0.35 ? 76 : x - (index === 0 ? 20 : 0), y, {
      angle,
      braking: index === 2,
    });
    if (index === 0) p.crash(104, 190, (k - 0.33) / 0.4);

    // Condition and clock, as on the screen of the game
    const condition = [
      lerp(62, 48, ease(k, 0.35, 0.5)),
      45,
      45,
      45,
      lerp(45, 100, ease(k, 0.2, 0.6)),
    ][index];
    const color = condition < 50 ? COLOR.red : condition < 75 ? COLOR.orange : COLOR.green;
    p.box(12, 12, 150, 44, 10, 'rgba(10,14,20,0.88)');
    p.text(t('CAR CONDITION'), 22, 25, 13, COLOR.muted, { align: 'left', maxWidth: 82 });
    p.text(`${Math.round(condition)}%`, 152, 25, 15, color, { align: 'right' });
    p.bar(22, 38, 130, 9, condition / 100, color);
    const frozen = index >= 2;
    p.clock(frozen ? 47 : [51, 49][index] - k * 2, 87, 92, 38, frozen ? COLOR.cyan : COLOR.yellow);
    if (frozen) p.text('❄️', 87 + 66, 92, 24);

    if (index === 2) p.popup(t('BREAK MODE — TIMER FROZEN'), 240, 150, k, COLOR.cyan, 24);
    if (index === 4) {
      p.popup(t('🛠️ REPAIR FULL (${cost})', { cost: 55 }), 240, 158, k / 0.55, COLOR.green, 22);
      if (k > 0.45) {
        p.g.save();
        p.g.globalAlpha = ease(k, 0.45, 0.6);
        card(p, 'nitro_tank', 200, 100, { chosen: true });
        p.g.restore();
      }
    }
  },
};
