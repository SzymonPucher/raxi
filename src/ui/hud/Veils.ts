import { PowerManager } from '../../powers/PowerManager';

const FROST_WIDTH = 960;
const FROST_HEIGHT = 540;
/** From this many percent on, the fuse of the ticking bomb lights up the whole cab */
const SHORT_FUSE = 75;

const running = (id: string) => (powers: PowerManager) => powers.getSlot(id)?.isActive === true;

const VEILS: Array<[look: string, on: (powers: PowerManager) => boolean]> = [
  ['frost', running('deep_freeze')],
  ['bullet-time', running('flux_capacitor')],
  ['mist', running('ghost_cab')],
  ['sleep', running('snooze_button')],
  ['blaze', running('rocket_booster')],
  ['fuse', (powers) => powers.getStacks('ticking_bomb') > 0 && powers.getCounter('ticking_bomb') >= SHORT_FUSE],
];

/** Colour around the edges of the screen while a power is at work, like frost on the windows. */
export class Veils {
  private readonly layers: Array<{ el: HTMLDivElement; on: (powers: PowerManager) => boolean }>;
  private frosted = false;

  constructor(parent: HTMLElement) {
    this.layers = VEILS.map(([look, on]) => {
      const el = document.createElement('div');
      el.className = `fx-veil ${look}`;
      parent.appendChild(el);
      return { el, on };
    });
  }

  /** Without powers, as in the menus, all of them lift. */
  update(powers: PowerManager | null): void {
    for (const { el, on } of this.layers) el.classList.toggle('on', powers !== null && on(powers));
    // Drawn as soon as the freezer is on the roof, so that nothing stutters when it opens
    if (!this.frosted && powers?.getSlot('deep_freeze')) {
      this.frosted = true;
      this.layers[0].el.appendChild(iceFlowers());
    }
  }
}

/** Ice flowers growing in from the edges of a window pane. */
function iceFlowers(): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = FROST_WIDTH;
  canvas.height = FROST_HEIGHT;
  const pen = canvas.getContext('2d');
  if (!pen) return canvas;
  pen.lineCap = 'round';

  const needle = (x: number, y: number, angle: number, length: number, depth: number): void => {
    const dx = Math.cos(angle);
    const dy = Math.sin(angle);
    pen.moveTo(x, y);
    pen.lineTo(x + dx * length, y + dy * length);
    if (depth === 0) return;
    for (let at = length * 0.12; at < length; at += Math.max(4, length * 0.08)) {
      const twig = (length - at) * (0.34 + Math.random() * 0.14);
      needle(x + dx * at, y + dy * at, angle + Math.PI / 3, twig, depth - 1);
      needle(x + dx * at, y + dy * at, angle - Math.PI / 3, twig, depth - 1);
    }
  };

  const around = 2 * (FROST_WIDTH + FROST_HEIGHT);
  for (let along = 0; along < around; along += 22 + Math.random() * 26) {
    // Clockwise around the frame, starting at the top left
    let [x, y] = [along, 0];
    if (x > FROST_WIDTH) [x, y] = [FROST_WIDTH, x - FROST_WIDTH];
    if (y > FROST_HEIGHT) [x, y] = [FROST_WIDTH - (y - FROST_HEIGHT), FROST_HEIGHT];
    if (x < 0) [x, y] = [0, FROST_HEIGHT + x];
    const inwards = Math.atan2(FROST_HEIGHT / 2 - y, FROST_WIDTH / 2 - x);
    pen.beginPath();
    needle(x, y, inwards + (Math.random() - 0.5) * 1.5, 50 + Math.random() * 120, 2);
    pen.lineWidth = 0.7 + Math.random() * 0.7;
    pen.strokeStyle = `rgba(240, 251, 255, ${0.3 + Math.random() * 0.4})`;
    pen.stroke();
  }

  // Clear view in the middle
  pen.globalCompositeOperation = 'destination-in';
  pen.setTransform(FROST_WIDTH / 2, 0, 0, FROST_HEIGHT / 2, FROST_WIDTH / 2, FROST_HEIGHT / 2);
  const thaw = pen.createRadialGradient(0, 0, 0.72, 0, 0, 1.3);
  thaw.addColorStop(0, 'rgba(0, 0, 0, 0)');
  thaw.addColorStop(1, 'rgba(0, 0, 0, 1)');
  pen.fillStyle = thaw;
  pen.fillRect(-1, -1, 2, 2);
  return canvas;
}
