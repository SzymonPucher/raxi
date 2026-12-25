import garageOwnerUrl from '../../assets/garage-owner.svg';
import { RestrictedAuthState } from '../../auth/RestrictedAuth';
import { BALANCE } from '../../core/config/balance';
import { FullscreenState } from '../../core/FullscreenManager';
import { ShiftSummary } from '../../gameplay/Shift';
import { BUILDS, BuildId, PAIRS } from '../../powers/builds';
import { DraftOffer } from '../../powers/Draft';
import { PowerManager } from '../../powers/PowerManager';
import { PowerDef } from '../../powers/PowerTypes';
import { GameSettings, HighScoreEntry, PersistentStats } from '../../save/Storage';
import { Shop } from '../../shop/Shop';
import { CarCondition } from '../../gameplay/CarCondition';
import { Wallet } from '../../gameplay/Wallet';
import { AVAILABLE_MAPS, MapId, getMapMeta } from '../../world/MapRegistry';
import { defaultPowerRegistry } from '../../powers/PowerRegistry';
import { powerPicture } from '../PowerPicture';
import { powerCardFace } from './PowerCard';

const MAP_ICONS: Record<MapId, string> = { mikolow: '⛪', czernica: '🌾' };

export function getMapIcon(mapId: MapId): string {
  return MAP_ICONS[mapId];
}

/** Shows on a map card that its town is being fetched, or that this failed. */
export function markMapLoading(container: HTMLElement, mapId: MapId, state: 'loading' | 'failed'): void {
  const card = container.querySelector<HTMLElement>(`.map-card[data-map-id="${mapId}"]`);
  const top = card?.querySelector('.map-card-top');
  if (!card || !top) return;
  top.querySelector('.map-card-badge')?.remove();
  const badge = document.createElement('span');
  badge.className = `map-card-badge ${state}`;
  badge.textContent = state === 'loading' ? 'LOADING…' : 'FAILED, TRY AGAIN';
  top.append(badge);
  card.setAttribute('aria-busy', String(state === 'loading'));
  const start = container.querySelector<HTMLButtonElement>('[data-act="new"]');
  if (start) start.disabled = state === 'loading';
}

export function buildSpecialPriceBannerHtml(shop: Shop): string {
  if (!shop.specialPriceActive) return '';
  const greeting = shop.getSpecialPriceGreeting();
  return `<div class="shop-special-banner">
        <img class="shop-special-portrait" src="${garageOwnerUrl}" alt="Uśmiechnięty znajomy właściciel garażu z długim nosem" />
        <div class="shop-special-body">
          <div class="shop-special-header">
            <span class="shop-special-name">Znajomy właściciel z długim nosem</span>
            <span class="shop-special-badge">+50% „PO ZNAJOMOŚCI”</span>
          </div>
          <div class="shop-special-quote">${greeting}</div>
        </div>
      </div>`;
}

export interface ScreenCallbacks {
  onNewShift(): void;
  onSelectMap(mapId: MapId): void;
  onResume(): void;
  onRestartShift(): void;
  onQuitToMenu(): void;
  onOpenSettings(from: 'main' | 'pause'): void;
  onOpenHowToPlay(): void;
  onOpenHighScores(): void;
  onOpenNotebook(): void;
  onCloseSubscreen(): void;
  onToggleFullscreen(): void;
  onUpdateSettings(patch: Partial<GameSettings>): void;
  onMountRestrictedGoogleButton(container: HTMLElement): void;
  onRestrictedSignOut(): void;
  onPickDraftPower(powerId: string, replaceSlotIndex?: number): void;
  onRerollDraft(): void;
  onSkipDraft(): void;
  onBuyShopOffer(offerId: string, replaceSlotIndex?: number): void;
  onBuyRepair(pct: number): void;
  onBuyCleanse(powerId: string): void;
  onBuyShopReroll(): void;
  onShopLeaveToBreak(): void;
  onShopBackToWork(): void;
}

function powerPill(power: { id: string; name: string; icon: string }, stacks: number, note = ''): string {
  return `<span class="power-pill">${powerPicture(power)}${power.name}${stacks > 1 ? ` ×${stacks}` : ''}${note}</span>`;
}

function slotButton(key: string, power: PowerDef | undefined): string {
  return `<button class="raxi-btn slot-swap">${power ? powerPicture(power) : ''}Replace ${key}: ${power?.name ?? 'Empty'}</button>`;
}

const ABILITY_KEYS = ['Q', 'E', 'F'];

/** Asks which ability has to make room for a new one. `choose` gets the slot, or -1 for none. */
function renderSlotChoice(
  container: HTMLElement,
  power: PowerDef,
  powerManager: PowerManager,
  choose: (slot: number) => void
): HTMLElement[] {
  const slots = powerManager.activeSlots;
  container.innerHTML = `
    <div class="screen-panel cards-panel narrow">
      <h2>REPLACE AN ABILITY</h2>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle">There is no room for <b>${power.name}</b>. Pick which ability has to go:</p>
      <div class="slot-swap-new">${powerPicture(power)}</div>
      <div class="btn-stack">
        ${slots.map((slot, i) => slotButton(ABILITY_KEYS[i], slot?.def)).join('')}
        <button class="raxi-btn danger">Cancel</button>
      </div>
    </div>
  `;
  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns.forEach((btn, i) => (btn.onclick = () => choose(i < slots.length ? i : -1)));
  return btns;
}

