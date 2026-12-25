/** Every moving picture is drawn on a sheet of this size and scaled to the screen. */
export const WIDTH = 480;
export const HEIGHT = 270;

export const COLOR = {
  yellow: '#ffcc00',
  green: '#00e676',
  cyan: '#00e5ff',
  red: '#ff3d57',
  orange: '#ff9100',
  white: '#f5f7fa',
  muted: '#9aa7b8',
  dark: '#10151d',
  panel: '#1d2634',
};

const DISPLAY = "Impact, 'Arial Black', 'Trebuchet MS', system-ui, sans-serif";
const BODY = "'Segoe UI', Inter, system-ui, sans-serif";

export type Point = readonly [x: number, y: number];

export const lerp = (a: number, b: number, k: number): number => a + (b - a) * k;
/** How far `k` is on its way from `from` to `to`, with a soft start and end. */
export function ease(k: number, from = 0, to = 1): number {
  const x = Math.max(0, Math.min(1, (k - from) / (to - from)));
  return x * x * (3 - 2 * x);
}

export interface CarLook {
  angle?: number;
  scale?: number;
  color?: string;
  taxi?: boolean;
  braking?: boolean;
  /** Length of the flame behind the car, 0 to 1 */
  flame?: number;
  /** Metres above the road, for the shadow */
  height?: number;
}

/** The things that turn up in the moving pictures of the how-to section, all seen from above. */
export class Painter {
  constructor(public readonly g: CanvasRenderingContext2D) {}

  grass(): void {
    this.g.fillStyle = '#31503a';
    this.g.fillRect(0, 0, WIDTH, HEIGHT);
  }

  box(
    x: number,
    y: number,
    w: number,
    h: number,
    r: number,
    fill: string,
    edge = '',
    width = 2
  ): void {
    const { g } = this;
    g.beginPath();
    g.roundRect(x, y, w, h, r);
    if (fill) {
      g.fillStyle = fill;
      g.fill();
    }
    if (edge) {
      g.strokeStyle = edge;
      g.lineWidth = width;
      g.stroke();
    }
  }

  circle(x: number, y: number, r: number, fill: string, edge = '', width = 2): void {
    const { g } = this;
    g.beginPath();
    g.arc(x, y, r, 0, Math.PI * 2);
    if (fill) {
      g.fillStyle = fill;
      g.fill();
    }
    if (edge) {
      g.strokeStyle = edge;
      g.lineWidth = width;
      g.stroke();
    }
  }

  line(
    points: readonly Point[],
    color: string,
    width: number,
    dash: number[] = [],
    offset = 0
  ): void {
    const { g } = this;
    g.save();
    g.beginPath();
    points.forEach(([x, y], i) => (i === 0 ? g.moveTo(x, y) : g.lineTo(x, y)));
    g.strokeStyle = color;
    g.lineWidth = width;
    g.lineJoin = 'round';
    g.setLineDash(dash);
    g.lineDashOffset = offset;
    g.stroke();
    g.restore();
  }

  /** A road with kerbs and a dashed middle, along a line of points. `scroll` moves the dashes. */
  road(points: readonly Point[], width: number, scroll = 0): void {
    this.line(points, '#8d949e', width + 12);
    this.line(points, '#3b424d', width);
    this.line(points, 'rgba(255,255,255,0.75)', 3, [18, 16], scroll);
  }

  text(
    text: string,
    x: number,
    y: number,
    size: number,
    color = COLOR.white,
    look: { align?: CanvasTextAlign; body?: boolean; outline?: boolean; maxWidth?: number } = {}
  ): void {
    const { g } = this;
    const font = (s: number): string => (look.body ? `700 ${s}px ${BODY}` : `${s}px ${DISPLAY}`);
    g.font = font(size);
    if (look.maxWidth) {
      const width = g.measureText(text).width;
      if (width > look.maxWidth) g.font = font((size * look.maxWidth) / width);
    }
    g.textAlign = look.align ?? 'center';
    g.textBaseline = 'middle';
    if (look.outline) {
      g.strokeStyle = 'rgba(10, 14, 20, 0.9)';
      g.lineWidth = 5;
      g.lineJoin = 'round';
      g.strokeText(text, x, y);
    }
    g.fillStyle = color;
    g.fillText(text, x, y);
  }

