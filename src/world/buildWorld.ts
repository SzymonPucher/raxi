import cutoutsUrl from '../assets/czernica/cutouts.webp?url';
import groundUrl from '../assets/czernica/ground.webp?url';
import kitUrl from '../assets/czernica/kit.pack?url';
import placementsUrl from '../assets/czernica/placements.pack?url';
import signsUrl from '../assets/czernica/signs.webp?url';
import skyUrl from '../assets/czernica/sky.webp?url';
import surfacesUrl from '../assets/czernica/surfaces.webp?url';
import townUrl from '../assets/czernica/town.pack?url';
import { PhysicsWorld } from '../physics/PhysicsWorld';
import { CityBuildResult, buildCity } from './CityBuilder';
import { loadGarageModels } from './garageModels';
import { loadLandmarkModels } from './landmarkModels';
import { loadMainSquareModel } from './MainSquare';
import { MapDefinition, MapId } from './mapData';
import { CZERNICA_SCENERY } from './maps/czernicaData';
import { loadStreetAssets } from './streets/streetAssets';
import { buildTown } from './town/buildTown';
import { TownAssets, loadTownAssets } from './town/townAssets';

let czernica: TownAssets | undefined;

/** Downloads the models of a map. Must finish before the map is built. */
export async function loadWorldAssets(mapId: MapId): Promise<void> {
  if (mapId === 'mikolow') {
    await Promise.all([loadGarageModels(), loadLandmarkModels(), loadMainSquareModel(), loadStreetAssets()]);
    return;
  }
  await loadGarageModels();
  czernica ??= await loadTownAssets(
    {
      town: townUrl,
      kit: kitUrl,
      placements: placementsUrl,
      surfaces: surfacesUrl,
      cutouts: cutoutsUrl,
      signs: signsUrl,
      ground: groundUrl,
      sky: skyUrl,
    },
    CZERNICA_SCENERY.surfaces,
    CZERNICA_SCENERY.firstCutout
  );
}

export function buildWorld(map: MapDefinition, physics: PhysicsWorld): CityBuildResult {
  if (map.id !== 'czernica') return buildCity(map, physics);
  if (!czernica) throw new Error('The models of Czernica are not loaded');
  return buildTown(map, CZERNICA_SCENERY, czernica, physics);
}