/** Best score of every build played so far, best first. */
function buildWall(bests: Readonly<Partial<Record<BuildId, number>>>): string {
  const rows = (Object.entries(bests) as Array<[BuildId, number]>).sort((a, b) => b[1] - a[1]);
  if (rows.length === 0) return '';
  const plates = rows.map(([id, score]) => {
    const { icon, name, color } = BUILDS[id];
    return `<div class="build-plate" style="--build:${color}"><span>${icon} ${name}</span><b>$${score.toLocaleString()}</b></div>`;
  });
  return `<div class="shop-section-title">BEST SHIFTS ON THE GARAGE WALL</div><div class="build-wall">${plates.join('')}</div>`;
}

/** The pairs of powers found so far, and a blank page for each one that is still out there. */
export function renderNotebook(
  container: HTMLElement,
  found: readonly string[],
  bests: Readonly<Partial<Record<BuildId, number>>>,
  cb: ScreenCallbacks
): HTMLElement[] {
  const pages = PAIRS.map((pair) => {
    if (!found.includes(pair.id)) return '<div class="notebook-page blank"><span>?</span></div>';
    const powers = pair.powers.map((id) => defaultPowerRegistry.get(id)!);
    return `
      <div class="notebook-page">
        <div class="notebook-pictures">${powers.map((p) => powerPicture(p)).join('')}</div>
        <div class="notebook-name">${pair.name}</div>
        <div class="notebook-powers">${powers.map((p) => p.name).join(' + ')}</div>
        <div class="notebook-text">${pair.text}</div>
      </div>`;
  });
  const count = PAIRS.filter((p) => found.includes(p.id)).length;
  container.innerHTML = `
    <div class="screen-panel cards-panel">
      <h2 style="text-align:center">📓 NOTEBOOK</h2>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle" style="text-align:center">Some powers do more together. You have found <b>${count} of ${PAIRS.length}</b> pairs.</p>
      <div class="notebook">${pages.join('')}</div>
      ${buildWall(bests)}
      <div class="btn-row"><button class="raxi-btn primary">BACK</button></div>
    </div>
  `;
  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns[0].onclick = () => cb.onCloseSubscreen();
  return btns;
}

const DEFAULT_FULLSCREEN_STATE: FullscreenState = {
  isFullscreen: false,
  isSupported: false,
  isStandalone: false,
};

export function updateScreenFullscreenButtons(
  container: HTMLElement,
  state: FullscreenState
): void {
  const homeBtn = container.querySelector<HTMLButtonElement>('#btn-home-fullscreen');
  if (homeBtn) {
    homeBtn.classList.toggle('hidden', !state.isSupported || state.isStandalone);
    homeBtn.classList.toggle('active-fs', state.isFullscreen);
    homeBtn.setAttribute('aria-pressed', state.isFullscreen ? 'true' : 'false');
    homeBtn.textContent = state.isFullscreen ? '⛶ EXIT FULLSCREEN' : '⛶ ENABLE FULLSCREEN';
  }

  const pauseBtn = container.querySelector<HTMLButtonElement>('#btn-pause-fullscreen');
  if (pauseBtn) {
    pauseBtn.classList.toggle('hidden', !state.isSupported);
    pauseBtn.setAttribute('aria-pressed', state.isFullscreen ? 'true' : 'false');
    pauseBtn.textContent = state.isFullscreen ? '⛶ EXIT FULLSCREEN' : '⛶ FULLSCREEN';
  }

  const menuRow = container.querySelector<HTMLElement>('#s-fullscreen-row');
  if (menuRow) {
    menuRow.classList.toggle('hidden', !state.isSupported);
  }
  const menuBtn = container.querySelector<HTMLButtonElement>('#btn-menu-fullscreen');
  if (menuBtn) {
    menuBtn.classList.toggle('hidden', !state.isSupported);
    menuBtn.setAttribute('aria-pressed', state.isFullscreen ? 'true' : 'false');
    menuBtn.textContent = state.isFullscreen ? 'EXIT FULLSCREEN' : 'FULLSCREEN';
  }
}

export function renderMainMenu(
  container: HTMLElement,
  stats: PersistentStats,
  selectedMap: MapId,
  cb: ScreenCallbacks,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): HTMLElement[] {
  const fs = fullscreenState;
  const hideHomeFs = !fs.isSupported || fs.isStandalone;
  const mapCardsHtml = AVAILABLE_MAPS.map((m) => {
    const active = m.id === selectedMap;
    return `
      <button
        type="button"
        class="map-card${active ? ' active' : ''}"
        data-map-id="${m.id}"
        aria-pressed="${active ? 'true' : 'false'}"
      >
        <div class="map-card-top">
          <span class="map-card-title">${getMapIcon(m.id)} ${m.name}</span>
          ${active ? '<span class="map-card-badge">SELECTED</span>' : ''}
        </div>
        <div class="map-card-sub">${m.subtitle}</div>
      </button>
    `;
  }).join('');

  container.innerHTML = `
    <div class="screen-panel narrow main-menu-panel">
      <h1 class="raxi-logo">RAXI</h1>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle">Roguelike Arcade Taxi • Pick up, drift, draft powers, survive the shift!</p>
      <div class="map-selector-section">
        <div class="map-selector-label">SELECT CITY MAP</div>
        <div class="map-selector-grid">${mapCardsHtml}</div>
      </div>
      <div class="btn-stack">
        <button class="raxi-btn primary" data-act="new">🚖 NEW SHIFT</button>
        <button type="button" class="raxi-btn btn-home-fullscreen${fs.isFullscreen ? ' active-fs' : ''}${hideHomeFs ? ' hidden' : ''}" id="btn-home-fullscreen" data-act="fullscreen" aria-pressed="${fs.isFullscreen ? 'true' : 'false'}">${fs.isFullscreen ? '⛶ EXIT FULLSCREEN' : '⛶ ENABLE FULLSCREEN'}</button>
        <button class="raxi-btn" data-act="how">📖 HOW TO PLAY</button>
        <button class="raxi-btn" data-act="notebook">📓 NOTEBOOK</button>
        <button class="raxi-btn" data-act="scores">🏆 HIGH SCORES</button>
        <button class="raxi-btn" data-act="settings">⚙️ SETTINGS</button>
      </div>
      <div class="screen-subtitle" style="margin-top:16px;font-size:12px">
        Best Score: <b>$${stats.bestScore.toLocaleString()}</b> • Shifts: ${stats.shifts} • Deliveries: ${stats.totalDeliveries}
      </div>
    </div>
  `;

  const mapCards = Array.from(container.querySelectorAll<HTMLElement>('.map-card'));
  mapCards.forEach((card) => {
    card.onclick = () => cb.onSelectMap(card.dataset.mapId as MapId);
  });

  const newBtn = container.querySelector<HTMLElement>('[data-act="new"]')!;
  const fsBtn = container.querySelector<HTMLElement>('#btn-home-fullscreen')!;
  const howBtn = container.querySelector<HTMLElement>('[data-act="how"]')!;
  const scoresBtn = container.querySelector<HTMLElement>('[data-act="scores"]')!;
  const settingsBtn = container.querySelector<HTMLElement>('[data-act="settings"]')!;
  const notebookBtn = container.querySelector<HTMLElement>('[data-act="notebook"]')!;
  notebookBtn.onclick = () => cb.onOpenNotebook();
  newBtn.onclick = () => cb.onNewShift();
  fsBtn.onclick = () => cb.onToggleFullscreen();
  howBtn.onclick = () => cb.onOpenHowToPlay();
  scoresBtn.onclick = () => cb.onOpenHighScores();
  settingsBtn.onclick = () => cb.onOpenSettings('main');

  return [...mapCards, newBtn, ...(hideHomeFs ? [] : [fsBtn]), howBtn, notebookBtn, scoresBtn, settingsBtn];
}