  /** A message that pops up, rises and fades while `k` goes from 0 to 1. */
  popup(text: string, x: number, y: number, k: number, color: string, size = 24): void {
    if (k <= 0 || k >= 1) return;
    this.g.save();
    this.g.globalAlpha = Math.min(1, k * 8, (1 - k) * 4);
    this.text(text, x, y - 26 * ease(k), size * (0.7 + 0.3 * ease(k, 0, 0.15)), color, {
      outline: true,
      maxWidth: 2 * Math.min(x, WIDTH - x) - 12,
    });
    this.g.restore();
  }

  car(x: number, y: number, look: CarLook = {}): void {
    const { g } = this;
    const { angle = 0, scale = 1, color = COLOR.yellow, taxi = true, flame = 0, height = 0 } = look;
    g.save();
    g.translate(x, y);
    if (height > 0) {
      g.save();
      g.translate(height * 9, height * 13);
      g.rotate(angle);
      this.box(-13 * scale, -25 * scale, 26 * scale, 50 * scale, 7, 'rgba(0,0,0,0.32)');
      g.restore();
    }
    g.rotate(angle);
    g.scale(scale * (1 + height * 0.16), scale * (1 + height * 0.16));
    if (flame > 0) {
      for (const side of [-6, 6]) {
        g.beginPath();
        g.moveTo(side - 4, 24);
        g.lineTo(side, 24 + 30 * flame * (0.85 + 0.15 * Math.sin(flame * 90 + side)));
        g.lineTo(side + 4, 24);
        g.fillStyle = COLOR.cyan;
        g.fill();
      }
    }
    for (const wx of [-14, 10]) for (const wy of [-18, 9]) this.box(wx, wy, 4, 10, 1.5, '#0c0f14');
    this.box(-12.5, -25, 25, 50, 7, color, 'rgba(0,0,0,0.45)', 1.5);
    this.box(-9.5, -12, 19, 9, 3, '#20303f');
    this.box(-9.5, 12, 19, 6, 2.5, '#20303f');
    if (taxi) {
      for (let i = 0; i < 5; i++) this.box(-12.5 + i * 5, 8, 2.5, 2.5, 0, '#14181f');
      this.box(-8, -1, 16, 6, 2, '#fff7cf', '#14181f', 1);
    }
    for (const side of [-10.5, 5.5]) {
      this.box(side, -25, 5, 3, 1, '#fffbe0');
      this.box(side, 22, 5, 3, 1, look.braking ? '#ff2743' : '#8f1f2c');
    }
    g.restore();
  }

  person(x: number, y: number, shirt: string, time = 0): void {
    const { g } = this;
    const wave = Math.sin(time * 7) * 4;
    g.save();
    g.translate(x, y);
    g.scale(1.5, 1.5);
    this.line(
      [
        [6, 0],
        [13, -7 + wave],
      ],
      '#f1c6a2',
      4
    );
    this.box(-9, -6, 18, 12, 6, shirt, 'rgba(0,0,0,0.45)', 1);
    this.circle(0, 0, 5.5, '#6b4632', '#3d2719', 1);
    g.restore();
  }

  /** The ring on the road around a waiting passenger, or the light at the end of a ride. */
  ring(x: number, y: number, r: number, color: string, time: number): void {
    const { g } = this;
    g.save();
    g.globalAlpha = 0.24;
    this.circle(x, y, r, color);
    g.globalAlpha = 1;
    this.circle(x, y, r, '', color, 4);
    g.globalAlpha = 1 - ((time * 0.8) % 1);
    this.circle(x, y, r + 14 * ((time * 0.8) % 1), '', color, 2);
    g.restore();
  }

