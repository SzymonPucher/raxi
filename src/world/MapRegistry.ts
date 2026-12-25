import { msg } from '../i18n';
import { MapDefinition, MapId } from './mapData';
import { createCzernicaMapDefinition } from './maps/czernicaData';
import { createMikolowMapDefinition } from './maps/mikolowData';

export type { MapId } from './mapData';

export interface MapMeta {
  id: MapId;
  name: string;
  subtitle: string;
  description: string;
}

export const AVAILABLE_MAPS: readonly MapMeta[] = [
  {
    id: 'mikolow',
    name: msg('Mikołów, Poland'),
    subtitle: msg('Real Silesian Town • Hills, Rynek & Planty'),
    description:
      'Authentic Upper Silesian town with historic Rynek, Bazylika św. Wojciecha, rolling hills, rail corridor, and Park Duże Planty.',
  },
  {
    id: 'czernica',
    name: msg('Czernica, Poland'),
    subtitle: msg('Real Village near Wrocław • Bell Tower, Station & Odra'),
    description:
      'Lower Silesian village street by street: the bell tower square, the station and its level crossing, the road underpass, and quiet lanes between gardens and fields.',
  },
] as const;

export function getMapMeta(id: MapId): MapMeta {
  return AVAILABLE_MAPS.find((m) => m.id === id) ?? AVAILABLE_MAPS[0];
}

export function isMapId(value: unknown): value is MapId {
  return AVAILABLE_MAPS.some((m) => m.id === value);
}

export function createMapById(id: MapId): MapDefinition {
  return id === 'czernica' ? createCzernicaMapDefinition() : createMikolowMapDefinition();
}