export function renderPauseMenu(
  container: HTMLElement,
  cb: ScreenCallbacks,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): HTMLElement[] {
  const fs = fullscreenState;
  container.innerHTML = `
    <div class="screen-panel narrow">
      <h2 style="font-family:var(--font-display);font-size:40px;color:var(--taxi-yellow);margin:0">PAUSED</h2>
      <div class="raxi-checker"></div>
      <div class="btn-stack">
        <button class="raxi-btn primary" data-act="resume">▶ RESUME</button>
        <button class="raxi-btn" data-act="restart">🔄 RESTART SHIFT</button>
        <button type="button" class="raxi-btn${!fs.isSupported ? ' hidden' : ''}" id="btn-pause-fullscreen" data-act="fullscreen" aria-pressed="${fs.isFullscreen ? 'true' : 'false'}">${fs.isFullscreen ? '⛶ EXIT FULLSCREEN' : '⛶ FULLSCREEN'}</button>
        <button class="raxi-btn" data-act="settings">⚙️ SETTINGS</button>
        <button class="raxi-btn danger" data-act="quit">🚪 MAIN MENU</button>
      </div>
    </div>
  `;
  const resumeBtn = container.querySelector<HTMLElement>('[data-act="resume"]')!;
  const restartBtn = container.querySelector<HTMLElement>('[data-act="restart"]')!;
  const fsBtn = container.querySelector<HTMLElement>('#btn-pause-fullscreen')!;
  const settingsBtn = container.querySelector<HTMLElement>('[data-act="settings"]')!;
  const quitBtn = container.querySelector<HTMLElement>('[data-act="quit"]')!;
  resumeBtn.onclick = () => cb.onResume();
  restartBtn.onclick = () => cb.onRestartShift();
  fsBtn.onclick = () => cb.onToggleFullscreen();
  settingsBtn.onclick = () => cb.onOpenSettings('pause');
  quitBtn.onclick = () => cb.onQuitToMenu();
  return [resumeBtn, restartBtn, ...(fs.isSupported ? [fsBtn] : []), settingsBtn, quitBtn];
}

