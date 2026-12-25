import { t } from '../../i18n';
import { InputState } from '../../input/Actions';
import { preloadPowerPictures } from '../PowerPicture';
import { HEIGHT, Painter, WIDTH } from './Painter';
import { Scene, momentOf, sceneLength } from './Scene';
import { TOPICS, Topic, Variant } from './topics';

const SCROLL_STEP = 140;
/** Seconds after a jump to a topic in which scrolling does not pick another one */
const JUMP_LOCK = 0.7;

interface Card {
  topic: Topic;
  root: HTMLElement;
  tab: HTMLButtonElement;
  painter: Painter | null;
  canvas: HTMLCanvasElement;
  badge: HTMLElement;
  progress: HTMLElement;
  points: HTMLElement;
  variantBtns: HTMLButtonElement[];
  variant: Variant;
  /** Someone picked a variant, so they no longer take turns */
  picked: boolean;
  time: number;
}

/** Which way of steering to explain first: the one in the player's hands. */
function favouriteDevice(): string {
  if (document.body.classList.contains('touch-mode')) return 'touch';
  return navigator.getGamepads?.().some(Boolean) ? 'pad' : 'keyboard';
}

/**
 * The how-to section: one card per topic in a list to scroll through, each with a moving picture
 * and what to remember. Only the picture of the current card moves.
 */
export class HowToPlay {
  private readonly cards: Card[];
  private readonly feed: HTMLElement;
  private readonly count: HTMLElement;
  private readonly still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  private current = 0;
  private lastFrame = 0;
  private lockedUntil = 0;

  constructor(
    container: HTMLElement,
    private readonly close: () => void
  ) {
    preloadPowerPictures();
    container.innerHTML = `
      <div class="screen-panel howto-panel" role="dialog" aria-label="${t('How to play')}">
        <header class="howto-head">
          <h2>${t('HOW TO PLAY')}</h2>
          <span class="howto-count"></span>
          <button type="button" class="howto-close" aria-label="${t('Close')}">✕</button>
        </header>
        <nav class="howto-tabs">
          ${TOPICS.map(({ icon, title }) => `<button type="button"><span>${icon}</span>${t(title)}</button>`).join('')}
        </nav>
        <div class="howto-feed">
          ${TOPICS.map((topic, i) => this.cardHtml(topic, i)).join('')}
          <div class="btn-row"><button type="button" class="raxi-btn primary" data-act="done">${t('GOT IT')}</button></div>
        </div>
      </div>
    `;
    this.feed = container.querySelector<HTMLElement>('.howto-feed')!;
    this.count = container.querySelector<HTMLElement>('.howto-count')!;
    container.querySelector<HTMLElement>('.howto-close')!.onclick = this.close;
    container.querySelector<HTMLElement>('[data-act="done"]')!.onclick = this.close;

    const tabs = container.querySelectorAll<HTMLButtonElement>('.howto-tabs button');
    const roots = container.querySelectorAll<HTMLElement>('.howto-card');
    this.cards = TOPICS.map((topic, i) => this.bindCard(topic, roots[i], tabs[i], i));
    this.feed.addEventListener('scroll', () => this.followScroll(), { passive: true });
    this.setCurrent(0);
    requestAnimationFrame(this.frame);
  }

  private cardHtml({ icon, title, variants }: Topic, i: number): string {
    const buttons = variants.map(
      (v) => `<button type="button"><span>${v.icon}</span>${t(v.label)}</button>`
    );
    return `
      <section class="howto-card">
        <h3><span class="howto-number">${i + 1}</span>${icon} ${t(title)}</h3>
        ${variants.length > 1 ? `<div class="howto-variants">${buttons.join('')}</div>` : ''}
        <div class="howto-body">
          <figure class="howto-screen">
            <canvas></canvas>
            <figcaption></figcaption>
            <div class="howto-progress"><i></i></div>
          </figure>
          <ul></ul>
        </div>
      </section>
    `;
  }

  private bindCard(topic: Topic, root: HTMLElement, tab: HTMLButtonElement, i: number): Card {
    const canvas = root.querySelector('canvas')!;
    const context = canvas.getContext('2d');
    const favourite = topic.id === 'controls' ? favouriteDevice() : '';
    const card: Card = {
      topic,
      root,
      tab,
      canvas,
      painter: context && new Painter(context),
      badge: root.querySelector<HTMLElement>('figcaption')!,
      progress: root.querySelector<HTMLElement>('.howto-progress i')!,
      points: root.querySelector<HTMLElement>('ul')!,
      variantBtns: Array.from(root.querySelectorAll<HTMLButtonElement>('.howto-variants button')),
      variant: topic.variants.find((v) => v.id === favourite) ?? topic.variants[0],
      picked: false,
      time: 0,
    };
    tab.onclick = () => this.jumpTo(i);
    card.variantBtns.forEach((btn, n) => {
      btn.onclick = () => {
        card.picked = true;
        this.setVariant(card, topic.variants[n]);
        this.setCurrent(i);
      };
    });
    this.setVariant(card, card.variant);
    return card;
  }

