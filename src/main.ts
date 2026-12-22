import './ui/styles.css';
import { Game } from './core/Game';
import { PhysicsWorld } from './physics/PhysicsWorld';
import { loadVehicleModels } from './vehicle/VehicleModels';
import { loadLandmarkModels } from './world/landmarkModels';
import { loadMainSquareModel } from './world/MainSquare';

async function bootstrap(): Promise<void> {
  const canvas = document.getElementById('game-canvas') as HTMLCanvasElement | null;
  const uiRoot = document.getElementById('ui-root') as HTMLElement | null;
  if (!canvas || !uiRoot) {
    throw new Error('Missing #game-canvas or #ui-root');
  }

  await Promise.all([PhysicsWorld.initRapier(), loadVehicleModels(), loadLandmarkModels(), loadMainSquareModel()]);
  new Game(canvas, uiRoot);
}

bootstrap().catch((err) => {
  console.error('Failed to bootstrap Raxi:', err);
  const root = document.getElementById('ui-root');
  if (root) {
    root.innerHTML = `<div style="padding:32px;color:#ff5252;font-family:sans-serif"><h2>RAXI Boot Error</h2><pre>${String(err)}</pre></div>`;
  }
});