export function renderHowToPlay(container: HTMLElement, cb: ScreenCallbacks): HTMLElement[] {
  container.innerHTML = `
    <div class="screen-panel">
      <h2 style="font-family:var(--font-display);font-size:34px;color:var(--taxi-yellow);margin:0">HOW TO PLAY</h2>
      <div class="raxi-checker"></div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;font-size:13px;line-height:1.55">
        <div>
          <h3 style="color:var(--taxi-yellow);margin:0 0 6px">🚖 THE SHIFT</h3>
          <p>You start with <b>90 seconds</b>. Stop inside a colored ring (🟢 Short, 🟡 Medium, 🔴 Long) to pick up a passenger, then race to the glowing green beam!</p>
          <p>After rides 1, 3, 5, 7 and 9, and then after every third one, you pick 1 of 3 cards in a <b>Power Draft</b>. Some powers do much more together, so look at the coloured words. When the shift timer hits 0, your run ends.</p>
          <p>Arrive with more than <b>3:00</b> on the clock and the rest is paid out in cash. A bend taken fast, close to the limit of the tires, earns extra style.</p>
          <h3 style="color:var(--taxi-yellow);margin:12px 0 6px">👵 PASSENGER TYPES</h3>
          <p>Each passenger values Speed, Style, and Safety differently! <b>Grandma</b> cares most about safety — avoid collisions for a clean trip, bonus time &amp; extra tips!</p>
          <p>Watch out for <b>pedestrians</b>: running someone over costs 3% car condition and is a big safety hit. A garage repair also washes off the blood.</p>
        </div>
        <div>
          <h3 style="color:var(--taxi-yellow);margin:0 0 6px">🔧 GARAGE BREAKS</h3>
          <p>With no passenger on board, press <b>B</b> to enter <b>Break Mode</b>: the shift timer freezes! Follow the cyan GPS route to any of the 4 <b>Raxi Garages</b> to spend your wallet on powers, repairs, or cleansing curses.</p>
          <h3 style="color:var(--taxi-yellow);margin:12px 0 6px">⌨️ CONTROLS &amp; 🎮 XBOX</h3>
          <table class="raxi-table">
            <tr><td><b>W/S/A/D</b> · <b>RT/LT + LS</b></td><td>Drive &amp; Steer</td></tr>
            <tr><td><b>Space</b> · <b>A</b></td><td>Drift Mode (tight corner slide!)</td></tr>
            <tr><td><b>Q / E / F / Shift</b> · <b>X / Y / RB / B</b></td><td>Power 1 / 2 / 3 / Nitro (LB is also Power 1)</td></tr>
            <tr><td><b>Z / X</b> · <b>D-Pad ←/→</b></td><td>Left / Right Blinker</td></tr>
            <tr><td><b>H / C</b> · <b>L3 / R3</b></td><td>Horn / Look Back (<b>RS</b> Orbit Cam)</td></tr>
            <tr><td><kbd>T</kbd> · <b>D-Pad ↓</b></td><td>180° Turn (&lt;10 km/h)</td></tr>
            <tr><td><b>B / R / Esc</b> · <b>↑ / View / Menu</b></td><td>Shop Break / Reset / Pause</td></tr>
          </table>
          <div class="touch-only">
            <h3 style="color:var(--taxi-yellow);margin:12px 0 6px">📱 TOUCH</h3>
            <p>Your right thumb never has to leave the screen. Slide from <b>GAS</b> to <b>BRAKE</b> to slow down, up to <b>DRIFT</b> to slide with the gas down, or over a <b>power</b> to fire it. The brake reverses once you have stopped.</p>
          </div>
        </div>
      </div>
      <div class="btn-row"><button class="raxi-btn primary">BACK</button></div>
    </div>
  `;
  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns[0].onclick = () => cb.onCloseSubscreen();
  return btns;
}

export function renderHighScores(
  container: HTMLElement,
  scores: readonly HighScoreEntry[],
  cb: ScreenCallbacks
): HTMLElement[] {
  const rows =
    scores.length === 0
      ? `<tr><td colspan="6" style="text-align:center;color:var(--text-muted)">No completed shifts yet — hit the road!</td></tr>`
      : scores
          .map((s, i) => {
            const mapId: MapId = s.mapId ?? 'mikolow';
            const meta = getMapMeta(mapId);
            return `<tr><td>#${i + 1}</td><td>${getMapIcon(mapId)} ${meta.name}</td><td style="color:var(--taxi-yellow);font-weight:800">$${s.score.toLocaleString()}</td><td>${s.deliveries}</td><td>${s.timeSurvived}s</td><td><code>${s.seed}</code> (${s.date})</td></tr>`;
          })
          .join('');
  container.innerHTML = `
    <div class="screen-panel">
      <h2 style="font-family:var(--font-display);font-size:34px;color:var(--taxi-yellow);margin:0">🏆 HIGH SCORES</h2>
      <div class="raxi-checker"></div>
      <table class="raxi-table">
        <thead><tr><th>Rank</th><th>Map</th><th>Score</th><th>Deliveries</th><th>Time</th><th>Seed / Date</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <div class="btn-row"><button class="raxi-btn primary">BACK</button></div>
    </div>
  `;
  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns[0].onclick = () => cb.onCloseSubscreen();
  return btns;
}

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function buildRestrictedSettingsHtml(
  settings: GameSettings,
  authState: RestrictedAuthState
): string {
  const badge =
    authState.status === 'authorized'
      ? '<span class="restricted-badge unlocked">UNLOCKED</span>'
      : authState.status === 'unauthorized'
        ? '<span class="restricted-badge denied">ACCESS DENIED</span>'
        : '<span class="restricted-badge locked">LOCKED</span>';

  let bodyHtml = '';
  if (authState.status === 'authorized') {
    const emailHtml = escapeHtml(authState.email ?? '');
    bodyHtml = `
      <div class="restricted-account-row">
        <span class="restricted-account-email">Signed in as <b>${emailHtml}</b></span>
        <button type="button" class="raxi-btn restricted-mini-btn" id="s-restricted-signout">SIGN OUT</button>
      </div>
      <div class="settings-row restricted-setting-row">
        <label>Special Fare Sounds</label>
        <button type="button" class="raxi-btn" id="s-special-sounds" style="padding:6px 14px;font-size:14px">${settings.specialFareSounds ? 'ON' : 'OFF'}</button>
      </div>
      <div class="settings-row restricted-setting-row">
        <label>Tani Armani Garage Sign</label>
        <button type="button" class="raxi-btn" id="s-tani-armani" style="padding:6px 14px;font-size:14px">${settings.taniArmaniSign ? 'ON' : 'OFF'}</button>
      </div>
    `;
  } else if (authState.status === 'unauthorized') {
    const emailHtml = escapeHtml(authState.email ?? '');
    bodyHtml = `
      <div class="restricted-denied">
        Access denied for <b>${emailHtml}</b>. Only authorized Google accounts can access this section.
      </div>
      <div class="restricted-actions">
        <button type="button" class="raxi-btn danger restricted-mini-btn" id="s-restricted-signout">SIGN OUT / SWITCH ACCOUNT</button>
      </div>
    `;
  } else {
    const errorHtml = authState.error
      ? `<div class="restricted-error">${escapeHtml(authState.error)}</div>`
      : '';
    const loginHtml = authState.configured
      ? '<div id="s-google-signin-slot" class="restricted-google-slot"></div>'
      : '<div class="restricted-error">Google Sign-In is not configured (missing VITE_GOOGLE_CLIENT_ID).</div>';
    bodyHtml = `
      <div class="restricted-hint">Sign in with an authorized Google account to access restricted settings.</div>
      ${errorHtml}
      ${loginHtml}
    `;
  }

  return `
    <div class="settings-restricted" data-auth-status="${authState.status}">
      <div class="settings-restricted-header">
        <span class="settings-restricted-title">🔒 RESTRICTED</span>
        ${badge}
      </div>
      ${bodyHtml}
    </div>
  `;
}

