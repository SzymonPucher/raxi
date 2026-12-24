/**
 * The modelled streets of Mikołów as they lie in streets.pack (written by blender/mikolow_streets/export.py):
 * a JSON header, then the numbers of all meshes, stored as differences from one vertex to the next.
 */

/**
 * solid: always drawn, near: details for close up, mid: not drawn far away, far: simple shapes that stand in for them there,
 * fence and leaf: pictures with holes, paint: on the road.
 */
export type StreetMeshKind = 'solid' | 'near' | 'mid' | 'far' | 'fence' | 'leaf' | 'paint';

export interface MeshInfo {
  kind: StreetMeshKind;
  vertices: number;
  indices: number;
  /** The first so many indices are what throws shadows. Paving does not, nor does what has a simple shape for far away: that is used instead. */
  split: number;
}

/** A building outline or a straight piece of fence that stops cars. */
export type StreetSolid =
  | { outline: Array<[number, number]>; low: number; high: number }
  | { line: [number, number, number, number]; high: number };

/** Earth heaped up above the terrain and the bridges between, on which the taxi drives. */
export interface StreetBank {
  points: Array<[number, number, number]>;
  /** Triangles, as numbers of points. */
  faces: Array<[number, number, number]>;
  /** So many of the last faces are paved. */
  paved: number;
}

interface Header {
  steps: number;
  kitSteps: number;
  /** Edge length of the map squares, by kind of mesh. */
  tiles: Record<StreetMeshKind, number>;
  meshes: Array<MeshInfo & { at: [number, number, number] }>;
  parts: Array<MeshInfo & { name: string }>;
  names: string[];
  copies: number;
  wires: Array<Array<[number, number, number]>>;
  solids: StreetSolid[];
  /** Where the generated scenery has to go. */
  replaced: Array<Array<[number, number]>>;
  /** Where the streets bring the whole surface along, with the roads and sidewalks on it. */
  repaved: Array<Array<[number, number]>>;
  /** Landmarks that the streets draw themselves, by id. The game still builds their walls. */
  landmarks: string[];
  banks: StreetBank[];
}

/** Whole-number vertex data: positions and texture coordinates in small steps, colours as square roots. */
export interface PackedMesh extends MeshInfo {
  position: [Int16Array, Int16Array, Int16Array];
  normal: [Int8Array, Int8Array, Int8Array];
  uv: [Int16Array, Int16Array];
  /** Red, green, blue and the number of the picture. */
  colour: [Uint8Array, Uint8Array, Uint8Array, Uint8Array];
  /** 1 where the vertex takes the colour of the copy. Only in kit parts. */
  tinted?: Uint8Array;
  index: Uint16Array | Uint32Array;
}

export interface Copy {
  name: string;
  x: number;
  y: number;
  z: number;
  yaw: number;
  scale: number;
  /** Stretches the copy upwards. */
  tall: number;
  /** Red, green and blue as square roots, 0 to 255. */
  tint: [number, number, number];
}

export interface StreetPack extends Omit<Header, 'meshes' | 'parts' | 'copies'> {
  meshes: Array<PackedMesh & { at: [number, number, number] }>;
  /** Kit parts by name and kind. */
  parts: Map<string, PackedMesh[]>;
  copies: Copy[];
}

type NumberArray = Int8Array | Uint8Array | Int16Array | Uint16Array | Uint32Array;
type NumberArrayType<T> = { new (buffer: ArrayBuffer, offset: number, length: number): T; BYTES_PER_ELEMENT: number };

export function readStreetPack(file: ArrayBuffer): StreetPack {
  const headerLength = new DataView(file).getUint32(0, true);
  const header = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 4, headerLength))) as Header;
  let at = 4 + headerLength;

  /** Reads a column and adds up its differences in place; the array type makes them wrap around as intended. */
  const column = <T extends NumberArray>(type: NumberArrayType<T>, length: number): T => {
    const values = new type(file, at, length);
    for (let i = 1; i < length; i++) values[i] += values[i - 1];
    at += Math.ceil((length * type.BYTES_PER_ELEMENT) / 4) * 4;
    return values;
  };
  const mesh = <T extends MeshInfo>(info: T, tinted: boolean): T & PackedMesh => {
    const n = info.vertices;
    return {
      ...info,
      position: [column(Int16Array, n), column(Int16Array, n), column(Int16Array, n)],
      normal: [column(Int8Array, n), column(Int8Array, n), column(Int8Array, n)],
      uv: [column(Int16Array, n), column(Int16Array, n)],
      colour: [column(Uint8Array, n), column(Uint8Array, n), column(Uint8Array, n), column(Uint8Array, n)],
      tinted: tinted ? column(Uint8Array, n) : undefined,
      index: n < 65536 ? column(Uint16Array, info.indices) : column(Uint32Array, info.indices),
    };
  };

  const meshes = header.meshes.map((info) => mesh(info, false));
  const parts = new Map<string, PackedMesh[]>();
  for (const info of header.parts) parts.set(info.name, [...(parts.get(info.name) ?? []), mesh(info, true)]);
  const places = new Float32Array(file, at, header.copies * 6);
  const looks = new Uint8Array(file, at + header.copies * 24, header.copies * 4);
  const copies = Array.from({ length: header.copies }, (_, i): Copy => {
    const [x, y, z, yaw, scale, tall] = places.subarray(i * 6, i * 6 + 6);
    const [name, r, g, b] = looks.subarray(i * 4, i * 4 + 4);
    return { name: header.names[name], x, y, z, yaw, scale, tall, tint: [r, g, b] };
  });
  return { ...header, meshes, parts, copies };
}