  /** The arrow that floats over the taxi and points at the next stop. */
  arrow(x: number, y: number, angle: number, color: string, size = 1): void {
    const { g } = this;
    g.save();
    g.translate(x, y);
    g.rotate(angle);
    g.scale(size, size);
    g.beginPath();
    [
      [0, -16],
      [12, 0],
      [5, 0],
      [5, 12],
      [-5, 12],
      [-5, 0],
      [-12, 0],
    ].forEach(([px, py]) => g.lineTo(px, py));
    g.closePath();
    g.fillStyle = color;
    g.strokeStyle = '#14181f';
    g.lineWidth = 2;
    g.fill();
    g.stroke();
    g.restore();
  }

  smoke(x: number, y: number, time: number, color = 'rgba(225,230,236,0.5)', count = 5): void {
    for (let i = 0; i < count; i++) {
      const age = (time * 1.3 + i / count) % 1;
      this.g.save();
      this.g.globalAlpha = 1 - age;
      this.circle(x + Math.sin(i * 2.4) * 10 * age, y + age * 34, 4 + 9 * age, color);
      this.g.restore();
    }
  }

  crash(x: number, y: number, k: number): void {
    if (k <= 0 || k >= 1) return;
    this.g.save();
    this.g.globalAlpha = 1 - k;
    for (let i = 0; i < 9; i++) {
      const a = (i / 9) * Math.PI * 2;
      const near = 8 + 20 * ease(k);
      this.line(
        [
          [x + Math.cos(a) * near, y + Math.sin(a) * near],
          [x + Math.cos(a) * near * 1.7, y + Math.sin(a) * near * 1.7],
        ],
        i % 2 ? COLOR.yellow : COLOR.orange,
        5
      );
    }
    this.g.restore();
  }

  key(label: string, x: number, y: number, w: number, on: boolean, h = 36): void {
    this.box(x, y + 4, w, h, 7, '#0b0f15');
    this.box(
      x,
      y + (on ? 3 : 0),
      w,
      h,
      7,
      on ? COLOR.yellow : '#2b3648',
      on ? '#fff5b8' : '#465670'
    );
    this.text(label, x + w / 2, y + h / 2 + (on ? 3 : 0), 16, on ? '#111' : COLOR.white, {
      maxWidth: w - 8,
    });
  }

  /** A round button with a label. */
  button(
    label: string,
    x: number,
    y: number,
    r: number,
    color: string,
    on: boolean,
    size = 13
  ): void {
    this.g.save();
    this.g.globalAlpha = on ? 1 : 0.55;
    this.circle(
      x,
      y,
      r + (on ? 2 : 0),
      on ? color : 'rgba(30, 40, 54, 0.9)',
      on ? '#fff' : color,
      2.5
    );
    this.text(label, x, y, size, on ? '#111' : COLOR.white, { maxWidth: r * 1.7 });
    this.g.restore();
  }

  finger(x: number, y: number): void {
    this.circle(x, y, 12, 'rgba(255,255,255,0.32)', 'rgba(255,255,255,0.95)', 2.5);
  }

  bar(x: number, y: number, w: number, h: number, share: number, color: string): void {
    this.box(x, y, w, h, h / 2, 'rgba(255,255,255,0.12)');
    if (share > 0) this.box(x, y, Math.max(h, w * share), h, h / 2, color);
  }

  clock(seconds: number, x: number, y: number, size: number, color: string): void {
    const s = Math.max(0, Math.ceil(seconds - 1e-6));
    const label = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
    this.box(
      x - size * 1.35,
      y - size * 0.72,
      size * 2.7,
      size * 1.44,
      size * 0.28,
      'rgba(12,17,24,0.92)',
      color,
      3
    );
    this.text(label, x, y + size * 0.04, size, color);
  }
}