export function buildSettingsPanelHtml(
  settings: GameSettings,
  authState: RestrictedAuthState,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): string {
  const fs = fullscreenState;
  return `
    <div class="screen-panel narrow" style="text-align:left;max-width:560px">
      <h2 style="font-family:var(--font-display);font-size:34px;color:var(--taxi-yellow);margin:0;text-align:center">⚙️ SETTINGS</h2>
      <div class="raxi-checker"></div>
      <div class="settings-row">
        <label>Master Volume (<span id="v-master">${Math.round(settings.masterVolume * 100)}%</span>)</label>
        <input id="s-master" type="range" min="0" max="100" value="${Math.round(settings.masterVolume * 100)}" />
      </div>
      <div class="settings-row">
        <label>SFX Volume (<span id="v-sfx">${Math.round(settings.sfxVolume * 100)}%</span>)</label>
        <input id="s-sfx" type="range" min="0" max="100" value="${Math.round(settings.sfxVolume * 100)}" />
      </div>
      <div class="settings-row">
        <label>Graphics Preset</label>
        <select id="s-gfx">
          <option value="low" ${settings.graphicsPreset === 'low' ? 'selected' : ''}>Low (No Shadows, 0.75×)</option>
          <option value="medium" ${settings.graphicsPreset === 'medium' ? 'selected' : ''}>Medium (Balanced)</option>
          <option value="high" ${settings.graphicsPreset === 'high' ? 'selected' : ''}>High (2048 Shadows + Vignette)</option>
        </select>
      </div>
      <div class="settings-row">
        <label>Resolution Scale (<span id="v-res">${Math.round(settings.resolutionScale * 100)}%</span>)</label>
        <input id="s-res" type="range" min="50" max="100" step="5" value="${Math.round(settings.resolutionScale * 100)}" />
      </div>
      <div class="settings-row">
        <label>Camera Shake</label>
        <button class="raxi-btn" id="s-shake" style="padding:6px 14px;font-size:14px">${settings.cameraShake ? 'ON' : 'OFF'}</button>
      </div>
      <div class="settings-row">
        <label>Speed Units</label>
        <button class="raxi-btn" id="s-units" style="padding:6px 14px;font-size:14px">${settings.speedUnits.toUpperCase()}</button>
      </div>
      <div class="settings-row">
        <label>Show Controls Hint</label>
        <button class="raxi-btn" id="s-ctrl" style="padding:6px 14px;font-size:14px">${settings.showControls ? 'ON' : 'OFF'}</button>
      </div>
      <div class="settings-row touch-only">
        <label>Steering Sensitivity (<span id="v-touch-steer">${Math.round(settings.touchSensitivity * 100)}%</span>)</label>
        <input id="s-touch-steer" type="range" min="50" max="150" step="5" value="${Math.round(settings.touchSensitivity * 100)}" />
      </div>
      <div class="settings-row touch-only">
        <label>Auto-Gas<small>After you brake to a stop, tap GAS to drive on</small></label>
        <button type="button" class="raxi-btn" id="s-touch-gas" style="padding:6px 14px;font-size:14px">${settings.touchAutoGas ? 'ON' : 'OFF'}</button>
      </div>
      <div class="settings-row touch-only">
        <label>Vibration</label>
        <button type="button" class="raxi-btn" id="s-touch-buzz" style="padding:6px 14px;font-size:14px">${settings.touchVibration ? 'ON' : 'OFF'}</button>
      </div>
      <div class="settings-row${!fs.isSupported ? ' hidden' : ''}" id="s-fullscreen-row">
        <label>Fullscreen</label>
        <button type="button" class="raxi-btn" id="btn-menu-fullscreen" aria-pressed="${fs.isFullscreen ? 'true' : 'false'}" style="padding:6px 14px;font-size:14px">${fs.isFullscreen ? 'EXIT FULLSCREEN' : 'FULLSCREEN'}</button>
      </div>
      ${buildRestrictedSettingsHtml(settings, authState)}
      <div class="btn-row"><button class="raxi-btn primary" id="s-back">DONE</button></div>
    </div>
  `;
}

