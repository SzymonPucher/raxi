import cards from '../assets/powers/cards.json';
import sheetUrl from '../assets/powers/cards.webp?url';

const { columns, rows } = cards;
const PLACES = new Map(cards.powers.map((id, place) => [id, place]));

/** A power's picture from the sheet that blender/render_power_cards.py draws, or its emoji if it has none yet. */
export function powerPicture(power: { id: string; icon: string }): string {
  const place = PLACES.get(power.id);
  if (place === undefined) return `<span class="power-picture emoji">${power.icon}</span>`;
  const x = ((place % columns) / (columns - 1)) * 100;
  const y = (Math.floor(place / columns) / (rows - 1)) * 100;
  const sheet = `url(${sheetUrl}) ${x.toFixed(2)}% ${y.toFixed(2)}% / ${columns * 100}% ${rows * 100}%`;
  return `<span class="power-picture" style="background:${sheet}"></span>`;
}

let sheet: HTMLImageElement | null = null;

/** Fetches the sheet ahead of the first draft, so that no card is dealt with an empty face. */
export function preloadPowerPictures(): void {
  if (sheet || typeof Image === 'undefined') return;
  sheet = new Image();
  sheet.src = sheetUrl;
}

/** Draws a power's picture on a canvas. Leaves the place empty until the sheet has arrived. */
export function drawPowerPicture(
  g: CanvasRenderingContext2D,
  id: string,
  x: number,
  y: number,
  width: number,
  height: number
): void {
  const place = PLACES.get(id);
  if (!sheet?.naturalWidth || place === undefined) return;
  const w = sheet.naturalWidth / columns;
  const h = sheet.naturalHeight / rows;
  g.drawImage(sheet, (place % columns) * w, Math.floor(place / columns) * h, w, h, x, y, width, height);
}
