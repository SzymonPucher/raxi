import { msg, t } from '../../i18n';
import { COLOR, Painter, WIDTH, ease } from './Painter';
import { Scene, covered, step } from './Scene';

const STEER = 1;
const DRIFT = 2;
const POWER = 3;
const BRAKE = 4;
const SHOP = 5;

/** The six things a hand has to know, the same for every way to steer. */
const STEPS = [
  step(1.8, msg('Gas')),
  step(2.4, msg('Steer')),
  step(2.2, msg('Drift through the bend'), 'good'),
  step(2, msg('Fire a power'), 'good'),
  step(1.8, msg('Brake, then reverse')),
  step(2, msg('Break for the garage, with an empty cab')),
];
const SPEEDS = [150, 190, 170, 380, 40, 0];
const ROAD_X = 392;

type Device = (p: Painter, step: number, k: number, time: number) => void;

function controlScene(device: Device): Scene {
  const scene: Scene = {
    steps: STEPS,
    draw(p, index, k, time) {
      p.g.fillStyle = COLOR.dark;
      p.g.fillRect(0, 0, WIDTH, 270);

      p.g.save();
      p.g.beginPath();
      p.g.rect(304, 0, 176, 270);
      p.g.clip();
      p.grass();
      const scroll = covered(scene, SPEEDS, index, k);
      p.road(
        [
          [ROAD_X, -20],
          [ROAD_X, 290],
        ],
        104,
        -scroll
      );
      for (let i = 0; i < 4; i++)
        p.circle(i % 2 ? 318 : 466, ((scroll + i * 80) % 320) - 25, 13, '#3f6b49');

      const sway = Math.sin(k * Math.PI * 2);
      let x = ROAD_X;
      let angle = 0;
      if (index === STEER) {
        x += sway * 26;
        angle = Math.cos(k * Math.PI * 2) * 0.32 * ease(k, 0, 0.1) * (1 - ease(k, 0.9, 1));
      } else if (index === DRIFT) {
        angle = 0.75 * ease(k, 0, 0.25) * (1 - ease(k, 0.8, 1));
        p.line(
          [
            [x - 14, 190],
            [x - 22, 290],
          ],
          'rgba(10,12,16,0.7)',
          5
        );
        p.line(
          [
            [x + 10, 196],
            [x + 2, 290],
          ],
          'rgba(10,12,16,0.7)',
          5
        );
        p.smoke(x - 14, 200, time);
      }
      p.car(x, 165, {
        angle,
        scale: 1.25,
        braking: index === BRAKE,
        flame: index === POWER ? ease(k, 0.1, 0.25) : 0,
      });
      if (index === POWER) p.popup(t('NITRO BOOST!'), ROAD_X, 100, k, COLOR.cyan, 20);
      if (index === SHOP) p.popup(t('FROZEN (BREAK)'), ROAD_X, 100, k, COLOR.cyan, 18);
      p.g.restore();
      p.line(
        [
          [304, 0],
          [304, 270],
        ],
        COLOR.yellow,
        3
      );

      device(p, index, k, time);
    },
  };
  return scene;
}

export const keyboardScene = controlScene((p, index, k) => {
  const left = index === STEER && k > 0.5;
  const right = (index === STEER && k <= 0.5) || index === DRIFT;
  const gas = index <= POWER;
  p.key('Q', 24, 52, 40, index === POWER && k > 0.1 && k < 0.45);
  p.key('W', 70, 52, 40, gas);
  p.key('E', 116, 52, 40, false);
  p.key('R', 162, 52, 40, false);
  p.key('A', 34, 98, 40, left);
  p.key('S', 80, 98, 40, index === BRAKE);
  p.key('D', 126, 98, 40, right);
  p.key('F', 172, 98, 40, false);
  p.key('Shift', 14, 144, 66, index === POWER && k >= 0.45);
  p.key('B', 218, 144, 40, index === SHOP);
  p.key(t('Space'), 86, 190, 126, index === DRIFT);
});

export const touchScene = controlScene((p, index, k) => {
  p.box(12, 48, 280, 174, 18, '#0a0e14', '#5a6980', 4);
  p.box(20, 56, 264, 158, 12, '#26384a');
  p.button('🛒', 42, 78, 13, COLOR.cyan, index === SHOP, 14);

  // The wheel under the left thumb
  const steer =
    index === STEER ? Math.sin(k * Math.PI * 2) : index === DRIFT ? 0.8 * ease(k, 0, 0.2) : 0;
  p.box(34, 168, 100, 26, 13, 'rgba(10,14,20,0.8)', '#8fa1ba', 2);
  p.box(70 + steer * 32, 164, 28, 34, 9, COLOR.yellow);

  // One thumb slides between the buttons on the right
  const places = {
    gas: [256, 184],
    brake: [204, 188],
    drift: [262, 130],
    power: [212, 138],
  } as const;
  const target =
    index === DRIFT
      ? 'drift'
      : index === POWER && k > 0.1 && k < 0.5
        ? 'power'
        : index === BRAKE
          ? 'brake'
          : 'gas';
  p.button(t('GAS'), ...places.gas, 25, COLOR.green, index <= POWER, 14);
  p.button(t('BRAKE'), ...places.brake, 20, COLOR.red, target === 'brake');
  p.button(t('DRIFT'), ...places.drift, 18, COLOR.orange, target === 'drift');
  p.button('🔥', ...places.power, 16, COLOR.cyan, target === 'power', 16);
  if (steer !== 0) p.finger(84 + steer * 32, 184);
  if (index === SHOP) p.finger(42, 82);
  else p.finger(places[target][0], places[target][1] + 5);
});

export const padScene = controlScene((p, index, k) => {
  const { g } = p;
  // Triggers
  p.key('LT', 46, 34, 58, index === BRAKE, 30);
  p.key('RT', 200, 34, 58, index <= POWER, 30);
  // Body
  g.beginPath();
  g.moveTo(70, 72);
  g.bezierCurveTo(100, 64, 204, 64, 234, 72);
  g.bezierCurveTo(276, 80, 294, 200, 268, 222);
  g.bezierCurveTo(240, 236, 224, 178, 196, 176);
  g.lineTo(108, 176);
  g.bezierCurveTo(80, 178, 64, 236, 36, 222);
  g.bezierCurveTo(10, 200, 28, 80, 70, 72);
  g.closePath();
  g.fillStyle = '#2b3648';
  g.fill();
  g.strokeStyle = '#5a6980';
  g.lineWidth = 3;
  g.stroke();

  const steer =
    index === STEER ? Math.sin(k * Math.PI * 2) : index === DRIFT ? 0.9 * ease(k, 0, 0.2) : 0;
  p.circle(78, 110, 22, '#121820', steer ? COLOR.yellow : '#5a6980', 3);
  p.circle(78 + steer * 10, 110, 14, steer ? COLOR.yellow : '#46546b');

  // D-pad: up starts the break
  p.box(108, 128, 12, 36, 3, '#121820');
  p.box(96, 140, 36, 12, 3, '#121820');
  if (index === SHOP) p.box(108, 128, 12, 14, 3, COLOR.yellow, '#fff', 1.5);
  p.circle(186, 146, 14, '#121820', '#5a6980', 3);

  const nitro = index === POWER && k >= 0.45;
  p.button('Y', 228, 88, 11, '#ffca28', false);
  p.button('X', 208, 107, 11, '#42a5f5', index === POWER && !nitro);
  p.button('B', 248, 107, 11, '#ef5350', nitro);
  p.button('A', 228, 126, 11, '#66bb6a', index === DRIFT);
});