export function renderSettings(
  container: HTMLElement,
  settings: GameSettings,
  authState: RestrictedAuthState,
  cb: ScreenCallbacks,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): HTMLElement[] {
  container.innerHTML = buildSettingsPanelHtml(settings, authState, fullscreenState);

  const bindRange = (id: string, lbl: string, key: 'masterVolume' | 'sfxVolume' | 'resolutionScale' | 'touchSensitivity') => {
    const inp = container.querySelector<HTMLInputElement>(id)!;
    const sp = container.querySelector<HTMLSpanElement>(lbl)!;
    inp.oninput = () => {
      const v = Number(inp.value) / 100;
      sp.textContent = `${inp.value}%`;
      cb.onUpdateSettings({ [key]: v } as Partial<GameSettings>);
    };
  };
  bindRange('#s-master', '#v-master', 'masterVolume');
  bindRange('#s-sfx', '#v-sfx', 'sfxVolume');
  bindRange('#s-res', '#v-res', 'resolutionScale');
  bindRange('#s-touch-steer', '#v-touch-steer', 'touchSensitivity');

  const gfxSel = container.querySelector<HTMLSelectElement>('#s-gfx')!;
  gfxSel.onchange = () => {
    const val = gfxSel.value as GameSettings['graphicsPreset'];
    cb.onUpdateSettings({ graphicsPreset: val, resolutionScale: val === 'low' ? 0.75 : 1.0 });
  };

  const shakeBtn = container.querySelector<HTMLButtonElement>('#s-shake')!;
  shakeBtn.onclick = () => {
    const next = !settings.cameraShake;
    shakeBtn.textContent = next ? 'ON' : 'OFF';
    cb.onUpdateSettings({ cameraShake: next });
  };

  const unitsBtn = container.querySelector<HTMLButtonElement>('#s-units')!;
  unitsBtn.onclick = () => {
    const next = settings.speedUnits === 'kmh' ? 'mph' : 'kmh';
    unitsBtn.textContent = next.toUpperCase();
    cb.onUpdateSettings({ speedUnits: next });
  };

  const ctrlBtn = container.querySelector<HTMLButtonElement>('#s-ctrl')!;
  ctrlBtn.onclick = () => {
    const next = !settings.showControls;
    ctrlBtn.textContent = next ? 'ON' : 'OFF';
    cb.onUpdateSettings({ showControls: next });
  };

  const bindSwitch = (id: string, key: 'touchAutoGas' | 'touchVibration') => {
    const btn = container.querySelector<HTMLButtonElement>(id)!;
    btn.onclick = () => {
      const next = btn.textContent !== 'ON';
      btn.textContent = next ? 'ON' : 'OFF';
      cb.onUpdateSettings({ [key]: next } as Partial<GameSettings>);
    };
    return btn;
  };
  const touchBtns = [bindSwitch('#s-touch-gas', 'touchAutoGas'), bindSwitch('#s-touch-buzz', 'touchVibration')];

  const focusables: HTMLElement[] = [shakeBtn, unitsBtn, ctrlBtn];
  if (document.body.classList.contains('touch-mode')) focusables.push(...touchBtns);

  const fsBtn = container.querySelector<HTMLButtonElement>('#btn-menu-fullscreen');
  if (fsBtn) {
    fsBtn.onclick = () => cb.onToggleFullscreen();
    if (fullscreenState.isSupported) {
      focusables.push(fsBtn);
    }
  }

  const specialSoundsBtn = container.querySelector<HTMLButtonElement>('#s-special-sounds');
  if (specialSoundsBtn && authState.status === 'authorized') {
    specialSoundsBtn.onclick = () => {
      const next = !settings.specialFareSounds;
      specialSoundsBtn.textContent = next ? 'ON' : 'OFF';
      cb.onUpdateSettings({ specialFareSounds: next });
    };
    focusables.push(specialSoundsBtn);
  }

  const taniArmaniBtn = container.querySelector<HTMLButtonElement>('#s-tani-armani');
  if (taniArmaniBtn && authState.status === 'authorized') {
    taniArmaniBtn.onclick = () => {
      const next = !settings.taniArmaniSign;
      taniArmaniBtn.textContent = next ? 'ON' : 'OFF';
      cb.onUpdateSettings({ taniArmaniSign: next });
    };
    focusables.push(taniArmaniBtn);
  }

  const signOutBtn = container.querySelector<HTMLButtonElement>('#s-restricted-signout');
  if (signOutBtn) {
    signOutBtn.onclick = () => cb.onRestrictedSignOut();
    focusables.push(signOutBtn);
  }

  const googleSlot = container.querySelector<HTMLElement>('#s-google-signin-slot');
  if (googleSlot) {
    cb.onMountRestrictedGoogleButton(googleSlot);
  }

  const backBtn = container.querySelector<HTMLButtonElement>('#s-back')!;
  backBtn.onclick = () => cb.onCloseSubscreen();
  focusables.push(backBtn);

  return focusables;
}

export function renderDraftScreen(
  container: HTMLElement,
  offer: DraftOffer,
  powerManager: PowerManager,
  rerollsRemaining: number,
  pendingReplacePower: PowerDef | null,
  cb: ScreenCallbacks
): HTMLElement[] {
  if (pendingReplacePower) {
    return renderSlotChoice(container, pendingReplacePower, powerManager, (slot) =>
      cb.onPickDraftPower(slot < 0 ? '' : pendingReplacePower.id, slot)
    );
  }

  const allCards: PowerDef[] = [...offer.cards];
  if (offer.curseCard) allCards.push(offer.curseCard);

  const cardsHtml = allCards
    .map((p, idx) => {
      const label = p.rarity === 'cursed' ? "😈 DEVIL'S DEAL" : p.rarity;
      return `
        <button class="power-card rarity-${p.rarity}" data-power-id="${p.id}" style="--deal:${idx}">
          ${powerCardFace(p, powerManager, label)}
          <span class="power-card-key">${idx + 1}</span>
        </button>
      `;
    })
    .join('');

  container.innerHTML = `
    <div class="screen-panel cards-panel${allCards.length > 4 ? ' wide' : ''}">
      <h2 style="text-align:center">⚡ POWER DRAFT #${offer.draftNumber}</h2>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle" style="text-align:center">Choose 1 power<span class="keys-hint"> (Keys 1–${allCards.length} or ←/→ + Enter)</span></p>
      <div class="draft-grid deal">${cardsHtml}</div>
      <div class="btn-row">
        <button class="raxi-btn" id="draft-reroll" ${rerollsRemaining <= 0 ? 'disabled' : ''}>🎲 REROLL (${rerollsRemaining} left)</button>
        <button class="raxi-btn" id="draft-skip">⏭️ SKIP (+${BALANCE.draftSkipTimeBonus}s TIME)</button>
      </div>
    </div>
  `;

  const cardEls = Array.from(container.querySelectorAll<HTMLElement>('.power-card'));
  cardEls.forEach((el) => {
    el.onclick = () => cb.onPickDraftPower(el.dataset.powerId!);
  });
  const rerollBtn = container.querySelector<HTMLButtonElement>('#draft-reroll')!;
  rerollBtn.onclick = () => cb.onRerollDraft();
  const skipBtn = container.querySelector<HTMLButtonElement>('#draft-skip')!;
  skipBtn.onclick = () => cb.onSkipDraft();

  return [...cardEls, rerollBtn, skipBtn];
}

