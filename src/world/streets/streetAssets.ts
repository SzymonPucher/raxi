import * as THREE from 'three';
import cutoutsUrl from '../../assets/mikolow/cutouts.webp?url';
import streetsUrl from '../../assets/mikolow/streets.pack?url';
import layers from '../../assets/mikolow/streetLayers.json';
import surfacesUrl from '../../assets/mikolow/surfaces.webp?url';
import { arrayTexture, fetchUnpacked, loadPixels } from '../town/townAssets';
import { StreetPack, readStreetPack } from './streetPack';

export interface StreetAssets {
  pack: StreetPack;
  /** Filled pictures: walls, roofs, windows, pavings, signs. */
  surfaces: THREE.DataArrayTexture;
  /** Pictures with holes: fences, railings, leaves. */
  cutouts: THREE.DataArrayTexture;
}

/** Edge length of one picture on the sheets, in pixels. */
const PICTURE = 256;

let loaded: StreetAssets | undefined;

/** The modelled streets, or undefined where they were not loaded (in tests). */
export const getStreetAssets = (): StreetAssets | undefined => loaded;

export async function loadStreetAssets(): Promise<void> {
  if (loaded) return;
  const [file, surfaces, cutouts] = await Promise.all([fetchUnpacked(streetsUrl), loadPixels(surfacesUrl), loadPixels(cutoutsUrl)]);
  loaded = {
    pack: readStreetPack(file),
    surfaces: arrayTexture(cutSheet(surfaces, layers.surfaces), PICTURE, layers.surfaces, 4),
    cutouts: arrayTexture(withMasks(cutSheet(cutouts, layers.cutouts * 2)), PICTURE, layers.cutouts, 2),
  };
}

/** Puts the pictures of a sheet one behind the other. They are read from left to right and from top to bottom. */
function cutSheet({ data, width }: ImageData, count: number): Uint8Array<ArrayBuffer> {
  const row = PICTURE * 4;
  const columns = width / PICTURE;
  const out = new Uint8Array(count * PICTURE * row);
  for (let i = 0; i < count; i++) {
    const left = (i % columns) * row;
    const top = Math.floor(i / columns) * PICTURE;
    for (let y = 0; y < PICTURE; y++) {
      const from = (top + y) * width * 4 + left;
      out.set(data.subarray(from, from + row), (i * PICTURE + y) * row);
    }
  }
  return out;
}

/** Every second picture is the mask of the one before it. */
function withMasks(pictures: Uint8Array<ArrayBuffer>): Uint8Array<ArrayBuffer> {
  const size = PICTURE * PICTURE * 4;
  const out = new Uint8Array(pictures.length / 2);
  for (let i = 0; i < out.length / size; i++) {
    const picture = pictures.subarray(2 * i * size, (2 * i + 1) * size);
    const mask = pictures.subarray((2 * i + 1) * size, (2 * i + 2) * size);
    out.set(picture, i * size);
    for (let p = 0; p < size; p += 4) out[i * size + p + 3] = mask[p];
  }
  return out;
}