  private setVariant(card: Card, variant: Variant): void {
    card.variant = variant;
    card.time = 0;
    card.variantBtns.forEach((btn, n) => {
      const active = card.topic.variants[n] === variant;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
    const points = [...card.topic.points(), ...(variant.points?.() ?? [])];
    const html = points.map((point) => `<li>${point}</li>`).join('');
    if (card.points.innerHTML !== html) card.points.innerHTML = html;
    this.draw(card);
  }

  private setCurrent(index: number): void {
    this.current = index;
    this.count.textContent = `${index + 1} / ${this.cards.length}`;
    this.cards.forEach(({ root, tab }, i) => {
      root.classList.toggle('current', i === index);
      tab.classList.toggle('active', i === index);
      tab.setAttribute('aria-current', String(i === index));
    });
    const { tab } = this.cards[index];
    const tabs = tab.parentElement!;
    tabs.scrollTo({
      left: tab.offsetLeft - (tabs.clientWidth - tab.offsetWidth) / 2,
      behavior: this.glide,
    });
  }

  private get glide(): ScrollBehavior {
    return this.still ? 'auto' : 'smooth';
  }

  private jumpTo(index: number): void {
    this.lockedUntil = performance.now() + JUMP_LOCK * 1000;
    this.setCurrent(index);
    this.feed.scrollTo({
      top: this.cards[index].root.offsetTop - this.feed.offsetTop - 10,
      behavior: this.glide,
    });
  }

  /** The current card is the one a third of the way down, or the first or last at the ends of the list. */
  private followScroll(): void {
    if (performance.now() < this.lockedUntil) return;
    const { scrollTop, clientHeight, scrollHeight, offsetTop } = this.feed;
    const line = offsetTop + scrollTop + clientHeight / 3;
    let index = this.cards.findIndex(({ root }) => root.offsetTop + root.offsetHeight > line);
    if (scrollTop + clientHeight >= scrollHeight - 4 || index < 0) index = this.cards.length - 1;
    if (index !== this.current) this.setCurrent(index);
  }

  handleInput(input: InputState): void {
    if (input.uiConfirm) this.close();
    else if (input.uiRight) this.jumpTo(Math.min(this.cards.length - 1, this.current + 1));
    else if (input.uiLeft) this.jumpTo(Math.max(0, this.current - 1));
    else if (input.uiDown) this.feed.scrollBy({ top: SCROLL_STEP, behavior: this.glide });
    else if (input.uiUp) this.feed.scrollBy({ top: -SCROLL_STEP, behavior: this.glide });
  }

  private readonly frame = (now: number): void => {
    if (!this.feed.isConnected) return;
    const dt = Math.min(0.1, (now - (this.lastFrame || now)) / 1000);
    this.lastFrame = now;
    const current = this.cards[this.current];
    current.time += dt;
    const { scene } = current.variant;
    if (current.topic.takeTurns && !current.picked && current.time >= sceneLength(scene)) {
      const { variants } = current.topic;
      this.setVariant(current, variants[(variants.indexOf(current.variant) + 1) % variants.length]);
    }
    for (const card of this.cards) this.draw(card);
    requestAnimationFrame(this.frame);
  };

  private draw(card: Card): void {
    const { canvas, painter } = card;
    const width = Math.round(canvas.clientWidth * Math.min(2, window.devicePixelRatio || 1));
    if (!painter || width === 0) return;
    const resized = canvas.width !== width;
    // The other cards show a still, which only has to be drawn again when the current one has moved
    const isCurrent = card === this.cards?.[this.current];
    if (!resized && !isCurrent && canvas.dataset.still === String(card.time)) return;
    if (resized) {
      canvas.width = width;
      canvas.height = Math.round((width * HEIGHT) / WIDTH);
    }
    canvas.dataset.still = String(card.time);

    const { scene } = card.variant;
    // A picture that has not been played yet waits near the end of its first step, where there is something to see
    const waiting = card.time === 0 && !isCurrent;
    const moment = momentOf(scene, waiting ? scene.steps[0].seconds * 0.7 : card.time);
    this.describe(card, scene, moment.step);
    painter.g.setTransform(width / WIDTH, 0, 0, width / WIDTH, 0, 0);
    // With reduced motion the steps change like slides
    if (this.still) scene.draw(painter, moment.step, 0.6, 0.4);
    else scene.draw(painter, moment.step, moment.k, moment.time);
    card.progress.style.width = `${((waiting ? 0 : moment.time) / sceneLength(scene)) * 100}%`;
  }

  private describe(card: Card, scene: Scene, index: number): void {
    const { text, tone } = scene.steps[index];
    const label = t(text);
    if (card.badge.textContent === label) return;
    card.badge.textContent = label;
    card.badge.className = tone;
  }
}