export function renderShopScreen(
  container: HTMLElement,
  params: {
    garageName: string;
    shop: Shop;
    runSeed: number;
    deliveryCount: number;
    tier: number;
    wallet: Wallet;
    condition: CarCondition;
    powerManager: PowerManager;
    town: readonly BuildId[];
    buildBests: Readonly<Partial<Record<BuildId, number>>>;
    pendingReplaceOfferId: string | null;
    pendingReplacePower: PowerDef | null;
  },
  cb: ScreenCallbacks
): HTMLElement[] {
  const { shop, wallet, condition, powerManager } = params;

  if (params.pendingReplaceOfferId && params.pendingReplacePower) {
    const offerId = params.pendingReplaceOfferId;
    return renderSlotChoice(container, params.pendingReplacePower, powerManager, (slot) =>
      cb.onBuyShopOffer(slot < 0 ? '' : offerId, slot)
    );
  }

  const stock = shop.getStock({
    runSeed: params.runSeed,
    deliveryCount: params.deliveryCount,
    tier: params.tier,
    powerManager,
    town: params.town,
  });

  const rep25Cost = shop.getRepairCost(condition, 25, powerManager);
  const repFullCost = shop.getRepairCost(condition, 100, powerManager);
  const rerollCost = shop.getRerollCost(powerManager);
  const cursedOwned = powerManager.getOwnedCursedUncleansed();
  const cleanseCost = shop.getCleanseCost(params.tier, powerManager);

  const offersHtml = stock.offers
    .map((o) => {
      const price = shop.getEffectiveOfferPrice(o);
      const disabled = o.purchased || !wallet.canAfford(price) || powerManager.isMaxed(o.power.id);
      const label = `${o.isBlackMarket ? '🕶️ BLACK MARKET • ' : ''}${o.power.rarity}`;
      const mood = o.purchased ? 'sold' : shop.specialPriceActive ? 'raised' : '';
      return `
        <button class="power-card rarity-${o.power.rarity}" data-offer="${o.offerId}" ${disabled ? 'disabled' : ''}>
          ${powerCardFace(o.power, powerManager, label)}
          <div class="power-card-price ${mood}">${o.purchased ? 'SOLD' : `$${price}`}</div>
        </button>
      `;
    })
    .join('');

  const cleanseHtml = cursedOwned
    .map(
      (c) =>
        `<button class="raxi-btn danger" data-cleanse="${c.def.id}" ${!wallet.canAfford(cleanseCost) ? 'disabled' : ''}>✨ CLEANSE ${c.def.name} ($${cleanseCost})</button>`
    )
    .join('');

  const ownedHtml = powerManager
    .getOwnedList()
    .map((o) => powerPill(o.def, o.stacks, o.cleansed ? ' (Cleansed)' : ''))
    .join('');

  const specialPriceBanner = buildSpecialPriceBannerHtml(shop);

  container.innerHTML = `
    <div class="screen-panel cards-panel">
      <div class="shop-header">
        <div>
          <h2>🔧 ${params.garageName}</h2>
          <div style="font-size:12px;color:var(--text-muted)">Stock refreshes after each completed delivery</div>
        </div>
        <div style="text-align:right">
          <div style="font-family:var(--font-display);font-size:28px;color:var(--accent-green)">WALLET: $${wallet.balance}</div>
          <div style="font-size:13px;color:${condition.condition < 50 ? '#ff5252' : '#cfd8dc'}">CAR CONDITION: <b>${Math.round(condition.condition)}%</b></div>
        </div>
      </div>
      <div class="raxi-checker"></div>
      ${specialPriceBanner}

      <div class="shop-section-title">POWER OFFERS</div>
      <div class="draft-grid shop-offers">${offersHtml}</div>

      <div class="shop-section-title">GARAGE SERVICES</div>
      <div class="shop-services">
        <button class="raxi-btn" id="shop-rep-25" ${condition.missing < 0.5 || !wallet.canAfford(rep25Cost) ? 'disabled' : ''}>🔧 REPAIR +25% ($${rep25Cost})</button>
        <button class="raxi-btn" id="shop-rep-full" ${condition.missing < 0.5 || !wallet.canAfford(repFullCost) ? 'disabled' : ''}>🛠️ REPAIR FULL ($${repFullCost})</button>
        <button class="raxi-btn" id="shop-reroll" ${!wallet.canAfford(rerollCost) ? 'disabled' : ''}>🎲 REROLL STOCK ($${rerollCost})</button>
        ${cleanseHtml}
      </div>

      ${ownedHtml ? `<div class="shop-section-title">ON YOUR TAXI</div><div class="power-pills">${ownedHtml}</div>` : ''}
      ${buildWall(params.buildBests)}

      <div class="btn-row">
        <button class="raxi-btn" id="shop-leave">🚗 LEAVE GARAGE (STAY IN BREAK)</button>
        <button class="raxi-btn primary" id="shop-work">🚖 BACK TO WORK (1s)</button>
      </div>
    </div>
  `;

  const focusables: HTMLElement[] = [];
  container.querySelectorAll<HTMLElement>('[data-offer]').forEach((el) => {
    el.onclick = () => cb.onBuyShopOffer(el.dataset.offer!);
    focusables.push(el);
  });

  const rep25 = container.querySelector<HTMLButtonElement>('#shop-rep-25')!;
  rep25.onclick = () => cb.onBuyRepair(25);
  const repFull = container.querySelector<HTMLButtonElement>('#shop-rep-full')!;
  repFull.onclick = () => cb.onBuyRepair(100);
  const reroll = container.querySelector<HTMLButtonElement>('#shop-reroll')!;
  reroll.onclick = () => cb.onBuyShopReroll();
  focusables.push(rep25, repFull, reroll);

  container.querySelectorAll<HTMLElement>('[data-cleanse]').forEach((el) => {
    el.onclick = () => cb.onBuyCleanse(el.dataset.cleanse!);
    focusables.push(el);
  });

  const leaveBtn = container.querySelector<HTMLButtonElement>('#shop-leave')!;
  leaveBtn.onclick = () => cb.onShopLeaveToBreak();
  const workBtn = container.querySelector<HTMLButtonElement>('#shop-work')!;
  workBtn.onclick = () => cb.onShopBackToWork();
  focusables.push(leaveBtn, workBtn);

  return focusables;
}

