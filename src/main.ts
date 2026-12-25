import './ui/styles.css';
import { Game } from './core/Game';
import { PhysicsWorld } from './physics/PhysicsWorld';
import { setLanguage, t } from './i18n';
import { loadPeopleModels } from './people/PeopleModels';
import { loadPowerModels } from './vehicle/PowerModels';
import { loadVehicleModels } from './vehicle/VehicleModels';
import { Storage } from './save/Storage';
import { loadWorldAssets } from './world/buildWorld';

async function bootstrap(): Promise<void> {
  const canvas = document.getElementById('game-canvas') as HTMLCanvasElement | null;
  const uiRoot = document.getElementById('ui-root') as HTMLElement | null;
  if (!canvas || !uiRoot) {
    throw new Error('Missing #game-canvas or #ui-root');
  }

  const storage = new Storage();
  setLanguage(storage.settings.language);

  await Promise.all([
    PhysicsWorld.initRapier(),
    loadVehicleModels(),
    loadPowerModels(),
    loadPeopleModels(),
    loadSelectedMap(storage),
  ]);
  new Game(canvas, uiRoot);
  // The game has asked for its first frame just before, so this runs once that frame is drawn
  requestAnimationFrame(hideLoadingScreen);
}

/** Fades out the loading screen of index.html. */
function hideLoadingScreen(): void {
  const loading = document.getElementById('loading');
  if (!loading) return;
  loading.classList.add('done');
  window.setTimeout(() => loading.remove(), 400);
}

/** Fetches the town played last. If that fails, the game starts in the one that needs no download. */
async function loadSelectedMap(storage: Storage): Promise<void> {
  try {
    await loadWorldAssets(storage.settings.selectedMap);
  } catch (err) {
    console.error('Could not load the selected map, starting in Mikołów', err);
    storage.updateSettings({ selectedMap: 'mikolow' });
    await loadWorldAssets('mikolow');
  }
}

bootstrap().catch((err) => {
  console.error('Failed to bootstrap Raxi:', err);
  document.getElementById('loading')?.remove();
  const root = document.getElementById('ui-root');
  if (root) {
    root.innerHTML = `<div style="padding:32px;color:#ff5252;font-family:sans-serif"><h2>${t('RAXI could not start')}</h2><pre>${String(err)}</pre></div>`;
  }
});