export function renderShiftOver(
  container: HTMLElement,
  summary: ShiftSummary,
  isNewBest: boolean,
  highScores: readonly HighScoreEntry[],
  activeMapId: MapId,
  cb: ScreenCallbacks
): HTMLElement[] {
  const activeMeta = getMapMeta(activeMapId);
  const powersHtml =
    summary.powersTaken.map((p) => powerPill(p, p.stacks)).join('') ||
    '<span style="color:var(--text-muted)">None</span>';

  const build = summary.build && BUILDS[summary.build];
  const pairsHtml = summary.pairsFound
    .map((p) => `<div class="build-plate" style="--build:var(--taxi-yellow)"><span>📓 ${p.name}</span><small>${p.text}</small></div>`)
    .join('');

  const top5 = highScores
    .slice(0, 5)
    .map((h, i) => {
      const mId: MapId = h.mapId ?? 'mikolow';
      const meta = getMapMeta(mId);
      return `<tr><td>#${i + 1}</td><td>${getMapIcon(mId)} ${meta.name}</td><td style="color:var(--taxi-yellow);font-weight:800">$${h.score.toLocaleString()}</td><td>${h.deliveries}</td><td><code>${h.seed}</code></td></tr>`;
    })
    .join('');

  container.innerHTML = `
    <div class="screen-panel">
      <div style="text-align:center">
        <h2 style="font-family:var(--font-display);font-size:46px;color:var(--taxi-yellow);margin:0">SHIFT OVER!</h2>
        ${isNewBest ? '<div style="color:#00e676;font-weight:900;font-size:16px;margin-top:4px">🏆 NEW HIGH SCORE!</div>' : ''}
        <div style="margin-top:6px"><span class="map-pill">${getMapIcon(activeMapId)} ${activeMeta.name}</span></div>
        <div style="font-family:var(--font-display);font-size:56px;color:#fff;margin:6px 0">$${summary.score.toLocaleString()}</div>
        ${build ? `<div class="shift-build" style="--build:${build.color}">${build.icon} A ${build.name.toUpperCase()} SHIFT</div>` : ''}
        <div style="font-size:12px;color:var(--text-muted)">Run Seed: <code>${summary.seed}</code> • Time Survived: ${Math.round(summary.timeSurvived)}s</div>
      </div>
      <div class="raxi-checker"></div>

      <div class="stats-grid">
        <div class="stat-box"><div class="stat-box-val">${summary.deliveries}</div><div class="stat-box-label">Deliveries</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.grades.S}/${summary.grades.A}/${summary.grades.B}/${summary.grades.C}/${summary.grades.D}</div><div class="stat-box-label">Grades S/A/B/C/D</div></div>
        <div class="stat-box"><div class="stat-box-val">×${summary.bestDeliveryCombo.toFixed(2)}</div><div class="stat-box-label">Best Delivery Combo</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.longestDrift.toFixed(1)}s</div><div class="stat-box-label">Longest Drift</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.maxAirtime.toFixed(1)}s</div><div class="stat-box-label">Max Airtime</div></div>
        <div class="stat-box"><div class="stat-box-val">${(summary.distanceDriven / 1000).toFixed(2)} km</div><div class="stat-box-label">Distance Driven</div></div>
        <div class="stat-box"><div class="stat-box-val">$${summary.cashSpent} (${summary.itemsBought})</div><div class="stat-box-label">Shop Spent (Items)</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.pedestriansHit} / ${summary.ruleViolations}</div><div class="stat-box-label">Run Over / Rule Hits</div></div>
      </div>

      ${pairsHtml ? `<div class="shop-section-title">NEW IN YOUR NOTEBOOK</div><div class="build-wall">${pairsHtml}</div>` : ''}
      <div class="shop-section-title">POWERS TAKEN</div>
      <div class="power-pills">${powersHtml}</div>

      <table class="raxi-table">
        <thead><tr><th>Top Shifts</th><th>Map</th><th>Score</th><th>Deliveries</th><th>Seed</th></tr></thead>
        <tbody>${top5}</tbody>
      </table>

      <div class="btn-row">
        <button class="raxi-btn primary">🚖 NEW SHIFT</button>
        <button class="raxi-btn">🏠 MAIN MENU</button>
      </div>
    </div>
  `;

  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns[0].onclick = () => cb.onNewShift();
  btns[1].onclick = () => cb.onQuitToMenu();
  return btns;
}
