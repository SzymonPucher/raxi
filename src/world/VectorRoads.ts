import * as THREE from 'three';
import { MapDefinition } from './mapData';
import { markPaved } from './PavedGround';
import { isTwoLaneCarriageway } from './RoadGraph';

const GLSL_SHARED_ROAD_HELPERS = `
float roadHash(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

// Analytic anti-aliased band centered at center with half-width halfW
float aaBand(float coord, float center, float halfW) {
  float fw = max(fwidth(coord), 0.004);
  float d = abs(coord - center);
  return 1.0 - smoothstep(halfW - fw, halfW + fw, d);
}

// Lines between small stones, one for each unit of v; they blur into the average tone where they get too fine to see
float seamLines(float v, float halfW) {
  float fw = max(fwidth(v), 0.004);
  float line = 1.0 - smoothstep(halfW - fw, halfW + fw, abs(fract(v) - 0.5));
  return mix(line, halfW * 2.0, smoothstep(0.35, 0.9, fw));
}

// Analytic anti-aliased interval [lo, hi]
float aaRange(float coord, float lo, float hi) {
  float fw = max(fwidth(coord), 0.004);
  return smoothstep(lo - fw, lo + fw, coord) * (1.0 - smoothstep(hi - fw, hi + fw, coord));
}

// Dashes from lo to hi of every period. The blur is taken from the distance itself, because fract() jumps at its end.
float dashes(float dist, float period, float lo, float hi) {
  float phase = fract(dist / period);
  float fw = max(fwidth(dist / period), 0.004);
  return smoothstep(lo - fw, lo + fw, phase) * (1.0 - smoothstep(hi - fw, hi + fw, phase));
}

float roadGrain(vec2 worldXZ) {
  float g1 = roadHash(floor(worldXZ * 3.5));
  float g2 = roadHash(floor(worldXZ * 0.9));
  return (g1 * 0.6 + g2 * 0.4 - 0.5) * 0.045;
}

vec3 baseAsphaltColor(vec2 worldXZ) {
  return vec3(0.195, 0.212, 0.232) + roadGrain(worldXZ);
}

// Old asphalt, bleached by the sun
vec3 wornAsphaltColor(vec2 worldXZ) {
  return vec3(0.345, 0.338, 0.318) + roadGrain(worldXZ) * 0.7;
}

// age 0 is fresh and dark, 1 that of the old residential streets
vec3 asphaltColor(vec2 worldXZ, float age) {
  return mix(baseAsphaltColor(worldXZ), wornAsphaltColor(worldXZ), age);
}

vec3 evalSidewalkColor(vec2 worldXZ, float distFromCurb, float curbW, float distAlong, float styleCode) {
  float grain = roadGrain(worldXZ);
  if (styleCode < 0.5) {
    // Classic Raxi City sidewalk (100% unchanged)
    vec3 sidewalkCol = vec3(0.62, 0.64, 0.67) + grain * 0.7;
    float joint = aaBand(fract(distAlong / 4.0), 0.5, 0.018);
    sidewalkCol -= joint * 0.08;
    float curbLine = aaBand(distFromCurb, 0.14, 0.14);
    sidewalkCol = mix(sidewalkCol, vec3(0.42, 0.44, 0.47), curbLine);
    return sidewalkCol;
  } else if (styleCode > 2.5 && curbW <= 1.05) {
    // Highway / country compacted gravel & tarmac shoulder
    vec3 shoulderCol = vec3(0.32, 0.33, 0.34) + grain * 1.15;
    float edgeBevel = aaBand(distFromCurb, 0.08, 0.08);
    shoulderCol = mix(shoulderCol, vec3(0.24, 0.25, 0.27), edgeBevel);
    return shoulderCol;
  } else if (styleCode > 1.1 && styleCode < 1.5) {
    // Small grey concrete pavers between a kerb and an edging, as in the residential streets
    vec2 stone = vec2(distAlong / 0.2, (distFromCurb - 0.16) / 0.1);
    stone.x += 0.5 * mod(floor(stone.y), 2.0);
    float seam = max(seamLines(stone.x, 0.05), seamLines(stone.y, 0.09));
    vec3 paverCol = vec3(0.49, 0.475, 0.45) + grain * 1.3 + (roadHash(floor(stone)) - 0.5) * 0.05;
    paverCol -= seam * 0.075;
    float edging = max(step(distFromCurb, 0.16), step(curbW - 0.08, distFromCurb));
    return mix(paverCol, vec3(0.60, 0.59, 0.565) + grain * 0.6, edging);
  } else if (styleCode > 2.1 && styleCode < 2.5) {
    // Small grey granite setts with paler fields along the middle, as in ul. Okrzei
    vec2 stone = vec2(distAlong, distFromCurb - 0.18) / 0.12;
    stone.x += 0.5 * mod(floor(stone.y), 2.0);
    float seam = max(seamLines(stone.x, 0.09), seamLines(stone.y, 0.09));
    vec3 settCol = vec3(0.56, 0.555, 0.54) + grain * 0.9;
    float across = distFromCurb / max(curbW, 0.1);
    float field = step(0.3, across) * step(across, 0.78) * step(fract(distAlong / 3.4), 0.6);
    settCol = mix(settCol, vec3(0.70, 0.695, 0.675) + grain * 0.6, field);
    settCol -= seam * 0.07;
    return mix(settCol, vec3(0.62, 0.61, 0.59), step(distFromCurb, 0.18));
  } else if (styleCode > 1.5 && styleCode < 2.5) {
    // Historic Silesian Rynek / Old Town warm granite cobble promenade sidewalk
    vec3 cobbleCol = vec3(0.69, 0.65, 0.58) + grain * 0.85;
    float jointLong = aaBand(fract(distAlong / 1.8), 0.5, 0.025);
    float jointLat = aaBand(fract(distFromCurb / 0.9), 0.5, 0.028);
    cobbleCol -= max(jointLong, jointLat) * 0.065;
    float curbStone = aaBand(distFromCurb, 0.16, 0.16);
    cobbleCol = mix(cobbleCol, vec3(0.49, 0.47, 0.43), curbStone);
    return cobbleCol;
  } else {
    // Standard Polish urban/residential sidewalk (paving slabs + sharp concrete curb)
    vec3 sidewalkCol = vec3(0.65, 0.66, 0.68) + grain * 0.65;
    float jointLong = aaBand(fract(distAlong / 2.2), 0.5, 0.02);
    float jointLat = aaBand(fract(distFromCurb / 1.1), 0.5, 0.022);
    sidewalkCol -= max(jointLong, jointLat * 0.6) * 0.07;
    float curbLine = aaBand(distFromCurb, 0.15, 0.15);
    sidewalkCol = mix(sidewalkCol, vec3(0.41, 0.43, 0.46), curbLine);
    float outerTrim = aaBand(distFromCurb, max(0.2, curbW - 0.08), 0.08);
    sidewalkCol = mix(sidewalkCol, vec3(0.50, 0.52, 0.54), outerTrim * 0.55);
    return sidewalkCol;
  }
}
`;

/** Residential streets with old, pale asphalt and no painted lines. */
const WORN_STREETS = new Set(['ul. Stolarska', 'ul. Henryka Dąbrowskiego', 'ul. Stefana Okrzei', 'ul. Krótka', 'ul. Kwietna']);
/** How much of that paleness the main roads of Mikołów have */
const MAIN_ROAD_AGE = 0.45;

/**
 * Creates a MeshLambertMaterial upgraded via onBeforeCompile with an analytic,
 * resolution-independent GLSL vector shader for asphalt grain, variable-width sidewalks/curbs,
 * road centerlines, dashed white lane dividers, solid edge lines, and zebra crosswalks.
 * Preserves Raxi City rendering 100% identically when styleCode == 0, and enables authentic
 * Polish/Silesian road & sidewalk styling when styleCode >= 1.
 */
function createVectorRoadMaterial(): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({
    color: 0xffffff,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });

  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        attribute vec4 aRoadData;
        attribute vec3 aRoadFlags;
        attribute vec4 aRoadStyle;
        varying vec4 vRoadData;
        varying vec3 vRoadFlags;
        varying vec4 vRoadStyle;
        varying vec2 vWorldXZ;`
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        vRoadData = aRoadData;
        vRoadFlags = aRoadFlags;
        vRoadStyle = aRoadStyle;
        vWorldXZ = (modelMatrix * vec4(position, 1.0)).xz;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec4 vRoadData;
        varying vec3 vRoadFlags;
        varying vec4 vRoadStyle;
        varying vec2 vWorldXZ;
        ${GLSL_SHARED_ROAD_HELPERS}`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        {
          // vRoadData: x = signed lateral meters from centerline, y = distFromStart, z = distFromEnd, w = asphaltWidth
          // vRoadFlags: x = lanesPerDir (1 or 2, 3 on main roads; without lines: -1, -2 on worn and -3 on main roads), y = startHasLight, z = endHasLight
          // vRoadStyle: x = curbWidth, y = startCurbTrim, z = endCurbTrim, w = styleCode
          float lat = vRoadData.x;
          float absLat = abs(lat);
          float distStart = vRoadData.y;
          float distEnd = vRoadData.z;
          float roadW = vRoadData.w;
          float halfW = roadW * 0.5;
          float dEnd = min(distStart, distEnd);
          float nearLight = (distStart < distEnd) ? vRoadFlags.y : vRoadFlags.z;
          float lanes = vRoadFlags.x;
          float curbW = vRoadStyle.x;
          float curbTrim = (distStart < distEnd) ? vRoadStyle.y : vRoadStyle.z;
          float styleCode = vRoadStyle.w;

          // Trim outer sidewalk curbs cleanly at intersections so cross-streets stay open asphalt
          if (absLat > halfW && dEnd < curbTrim) {
            discard;
          }

          // Base dark asphalt matching intersection hubs seamlessly in world space
          vec3 asphaltCol = asphaltColor(vWorldXZ, abs( lanes ) > 2.5 ? ${MAIN_ROAD_AGE} : lanes < -1.5 ? 1.0 : 0.0);
          float wear = aaBand(absLat, halfW * 0.5, halfW * 0.22);
          asphaltCol -= wear * 0.014;

          vec3 col = asphaltCol;

          // Sidewalk / curb border outside asphalt (|lat| > halfW)
          float fwLat = max(fwidth(absLat), 0.005);
          float isSidewalk = (curbW > 0.05) ? smoothstep(halfW - fwLat, halfW + fwLat, absLat) : 0.0;
          if (isSidewalk > 0.001) {
            vec3 swCol = evalSidewalkColor(vWorldXZ, max(0.0, absLat - halfW), curbW, distStart, styleCode);
            col = mix(col, swCol, isSidewalk);
          }

          // Vector road markings inside asphalt
          if (absLat < halfW) {
            if (styleCode < 0.5) {
              // Classic Raxi City road markings (100% unchanged)
              float markTrim = nearLight > 0.5 ? 11.4 : 8.8;
              float inLaneZone = smoothstep(markTrim - 0.15, markTrim + 0.15, dEnd);

              float outerLine = aaBand(absLat, halfW - 0.38, 0.085) * inLaneZone;
              col = mix(col, vec3(0.90, 0.92, 0.94), outerLine);

              float yellowLeft = aaBand(lat, -0.15, 0.065);
              float yellowRight = aaBand(lat, 0.15, 0.065);
              float doubleYellow = max(yellowLeft, yellowRight) * inLaneZone;
              col = mix(col, vec3(0.96, 0.77, 0.10), doubleYellow);

              if (lanes > 1.5) {
                float dashPeriod = 8.0;
                float dashPhase = fract(distStart / dashPeriod);
                float dashMask = aaRange(dashPhase, 0.15, 0.58);
                float laneLine = aaBand(absLat, halfW * 0.5, 0.075) * dashMask * inLaneZone;
                col = mix(col, vec3(0.91, 0.93, 0.95), laneLine);
              }

              if (nearLight > 0.5) {
                float inCrosswalk = aaRange(dEnd, 8.2, 10.7);
                if (inCrosswalk > 0.001) {
                  float stripePhase = fract((lat + halfW) / 1.15);
                  float zebra = aaRange(stripePhase, 0.18, 0.72) * aaRange(absLat, 0.0, halfW - 0.55);
                  col = mix(col, vec3(0.92, 0.94, 0.96), zebra * inCrosswalk * 0.92);
                }
                float stopBar = aaRange(dEnd, 11.0, 11.45) * aaRange(absLat, 0.25, halfW - 0.45);
                col = mix(col, vec3(0.92, 0.94, 0.96), stopBar * 0.9);
              }
            } else {
              // Authentic Polish / European road markings (white lines, adaptive intersection trim)
              float edgeLen = distStart + distEnd;
              float cwStart = curbTrim + 0.2;
              float cwEnd = curbTrim + 2.5;
              float baseTrim = nearLight > 0.5 ? (cwEnd + 0.9) : (curbTrim + 0.7);
              float markTrim = min(baseTrim, edgeLen * 0.38);
              float inLaneZone = smoothstep(markTrim - 0.15, markTrim + 0.15, dEnd);

              if (lanes > -0.5) {
                if (roadW >= 7.5) {
                  // Main roads have a paved shoulder outside a wide line.
                  float outerLine = lanes > 2.5 ? aaBand(absLat, halfW - 1.0, 0.11) : aaBand(absLat, halfW - 0.32, 0.075);
                  col = mix(col, vec3(0.91, 0.93, 0.95), outerLine * inLaneZone * 0.9);
                }

                if (lanes > 2.5) {
                  // 1-way 2-lane carriageway: single dashed white lane divider down the center
                  float dashMask = dashes(distStart, 9.0, 0.15, 0.6);
                  float laneLine = aaBand(lat, 0.0, 0.08) * dashMask * inLaneZone;
                  col = mix(col, vec3(0.91, 0.93, 0.95), laneLine * 0.92);
                } else if (lanes > 1.5) {
                  // 2-way 2-lane-per-dir avenue/highway: double solid white centerline + dashed lane dividers
                  float wLeft = aaBand(lat, -0.13, 0.06);
                  float wRight = aaBand(lat, 0.13, 0.06);
                  float doubleWhite = max(wLeft, wRight) * inLaneZone;
                  col = mix(col, vec3(0.93, 0.95, 0.97), doubleWhite);

                  float dashMask = dashes(distStart, 8.0, 0.15, 0.55);
                  float laneLine = aaBand(absLat, halfW * 0.5, 0.07) * dashMask * inLaneZone;
                  col = mix(col, vec3(0.91, 0.93, 0.95), laneLine * 0.92);
                } else if (lanes > 0.5 && roadW >= 7.0) {
                  // 2-way 1-lane-per-dir street: dashed white centerline
                  float dashMask = dashes(distStart, 6.0, 0.18, 0.58);
                  float centerDash = aaBand(lat, 0.0, 0.065) * dashMask * inLaneZone;
                  col = mix(col, vec3(0.91, 0.93, 0.95), centerDash * 0.92);
                }
              }

              if (nearLight > 0.5 && edgeLen > curbTrim * 2.0 + 7.5) {
                float inCrosswalk = aaRange(dEnd, cwStart, cwEnd);
                if (inCrosswalk > 0.001) {
                  float zebra = dashes(lat + halfW, 1.0, 0.22, 0.72) * aaRange(absLat, 0.0, halfW - 0.45);
                  col = mix(col, vec3(0.94, 0.95, 0.97), zebra * inCrosswalk * 0.93);
                }
                float stopBar = aaRange(dEnd, cwEnd + 0.35, cwEnd + 0.78) * aaRange(absLat, 0.22, halfW - 0.4);
                col = mix(col, vec3(0.94, 0.95, 0.97), stopBar * 0.9);
              }
            }
          }

          diffuseColor.rgb = col;
        }`
      );
  };

  return mat;
}

/**
 * World-space procedural asphalt material for intersection hubs so junctions match
 * connected road ribbons with zero color or grain seam.
 */
function createIntersectionAsphaltMaterial(): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({
    color: 0xffffff,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });

  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        attribute float aAge;
        varying float vAge;
        varying vec2 vWorldXZ;`
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        vAge = aAge;
        vWorldXZ = (modelMatrix * vec4(position, 1.0)).xz;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying float vAge;
        varying vec2 vWorldXZ;
        ${GLSL_SHARED_ROAD_HELPERS}`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        diffuseColor.rgb = asphaltColor(vWorldXZ, vAge);`
      );
  };

  return mat;
}

/**
 * Procedural sidewalk & curb-bevel material for intersection corner fillets and cul-de-sacs,
 * matching road ribbon sidewalks seamlessly.
 */
function createSidewalkFilletMaterial(): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({
    color: 0xffffff,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });

  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        attribute vec4 aFilletStyle;
        varying vec4 vFilletStyle;
        varying vec2 vWorldXZ;`
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        vFilletStyle = aFilletStyle;
        vWorldXZ = (modelMatrix * vec4(position, 1.0)).xz;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec4 vFilletStyle;
        varying vec2 vWorldXZ;
        ${GLSL_SHARED_ROAD_HELPERS}`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        {
          // aFilletStyle: x = distFromCurbEdge, y = curbW, z = distAlongCurve, w = styleCode
          diffuseColor.rgb = evalSidewalkColor(
            vWorldXZ,
            vFilletStyle.x,
            vFilletStyle.y,
            vFilletStyle.z,
            vFilletStyle.w
          );
        }`
      );
  };

  return mat;
}

function createShortcutPathMaterial(): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({
    color: 0xffffff,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  });

  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        attribute vec2 aPathLat;
        varying vec2 vPathLat;
        varying vec2 vWorldXZ;`
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        vPathLat = aPathLat;
        vWorldXZ = (modelMatrix * vec4(position, 1.0)).xz;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec2 vPathLat;
        varying vec2 vWorldXZ;
        float pHash(vec2 p) {
          return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
        }`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        {
          float grain = (pHash(floor(vWorldXZ * 2.5)) - 0.5) * 0.08;
          vec3 gravel = vec3(0.64, 0.56, 0.43) + grain;
          float edgeFade = smoothstep(vPathLat.y - 0.45, vPathLat.y, abs(vPathLat.x));
          gravel = mix(gravel, vec3(0.46, 0.42, 0.34), edgeFade * 0.45);
          diffuseColor.rgb = gravel;
        }`
      );
  };

  return mat;
}

/**
 * Analytic GLSL railway track shader: crushed granite ballast bed, rhythmic timber/concrete
 * sleepers every 0.72m, and gleaming twin 1.44m standard-gauge steel rails (1 merged draw call!).
 */
function createRailLineMaterial(): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({
    color: 0xffffff,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  });

  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        attribute vec2 aRailUV;
        varying vec2 vRailUV;
        varying vec2 vWorldXZ;`
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        vRailUV = aRailUV;
        vWorldXZ = (modelMatrix * vec4(position, 1.0)).xz;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec2 vRailUV;
        varying vec2 vWorldXZ;

        float rHash(vec2 p) {
          return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
        }

        float rBand(float coord, float center, float halfW) {
          float fw = max(fwidth(coord), 0.004);
          return 1.0 - smoothstep(halfW - fw, halfW + fw, abs(coord - center));
        }`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        {
          float lat = vRailUV.x;
          float absLat = abs(lat);
          float distAlong = vRailUV.y;

          float g1 = rHash(floor(vWorldXZ * 6.0));
          float g2 = rHash(floor(vWorldXZ * 1.8));
          float gravelNoise = (g1 * 0.65 + g2 * 0.35 - 0.5) * 0.12;
          vec3 col = vec3(0.41, 0.39, 0.36) + gravelNoise;

          float edgeShade = smoothstep(1.65, 2.55, absLat);
          col = mix(col, vec3(0.28, 0.27, 0.24) + gravelNoise * 0.6, edgeShade * 0.65);

          float sleeperPhase = fract(distAlong / 0.72);
          float sleeperMask = rBand(sleeperPhase, 0.5, 0.18) * (1.0 - smoothstep(1.18, 1.26, absLat));
          col = mix(col, vec3(0.24, 0.20, 0.17), sleeperMask * 0.92);

          float railWeb = rBand(absLat, 0.72, 0.085);
          col = mix(col, vec3(0.32, 0.22, 0.16), railWeb);
          float railTop = rBand(absLat, 0.72, 0.042);
          col = mix(col, vec3(0.76, 0.80, 0.84), railTop);

          diffuseColor.rgb = col;
        }`
      );
  };

  return mat;
}

/**
 * Intersects two 2D rays `p0 + t*d0` and `p1 + s*d1` in XZ.
 */
function rayRayIntersect2D(
  p0x: number,
  p0z: number,
  d0x: number,
  d0z: number,
  p1x: number,
  p1z: number,
  d1x: number,
  d1z: number
): { t: number; s: number; x: number; z: number } | null {
  const det = d0x * d1z - d0z * d1x;
  if (Math.abs(det) < 1e-4) return null;
  const rx = p1x - p0x;
  const rz = p1z - p0z;
  const t = (rx * d1z - rz * d1x) / det;
  const s = (rx * d0z - rz * d0x) / det;
  return { t, s, x: p0x + d0x * t, z: p0z + d0z * t };
}

/**
 * Pushes a triangle into `indices` while enforcing upward (+Y) face winding in XZ.
 */
function pushUpTri(
  indices: number[],
  positions: number[],
  i0: number,
  i1: number,
  i2: number
): void {
  const x0 = Math.fround(positions[i0 * 3]);
  const z0 = Math.fround(positions[i0 * 3 + 2]);
  const x1 = Math.fround(positions[i1 * 3]);
  const z1 = Math.fround(positions[i1 * 3 + 2]);
  const x2 = Math.fround(positions[i2 * 3]);
  const z2 = Math.fround(positions[i2 * 3 + 2]);
  const ny = (z1 - z0) * (x2 - x0) - (x1 - x0) * (z2 - z0);
  if (Math.abs(ny) < 1e-4) return;
  if (ny > 0) {
    indices.push(i0, i1, i2);
  } else {
    indices.push(i0, i2, i1);
  }
}

/**
 * Builds purely visual, infinite-resolution vector road ribbons, non-overlapping intersection hubs,
 * outward-facing curb fillets, smooth 2-arm bend bridges, shortcut paths, and railway tracks
 * subdivided so every vertex sits flush on `map.heightMap.sample(x, z)`.
 * Adds ZERO physics colliders — the single Terrain HeightMap collider remains the sole ground surface.
 * Roads, sidewalks and roundabout islands that lie where `isRepaved` says so are left out: the modelled streets bring them along.
 */
export function buildVectorRoads(map: MapDefinition, isRepaved: (x: number, z: number) => boolean = () => false): THREE.Group {
  const group = new THREE.Group();
  group.name = 'roads';
  const hm = map.heightMap;
  const isMikolow = map.id === 'mikolow';
  const visualLift = isMikolow ? 0.055 : 0.035;
  const townhall = isMikolow ? map.landmarks.find((l) => l.style === 'townhall') : undefined;
  const rynekX = townhall ? townhall.x + 22 : 0;
  const rynekZ = townhall ? townhall.z - 25 : 0;

  const edges = map.graph.edges.filter((e) => {
    const [a, b] = [map.graph.getNode(e.from), map.graph.getNode(e.to)];
    return !a || !b || !isRepaved((a.x + b.x) / 2, (a.z + b.z) / 2);
  });
  /** Leaves out the triangles that lie entirely where the ground is paved already: sidewalks beside roads that stay. */
  const withoutRepaved = (indices: number[], positions: number[]): number[] => {
    const kept: number[] = [];
    for (let i = 0; i < indices.length; i += 3) {
      const corners = [indices[i], indices[i + 1], indices[i + 2]];
      const x = corners.reduce((sum, c) => sum + positions[c * 3], 0) / 3;
      const z = corners.reduce((sum, c) => sum + positions[c * 3 + 2], 0) / 3;
      // The corners themselves often lie right on the edge of the paving, so the test looks a little further inside.
      const isCovered = isRepaved(x, z) && corners.every((c) => isRepaved(x + (positions[c * 3] - x) * 0.85, z + (positions[c * 3 + 2] - z) * 0.85));
      if (!isCovered) kept.push(...corners);
    }
    return kept;
  };

  const isWorn = (edge: (typeof map.graph.edges)[number]): boolean => isMikolow && WORN_STREETS.has(edge.name ?? '');
  const onMainRoad = new Set(isMikolow ? edges.filter(isTwoLaneCarriageway).flatMap((e) => [e.from, e.to]) : []);
  /** A few metres of a side road between the carriageways of a main road, in the middle of a large junction */
  const isInJunction = (edge: (typeof map.graph.edges)[number]): boolean => {
    if (isTwoLaneCarriageway(edge) || !onMainRoad.has(edge.from) || !onMainRoad.has(edge.to)) return false;
    const [a, b] = [map.graph.getNode(edge.from)!, map.graph.getNode(edge.to)!];
    return Math.hypot(a.x - b.x, a.z - b.z) < 30;
  };
  /** How bleached the asphalt of a road is, from 0 to 1 */
  const ageOf = (edge: (typeof map.graph.edges)[number]): number =>
    isWorn(edge) ? 1 : isMikolow && (isTwoLaneCarriageway(edge) || isInJunction(edge)) ? MAIN_ROAD_AGE : 0;

  const computeStyleCode = (
    edge: (typeof map.graph.edges)[number],
    ax: number,
    az: number,
    bx: number,
    bz: number,
    maxCurbW: number
  ): number => {
    if (!isMikolow) return 0.0;
    const midX = (ax + bx) * 0.5;
    const midZ = (az + bz) * 0.5;
    const nearRynek =
      Math.hypot(midX - rynekX, midZ - rynekZ) < 165 ||
      Boolean(edge.name && edge.name.toLowerCase().includes('rynek'));
    // The part of ul. Okrzei that lies in the old town has setts, all other old residential streets have pavers.
    if (isWorn(edge)) return edge.name?.includes('Okrzei') && edge.width > 8 ? 2.2 : 1.2;
    if (edge.roadType === 'highway' || edge.roadType === 'country') return 3.0;
    if (nearRynek || maxCurbW >= 3.0) return 2.0;
    return 1.0;
  };

  const getLanesMode = (edge: (typeof map.graph.edges)[number]): number => {
    if (!isMikolow) return edge.lanesPerDir;
    if (isWorn(edge)) return -2.0;
    if (isInJunction(edge)) return -3.0;
    if (edge.isOneWay) return isTwoLaneCarriageway(edge) ? 3.0 : 0.0;
    return edge.lanesPerDir;
  };

  interface EdgeSideClip {
    /** Bisector angle tangent tan(dTheta/2) on left/right side at start or end of edge */
    startLeftTan?: number;
    startRightTan?: number;
    endLeftTan?: number;
    endRightTan?: number;
  }

  interface NodeArm {
    edge: (typeof map.graph.edges)[number];
    ux: number;
    uz: number;
    angle: number;
    halfW: number;
    curbW: number;
    /** Sidewalk width (m) on LEFT side looking outward from this node along (ux, uz) */
    leftCurbW: number;
    /** Sidewalk width (m) on RIGHT side looking outward from this node along (ux, uz) */
    rightCurbW: number;
    totalHalf: number;
    edgeLen: number;
    trim: number;
    styleCode: number;
    /** Active acute-fork bisector tangent on arm's left/right side looking outward from this node */
    clipLeftTan?: number;
    clipRightTan?: number;
  }

  interface RoundaboutInfo {
    id: string;
    cx: number;
    cz: number;
    ringW: number;
    halfRing: number;
    avgR: number;
    nodeSet: Set<string>;
    sampleRadiusAtAngle: (ang: number) => number;
    styleCode: number;
    /** Part of an old residential street, where the modelled streets bring the lawn in the middle */
    worn: boolean;
  }

  const nodeArms = new Map<string, NodeArm[]>();
  const edgeTrims = new Map<string, { startTrim: number; endTrim: number }>();
  const edgeClips = new Map<string, EdgeSideClip>();

  const setEdgeClip = (
    edgeId: string,
    isForward: boolean,
    armSide: 'left' | 'right',
    tanHalf: number
  ): void => {
    let clip = edgeClips.get(edgeId);
    if (!clip) {
      clip = {};
      edgeClips.set(edgeId, clip);
    }
    if (isForward) {
      if (armSide === 'left') {
        clip.startLeftTan = clip.startLeftTan !== undefined ? Math.min(clip.startLeftTan, tanHalf) : tanHalf;
      } else {
        clip.startRightTan = clip.startRightTan !== undefined ? Math.min(clip.startRightTan, tanHalf) : tanHalf;
      }
    } else {
      // Looking backward along edge (to -> from): arm left = edge endRight, arm right = edge endLeft
      if (armSide === 'left') {
        clip.endRightTan = clip.endRightTan !== undefined ? Math.min(clip.endRightTan, tanHalf) : tanHalf;
      } else {
        clip.endLeftTan = clip.endLeftTan !== undefined ? Math.min(clip.endLeftTan, tanHalf) : tanHalf;
      }
    }
  };

  const evalClippedCrossSection = (
    edgeId: string,
    len: number,
    halfW: number,
    leftCurbW: number,
    rightCurbW: number,
    distStart: number
  ): {
    leftAsph: number;
    rightAsph: number;
    leftCurb: number;
    rightCurb: number;
    leftClipped: boolean;
    rightClipped: boolean;
  } => {
    const clip = edgeClips.get(edgeId);
    if (!clip) {
      return {
        leftAsph: halfW,
        rightAsph: halfW,
        leftCurb: leftCurbW,
        rightCurb: rightCurbW,
        leftClipped: false,
        rightClipped: false,
      };
    }
    const distEnd = Math.max(0, len - distStart);
    let maxL = Infinity;
    if (clip.startLeftTan !== undefined) maxL = Math.min(maxL, Math.max(0, distStart) * clip.startLeftTan);
    if (clip.endLeftTan !== undefined) maxL = Math.min(maxL, distEnd * clip.endLeftTan);
    let maxR = Infinity;
    if (clip.startRightTan !== undefined) maxR = Math.min(maxR, Math.max(0, distStart) * clip.startRightTan);
    if (clip.endRightTan !== undefined) maxR = Math.min(maxR, distEnd * clip.endRightTan);

    const leftClipped = maxL < halfW + 0.75;
    const rightClipped = maxR < halfW + 0.75;
    const leftAsph = Math.max(0.02, Math.min(halfW, maxL));
    const rightAsph = Math.max(0.02, Math.min(halfW, maxR));
    const leftCurb = leftClipped ? 0 : Math.max(0, Math.min(leftCurbW, maxL - leftAsph));
    const rightCurb = rightClipped ? 0 : Math.max(0, Math.min(rightCurbW, maxR - rightAsph));
    return { leftAsph, rightAsph, leftCurb, rightCurb, leftClipped, rightClipped };
  };

  /** Evaluates clipped left/right asphalt & curb widths at distance `d` outward from `nodeId` along `arm`. */
  const evalArmCrossSection = (
    arm: NodeArm,
    nodeId: string,
    dFromNode: number
  ): {
    leftW: number;
    rightW: number;
    leftCurb: number;
    rightCurb: number;
    leftClipped: boolean;
    rightClipped: boolean;
  } => {
    const isForward = arm.edge.from === nodeId;
    const distStart = isForward ? dFromNode : arm.edgeLen - dFromNode;
    const edgeLeftCurb = isForward ? arm.leftCurbW : arm.rightCurbW;
    const edgeRightCurb = isForward ? arm.rightCurbW : arm.leftCurbW;
    const cs = evalClippedCrossSection(
      arm.edge.id,
      arm.edgeLen,
      arm.halfW,
      edgeLeftCurb,
      edgeRightCurb,
      distStart
    );
    if (isForward) {
      return {
        leftW: cs.leftAsph,
        rightW: cs.rightAsph,
        leftCurb: cs.leftCurb,
        rightCurb: cs.rightCurb,
        leftClipped: cs.leftClipped,
        rightClipped: cs.rightClipped,
      };
    }
    return {
      leftW: cs.rightAsph,
      rightW: cs.leftAsph,
      leftCurb: cs.rightCurb,
      rightCurb: cs.leftCurb,
      leftClipped: cs.rightClipped,
      rightClipped: cs.leftClipped,
    };
  };

  for (const e of edges) {
    edgeTrims.set(e.id, { startTrim: 0, endTrim: 0 });
  }

  // Group roundabout edges and precompute roundabout geometry BEFORE computing node/approach trims
  const roundabouts = new Map<string, Array<(typeof map.graph.edges)[number]>>();
  for (const e of edges) {
    if (e.isRoundabout && e.roundaboutId) {
      let list = roundabouts.get(e.roundaboutId);
      if (!list) {
        list = [];
        roundabouts.set(e.roundaboutId, list);
      }
      list.push(e);
    }
  }

  const roundaboutNodeIds = new Set<string>();
  const roundaboutInfos: RoundaboutInfo[] = [];

  for (const [rbId, rbEdges] of roundabouts.entries()) {
    const rbNodeSet = new Set<string>();
    let sumW = 0;
    for (const e of rbEdges) {
      rbNodeSet.add(e.from);
      rbNodeSet.add(e.to);
      sumW += e.width;
    }
    const center = rbEdges[0].roundaboutCenter;
    const rbNodes = Array.from(rbNodeSet)
      .map((id) => map.graph.getNode(id)!)
      .filter(Boolean);
    if (rbNodes.length < 3) continue;

    const cx = center ? center.x : rbNodes.reduce((s, n) => s + n.x, 0) / rbNodes.length;
    const cz = center ? center.z : rbNodes.reduce((s, n) => s + n.z, 0) / rbNodes.length;

    const nodePolar = rbNodes
      .map((n) => ({
        ang: Math.atan2(n.z - cz, n.x - cx),
        rad: Math.hypot(n.x - cx, n.z - cz),
      }))
      .sort((a, b) => a.ang - b.ang);

    const sampleRadiusAtAngle = (ang: number): number => {
      if (nodePolar.length === 0) return center?.radius ?? 12;
      let a = ang;
      while (a < nodePolar[0].ang) a += Math.PI * 2;
      while (a >= nodePolar[0].ang + Math.PI * 2) a -= Math.PI * 2;
      for (let i = 0; i < nodePolar.length; i++) {
        const p0 = nodePolar[i];
        const p1 = nodePolar[(i + 1) % nodePolar.length];
        const a0 = p0.ang;
        const a1 = i + 1 < nodePolar.length ? p1.ang : p1.ang + Math.PI * 2;
        if (a >= a0 && a <= a1) {
          const t = (a - a0) / Math.max(0.0001, a1 - a0);
          return p0.rad + (p1.rad - p0.rad) * t;
        }
      }
      return nodePolar[0].rad;
    };

    const ringW = Math.max(7.0, sumW / rbEdges.length);
    const halfRing = ringW * 0.5;
    const avgR = nodePolar.reduce((s, p) => s + p.rad, 0) / nodePolar.length;
    const rbStyle = computeStyleCode(rbEdges[0], cx, cz, cx, cz, 2.0);
    for (const nid of rbNodeSet) roundaboutNodeIds.add(nid);

    roundaboutInfos.push({
      id: rbId,
      cx,
      cz,
      ringW,
      halfRing,
      avgR,
      nodeSet: rbNodeSet,
      sampleRadiusAtAngle,
      styleCode: rbStyle,
      worn: isWorn(rbEdges[0]),
    });
  }

  // Precompute non-shortcut, non-roundabout segments for parallel-carriageway side clearance clipping
  // and for junctions that lie close together
  interface ParallelSeg {
    id: string;
    from: string;
    to: string;
    ax: number;
    az: number;
    bx: number;
    bz: number;
    dx: number;
    dz: number;
    lenSq: number;
    dirX: number;
    dirZ: number;
    halfW: number;
    isMain: boolean;
    minX: number;
    maxX: number;
    minZ: number;
    maxZ: number;
  }
  const parallelSegs: ParallelSeg[] = [];
  if (isMikolow) {
    for (const e of edges) {
      if (e.isShortcut || e.isRoundabout) continue;
      const a = map.graph.getNode(e.from);
      const b = map.graph.getNode(e.to);
      if (!a || !b) continue;
      const dx = b.x - a.x;
      const dz = b.z - a.z;
      const lenSq = dx * dx + dz * dz;
      const len = Math.sqrt(lenSq);
      if (len < 0.5) continue;
      const pad = e.width * 0.5 + 14;
      parallelSegs.push({
        id: e.id,
        from: e.from,
        to: e.to,
        ax: a.x,
        az: a.z,
        bx: b.x,
        bz: b.z,
        dx,
        dz,
        lenSq,
        dirX: dx / len,
        dirZ: dz / len,
        halfW: e.width * 0.5,
        isMain: isTwoLaneCarriageway(e),
        minX: Math.min(a.x, b.x) - pad,
        maxX: Math.max(a.x, b.x) + pad,
        minZ: Math.min(a.z, b.z) - pad,
        maxZ: Math.max(a.z, b.z) + pad,
      });
    }
  }

  /** Whether a spot lies on the asphalt of a road, at least `margin` metres from its edge */
  const onAsphalt = (x: number, z: number, margin: number): boolean =>
    parallelSegs.some((ps) => {
      if (x < ps.minX || x > ps.maxX || z < ps.minZ || z > ps.maxZ) return false;
      const t = Math.min(1, Math.max(0, ((x - ps.ax) * ps.dx + (z - ps.az) * ps.dz) / ps.lenSq));
      return Math.hypot(x - ps.ax - ps.dx * t, z - ps.az - ps.dz * t) < ps.halfW - margin;
    });

  /** Roads shorter than this lie between two junctions so close together that one reaches into the other */
  const CROWDED = 14;

  /** Ground beside such short links that is asphalt instead of sidewalk, because a side road joins there */
  const wideAsphalt = new Map<string, { corners: Array<[number, number]>; age: number }>();

  /** Width of the sidewalks on both sides of a road, seen from its start */
  const sidewalksOf = (e: (typeof map.graph.edges)[number]): { left: number; right: number } => {
    const either =
      e.sidewalkWidth !== undefined ? Math.max(0, e.sidewalkWidth) : e.roadType === 'country' ? 0.65 : 1.55;
    const left = e.sidewalkLeftWidth !== undefined ? Math.max(0, e.sidewalkLeftWidth) : either;
    const right = e.sidewalkRightWidth !== undefined ? Math.max(0, e.sidewalkRightWidth) : either;
    const a = map.graph.getNode(e.from);
    const b = map.graph.getNode(e.to);
    const len = a && b ? Math.hypot(b.x - a.x, b.z - a.z) : 0;
    if (!isMikolow || !a || !b || len < 0.5 || len > CROWDED) return { left, right };
    const isTaken = (width: number, side: number): boolean => {
      const at = (t: number, off: number): [number, number] => [
        a.x + (b.x - a.x) * t - ((b.z - a.z) * off * side) / len,
        a.z + (b.z - a.z) * t + ((b.x - a.x) * off * side) / len,
      ];
      const half = e.width * 0.5;
      if (!onAsphalt(...at(0.5, half + width * 0.5), 0.3)) return false;
      wideAsphalt.set(e.id + side, {
        corners: [at(0, half - 0.3), at(1, half - 0.3), at(1, half + width), at(0, half + width)],
        age: ageOf(e),
      });
      return true;
    };
    return { left: isTaken(left, -1) ? 0 : left, right: isTaken(right, 1) ? 0 : right };
  };

  for (const node of map.graph.nodes.values()) {
    const seenEdges = new Set<string>();
    const arms: NodeArm[] = [];

    for (const e of edges) {
      if (e.isShortcut || e.isRoundabout) continue;
      if (e.from !== node.id && e.to !== node.id) continue;
      if (seenEdges.has(e.id)) continue;
      seenEdges.add(e.id);

      const otherId = e.from === node.id ? e.to : e.from;
      const other = map.graph.getNode(otherId);
      if (!other) continue;
      const dx = other.x - node.x;
      const dz = other.z - node.z;
      const len = Math.hypot(dx, dz);
      if (len < 0.5) continue;

      const ux = dx / len;
      const uz = dz / len;
      const halfW = e.width * 0.5;
      const { left: edgeLeftCurbW, right: edgeRightCurbW } = sidewalksOf(e);
      const isForwardFromNode = e.from === node.id;
      const leftCurbW = isForwardFromNode ? edgeLeftCurbW : edgeRightCurbW;
      const rightCurbW = isForwardFromNode ? edgeRightCurbW : edgeLeftCurbW;
      const curbW = Math.max(leftCurbW, rightCurbW);
      const styleCode = computeStyleCode(e, node.x, node.z, other.x, other.z, curbW);

      arms.push({
        edge: e,
        ux,
        uz,
        angle: Math.atan2(uz, ux),
        halfW,
        curbW,
        leftCurbW,
        rightCurbW,
        totalHalf: halfW + curbW,
        edgeLen: len,
        trim: 0,
        styleCode,
      });
    }

    arms.sort((a, b) => a.angle - b.angle);
    nodeArms.set(node.id, arms);

    if (roundaboutNodeIds.has(node.id)) {
      // Roundabout node approach trims are computed after acute-fork clips are registered
      continue;
    }

    if (arms.length === 2) {
      const a0 = arms[0];
      const a1 = arms[1];
      let dTheta = Math.abs(a1.angle - a0.angle);
      if (dTheta > Math.PI) dTheta = Math.PI * 2 - dTheta;
      const widthsMatch =
        Math.abs(a0.halfW - a1.halfW) < 0.05 &&
        Math.abs(a0.leftCurbW - a1.rightCurbW) < 0.05 &&
        Math.abs(a0.rightCurbW - a1.leftCurbW) < 0.05;

      if (Math.abs(Math.PI - dTheta) >= 0.03 || !widthsMatch) {
        const halfBend = Math.max(0, (Math.PI - dTheta) * 0.5);
        const miterDist = Math.max(a0.halfW, a1.halfW) * Math.tan(Math.min(halfBend, 1.15));
        const maxTrim = Math.min(a0.edgeLen, a1.edgeLen) * 0.42;
        const trim = Math.min(maxTrim, Math.max(0.8, miterDist + 1.0));
        a0.trim = trim;
        a1.trim = trim;
        for (const arm of [a0, a1]) {
          const et = edgeTrims.get(arm.edge.id)!;
          if (arm.edge.from === node.id) et.startTrim = trim;
          else et.endTrim = trim;
        }
      }
    } else if (arms.length >= 3) {
      const maxHalfW = Math.max(...arms.map((a) => a.halfW));
      const filletR = isMikolow ? 2.2 : 3.0;
      const minTrims = new Array<number>(arms.length).fill(maxHalfW + 1.0);

      for (let i = 0; i < arms.length; i++) {
        const a0 = arms[i];
        const a1 = arms[(i + 1) % arms.length];
        const r0x = -a0.uz;
        const r0z = a0.ux;
        const r1x = -a1.uz;
        const r1z = a1.ux;

        let dTheta = a1.angle - a0.angle;
        if (dTheta <= 0) dTheta += Math.PI * 2;
        const nextIdx = (i + 1) % arms.length;

        if (dTheta > 0.04 && dTheta < 1.15) {
          // Acute Y-fork / roundabout splitter: register per-slice bisector clip instead of inflating trim to 30–50m
          const tanHalf = Math.tan(dTheta * 0.5);
          a0.clipRightTan = a0.clipRightTan !== undefined ? Math.min(a0.clipRightTan, tanHalf) : tanHalf;
          a1.clipLeftTan = a1.clipLeftTan !== undefined ? Math.min(a1.clipLeftTan, tanHalf) : tanHalf;
          setEdgeClip(a0.edge.id, a0.edge.from === node.id, 'right', tanHalf);
          setEdgeClip(a1.edge.id, a1.edge.from === node.id, 'left', tanHalf);

          const compactTrim = Math.min(maxHalfW + 1.2, Math.min(a0.edgeLen, a1.edgeLen) * 0.25);
          minTrims[i] = Math.max(minTrims[i], compactTrim);
          minTrims[nextIdx] = Math.max(minTrims[nextIdx], compactTrim);
        } else if (Math.abs(Math.sin(dTheta)) >= 0.18) {
          const hit = rayRayIntersect2D(
            node.x + r0x * a0.halfW,
            node.z + r0z * a0.halfW,
            a0.ux,
            a0.uz,
            node.x - r1x * a1.halfW,
            node.z - r1z * a1.halfW,
            a1.ux,
            a1.uz
          );
          if (hit) {
            const cap = maxHalfW * 3.0;
            const tReq = Math.min(cap, Math.max(0, hit.t) + filletR);
            const sReq = Math.min(cap, Math.max(0, hit.s) + filletR);
            minTrims[i] = Math.max(minTrims[i], tReq);
            minTrims[nextIdx] = Math.max(minTrims[nextIdx], sReq);
          }
        }
      }

      for (let i = 0; i < arms.length; i++) {
        const arm = arms[i];
        const trim = Math.min(arm.edgeLen * 0.42, minTrims[i]);
        arm.trim = trim;
        const et = edgeTrims.get(arm.edge.id)!;
        if (arm.edge.from === node.id) et.startTrim = trim;
        else et.endTrim = trim;
      }
    }
  }

  // Exact roundabout approach trims (now that acute-fork bisector clips are registered!)
  for (const rb of roundaboutInfos) {
    for (const nid of rb.nodeSet) {
      const rbNode = map.graph.getNode(nid);
      if (!rbNode) continue;
      const arms = nodeArms.get(nid) ?? [];
      for (const arm of arms) {
        const rx = -arm.uz;
        const rz = arm.ux;
        const maxSearch = Math.min(arm.edgeLen, rb.halfRing + 16.0);
        let chosenTrim = Math.min(arm.edgeLen, rb.halfRing + 1.0);
        for (let d = rb.halfRing + 0.5; d <= maxSearch + 0.01; d += 0.25) {
          const dClamped = Math.min(d, maxSearch);
          const cs = evalArmCrossSection(arm, nid, dClamped);
          const mx = rbNode.x + arm.ux * dClamped;
          const mz = rbNode.z + arm.uz * dClamped;
          const lx = mx - rx * (cs.leftW + cs.leftCurb);
          const lz = mz - rz * (cs.leftW + cs.leftCurb);
          const rpx = mx + rx * (cs.rightW + cs.rightCurb);
          const rpz = mz + rz * (cs.rightW + cs.rightCurb);
          const alx = mx - rx * cs.leftW;
          const alz = mz - rz * cs.leftW;
          const arx = mx + rx * cs.rightW;
          const arz = mz + rz * cs.rightW;

          const clearPt = (px: number, pz: number, margin: number): boolean => {
            const ang = Math.atan2(pz - rb.cz, px - rb.cx);
            const rOut = rb.sampleRadiusAtAngle(ang) + rb.halfRing;
            return Math.hypot(px - rb.cx, pz - rb.cz) >= rOut + margin;
          };

          if (
            clearPt(mx, mz, 0.55) &&
            clearPt(alx, alz, 0.55) &&
            clearPt(arx, arz, 0.55) &&
            clearPt(lx, lz, 0.15) &&
            clearPt(rpx, rpz, 0.15)
          ) {
            chosenTrim = dClamped;
            break;
          }
          chosenTrim = dClamped;
        }
        arm.trim = chosenTrim;
        const et = edgeTrims.get(arm.edge.id)!;
        if (arm.edge.from === nid) et.startTrim = chosenTrim;
        else et.endTrim = chosenTrim;
      }
    }
  }

  // Global Edge-Length Sync Pass: keep roundabout trims intact first, then scale startTrim+endTrim <= 0.90*len
  for (const e of edges) {
    if (e.isShortcut || e.isRoundabout) continue;
    const a = map.graph.getNode(e.from);
    const b = map.graph.getNode(e.to);
    if (!a || !b) continue;
    const len = Math.hypot(b.x - a.x, b.z - a.z);
    if (len < 0.5) continue;

    const et = edgeTrims.get(e.id)!;
    const fromIsRb = roundaboutNodeIds.has(e.from);
    const toIsRb = roundaboutNodeIds.has(e.to);
    const totalTrim = et.startTrim + et.endTrim;
    if (totalTrim > len * 0.9) {
      if (fromIsRb && !toIsRb) {
        et.startTrim = Math.min(et.startTrim, len);
        et.endTrim = Math.max(0, Math.min(et.endTrim, len - et.startTrim));
      } else if (toIsRb && !fromIsRb) {
        et.endTrim = Math.min(et.endTrim, len);
        et.startTrim = Math.max(0, Math.min(et.startTrim, len - et.endTrim));
      } else {
        const scale = (len * 0.9) / totalTrim;
        et.startTrim *= scale;
        et.endTrim *= scale;
      }
    }

    const fromArms = nodeArms.get(e.from);
    if (fromArms) {
      for (const arm of fromArms) {
        if (arm.edge.id === e.id) arm.trim = et.startTrim;
      }
    }
    const toArms = nodeArms.get(e.to);
    if (toArms) {
      for (const arm of toArms) {
        if (arm.edge.id === e.id) arm.trim = et.endTrim;
      }
    }
  }

  // --- 1. Main Vector Roads + Curved 2-Arm Bend Bridges (1 merged BufferGeometry = 1 draw call!) ---
  const positions: number[] = [];
  const roadData: number[] = [];
  const roadFlags: number[] = [];
  const roadStyle: number[] = [];
  const indices: number[] = [];

  for (const e of edges) {
    if (e.isShortcut || e.isRoundabout) continue;
    const a = map.graph.getNode(e.from)!;
    const b = map.graph.getNode(e.to)!;
    const dx = b.x - a.x;
    const dz = b.z - a.z;
    const len = Math.hypot(dx, dz);
    if (len < 0.5) continue;

    const dirX = dx / len;
    const dirZ = dz / len;
    const rx = -dirZ;
    const rz = dirX;

    const halfW = e.width * 0.5;
    const { left: leftCurbW, right: rightCurbW } = sidewalksOf(e);
    const maxCurbW = Math.max(leftCurbW, rightCurbW);
    const leftTotalHalf = halfW + leftCurbW;
    const rightTotalHalf = halfW + rightCurbW;
    const isAsymmetric = Math.abs(leftCurbW - rightCurbW) > 0.01;

    const et = edgeTrims.get(e.id)!;
    const startTrim = et.startTrim;
    const endTrim = et.endTrim;
    const trimmedLen = len - startTrim - endTrim;
    if (trimmedLen < 0.05) continue;

    const crossingWith = (ps: ParallelSeg): Array<[number, number]> => {
      const sin = dirX * ps.dirZ - dirZ * ps.dirX;
      if (Math.abs(sin) < 0.01) return [];
      const at = ((ps.ax - a.x) * ps.dirZ - (ps.az - a.z) * ps.dirX) / sin;
      const along = ((ps.ax - a.x) * dirZ - (ps.az - a.z) * dirX) / sin;
      if (at < 0 || at > len || along < 0 || along * along > ps.lenSq) return [];
      const reach = (ps.halfW + (halfW + maxCurbW) * Math.abs(dirX * ps.dirX + dirZ * ps.dirZ)) / Math.abs(sin);
      return [[at - reach, at + reach]];
    };

    // Find nearby parallel non-incident segments (e.g. dual carriageways, parallel bus bays)
    const nearbyParallel: ParallelSeg[] = [];
    // Where the road crosses another one without a junction (a bridge in reality): from and to, metres along it
    const crossings: Array<[number, number]> = [];
    // The same where the other one is a main road, whose surface has to be on top
    const beneath: Array<[number, number]> = [];
    if (isMikolow) {
      const eMinX = Math.min(a.x, b.x);
      const eMaxX = Math.max(a.x, b.x);
      const eMinZ = Math.min(a.z, b.z);
      const eMaxZ = Math.max(a.z, b.z);
      for (const ps of parallelSegs) {
        if (ps.id === e.id) continue;
        if (ps.from === e.from || ps.from === e.to || ps.to === e.from || ps.to === e.to) continue;
        if (eMaxX < ps.minX || eMinX > ps.maxX || eMaxZ < ps.minZ || eMinZ > ps.maxZ) continue;
        if (ps.isMain && !isTwoLaneCarriageway(e)) beneath.push(...crossingWith(ps));
        if (Math.abs(dirX * ps.dirX + dirZ * ps.dirZ) < 0.78) {
          if (maxCurbW > 0) crossings.push(...crossingWith(ps));
          continue;
        }
        nearbyParallel.push(ps);
      }
    }

    const clip = edgeClips.get(e.id);
    const hasClip = Boolean(clip) || nearbyParallel.length > 0 || crossings.length > 0 || beneath.length > 0;
    const lanesMode = getLanesMode(e);
    const startLight = a.hasTrafficLight ? 1 : 0;
    const endLight = b.hasTrafficLight ? 1 : 0;
    const styleCode = computeStyleCode(e, a.x, a.z, b.x, b.z, maxCurbW);
    const shaderStartTrim = !isMikolow ? (e.width > 14.0 ? 9.2 : 8.2) : startTrim;
    const shaderEndTrim = !isMikolow ? (e.width > 14.0 ? 9.2 : 8.2) : endTrim;

    if (!hasClip) {
      let isFlat = false;
      if (!isMikolow) {
        isFlat =
          Math.abs(a.x) <= 650 &&
          Math.abs(a.z) <= 650 &&
          Math.abs(b.x) <= 650 &&
          Math.abs(b.z) <= 650;
      } else {
        let minH = Infinity;
        let maxH = -Infinity;
        for (let k = 0; k <= 4; k++) {
          const t = (startTrim + trimmedLen * (k / 4)) / len;
          const cx = a.x + dx * t;
          const cz = a.z + dz * t;
          const hC = hm.sample(cx, cz);
          const hL = hm.sample(cx - rx * leftTotalHalf, cz - rz * leftTotalHalf);
          const hR = hm.sample(cx + rx * rightTotalHalf, cz + rz * rightTotalHalf);
          minH = Math.min(minH, hC, hL, hR);
          maxH = Math.max(maxH, hC, hL, hR);
        }
        isFlat = maxH - minH < 0.08;
      }

      let latOffsets: number[];
      if (!isAsymmetric) {
        const totalHalf = halfW + leftCurbW;
        latOffsets = isFlat
          ? [-totalHalf, totalHalf]
          : leftCurbW >= 2.0
            ? [-totalHalf, -halfW, 0, halfW, totalHalf]
            : [-totalHalf, 0, totalHalf];
      } else {
        latOffsets = [];
        if (leftCurbW > 0.01) latOffsets.push(-leftTotalHalf);
        latOffsets.push(-halfW);
        if (!isFlat) latOffsets.push(0);
        latOffsets.push(halfW);
        if (rightCurbW > 0.01) latOffsets.push(rightTotalHalf);
      }
      const cols = latOffsets.length;
      const stepLen = isMikolow ? 8.0 : 10.0;
      const steps = isFlat ? 1 : Math.max(2, Math.ceil(trimmedLen / stepLen));
      const baseVertex = positions.length / 3;

      for (let s = 0; s <= steps; s++) {
        const distStart = startTrim + trimmedLen * (s / steps);
        const distEnd = len - distStart;
        const t = distStart / len;
        const cx = a.x + dx * t;
        const cz = a.z + dz * t;

        for (let c = 0; c < cols; c++) {
          const lat = latOffsets[c];
          const vx = cx + rx * lat;
          const vz = cz + rz * lat;
          const vy = hm.sample(vx, vz) + visualLift;
          const vertCurbW = lat < -1e-4 ? leftCurbW : lat > 1e-4 ? rightCurbW : 0;

          positions.push(vx, vy, vz);
          roadData.push(lat, distStart, distEnd, e.width);
          roadFlags.push(lanesMode, startLight, endLight);
          roadStyle.push(vertCurbW, shaderStartTrim, shaderEndTrim, styleCode);
        }
      }

      for (let s = 0; s < steps; s++) {
        for (let c = 0; c < cols - 1; c++) {
          const i00 = baseVertex + s * cols + c;
          const i01 = baseVertex + s * cols + (c + 1);
          const i10 = baseVertex + (s + 1) * cols + c;
          const i11 = baseVertex + (s + 1) * cols + (c + 1);
          pushUpTri(indices, positions, i00, i01, i11);
          pushUpTri(indices, positions, i00, i11, i10);
        }
      }
    } else {
      // Bisector-clipped ribbon (acute Y-fork / roundabout splitter): fine slices + exact separation points
      const stepLen = 3.5;
      const baseSteps = Math.max(2, Math.ceil(trimmedLen / stepLen));
      const rawDists: number[] = [];
      for (let s = 0; s <= baseSteps; s++) {
        rawDists.push(startTrim + trimmedLen * (s / baseSteps));
      }
      const addSepDist = (d: number) => {
        if (d > startTrim + 0.15 && d < len - endTrim - 0.15) rawDists.push(d);
      };
      if (clip?.startLeftTan) {
        addSepDist(halfW / clip.startLeftTan);
        addSepDist((halfW + leftCurbW) / clip.startLeftTan);
      }
      if (clip?.startRightTan) {
        addSepDist(halfW / clip.startRightTan);
        addSepDist((halfW + rightCurbW) / clip.startRightTan);
      }
      if (clip?.endLeftTan) {
        addSepDist(len - halfW / clip.endLeftTan);
        addSepDist(len - (halfW + leftCurbW) / clip.endLeftTan);
      }
      if (clip?.endRightTan) {
        addSepDist(len - halfW / clip.endRightTan);
        addSepDist(len - (halfW + rightCurbW) / clip.endRightTan);
      }
      for (const [from, to] of [...crossings, ...beneath]) for (const d of [from - 0.07, from + 0.07, to - 0.07, to + 0.07]) addSepDist(d);
      rawDists.sort((u, v) => u - v);
      const sVals: number[] = [];
      for (const d of rawDists) {
        if (sVals.length === 0 || d - sVals[sVals.length - 1] > 0.12) {
          sVals.push(d);
        }
      }
      if (sVals[sVals.length - 1] < len - endTrim - 0.01) {
        sVals[sVals.length - 1] = len - endTrim;
      }

      const cols = 5;
      const baseVertex = positions.length / 3;
      for (let s = 0; s < sVals.length; s++) {
        const distStart = sVals[s];
        const distEnd = len - distStart;
        const t = distStart / len;
        const cx = a.x + dx * t;
        const cz = a.z + dz * t;
        const cs = evalClippedCrossSection(e.id, len, halfW, leftCurbW, rightCurbW, distStart);
        let leftAsph = cs.leftAsph;
        let rightAsph = cs.rightAsph;
        let leftCurb = cs.leftCurb;
        let rightCurb = cs.rightCurb;

        if (nearbyParallel.length > 0) {
          let maxL = leftAsph + leftCurb;
          let maxR = rightAsph + rightCurb;
          for (const ps of nearbyParallel) {
            const projT = ((cx - ps.ax) * ps.dx + (cz - ps.az) * ps.dz) / ps.lenSq;
            if (projT < -0.05 || projT > 1.05) continue;
            const ct = Math.max(0, Math.min(1, projT));
            const px = ps.ax + ps.dx * ct;
            const pz = ps.az + ps.dz * ct;
            const vx = px - cx;
            const vz = pz - cz;
            const d = Math.hypot(vx, vz);
            if (d < 0.2 || d > halfW + ps.halfW + 6.0) continue;
            const sideDot = vx * rx + vz * rz;
            const avail = d * (halfW / (halfW + ps.halfW)) - 0.04;
            if (sideDot < 0) {
              maxL = Math.min(maxL, avail);
            } else {
              maxR = Math.min(maxR, avail);
            }
          }
          if (maxL < leftAsph + leftCurb) {
            leftAsph = Math.max(0.05, Math.min(leftAsph, maxL));
            leftCurb = maxL < halfW + 0.5 ? 0 : Math.max(0, Math.min(leftCurb, maxL - leftAsph));
          }
          if (maxR < rightAsph + rightCurb) {
            rightAsph = Math.max(0.05, Math.min(rightAsph, maxR));
            rightCurb = maxR < halfW + 0.5 ? 0 : Math.max(0, Math.min(rightCurb, maxR - rightAsph));
          }
        }

        // No pavement across the other road
        if (crossings.some(([from, to]) => distStart > from && distStart < to)) leftCurb = rightCurb = 0;

        const lats = [
          -(leftAsph + leftCurb),
          -leftAsph,
          0,
          rightAsph,
          rightAsph + rightCurb,
        ];
        const curbWs = [leftCurb, leftCurb, 0, rightCurb, rightCurb];
        const lift = beneath.some(([from, to]) => distStart > from && distStart < to) ? visualLift - 0.012 : visualLift;

        for (let c = 0; c < cols; c++) {
          const lat = lats[c];
          const vx = cx + rx * lat;
          const vz = cz + rz * lat;
          const vy = hm.sample(vx, vz) + lift;
          positions.push(vx, vy, vz);
          roadData.push(lat, distStart, distEnd, e.width);
          roadFlags.push(lanesMode, startLight, endLight);
          roadStyle.push(curbWs[c], shaderStartTrim, shaderEndTrim, styleCode);
        }
      }

      for (let s = 0; s < sVals.length - 1; s++) {
        for (let c = 0; c < cols - 1; c++) {
          const i00 = baseVertex + s * cols + c;
          const i01 = baseVertex + s * cols + (c + 1);
          const i10 = baseVertex + (s + 1) * cols + c;
          const i11 = baseVertex + (s + 1) * cols + (c + 1);
          pushUpTri(indices, positions, i00, i01, i11);
          pushUpTri(indices, positions, i00, i11, i10);
        }
      }
    }
  }

  // --- 1b. Predefined Roundabout Asphalt Rings (added to roadMesh for unified vector markings!) ---
  const islandPos: number[] = [];
  const islandCol: number[] = [];
  const islandIdx: number[] = [];

  for (const rb of roundaboutInfos) {
    const { cx, cz, ringW, halfRing, avgR, sampleRadiusAtAngle, worn } = rb;
    const segs = 48;
    const baseV = positions.length / 3;
    const totalCirc = Math.PI * 2 * avgR;

    for (let s = 0; s <= segs; s++) {
      const u = s / segs;
      const ang = -Math.PI + u * Math.PI * 2;
      const cosA = Math.cos(ang);
      const sinA = Math.sin(ang);
      const rMid = sampleRadiusAtAngle(ang);
      const distAlong = u * totalCirc;

      for (const lat of [-halfRing, 0, halfRing]) {
        const r = Math.max(1.2, rMid + lat);
        const vx = cx + cosA * r;
        const vz = cz + sinA * r;
        const vy = hm.sample(vx, vz) + visualLift;
        positions.push(vx, vy, vz);
        roadData.push(lat, distAlong, totalCirc - distAlong, ringW);
        // -1.0 suppresses crossing white centerlines/edge lines on Polish roundabout rings, -2.0 also bleaches the asphalt
        roadFlags.push(worn ? -2.0 : isMikolow ? -1.0 : 1.0, 0, 0);
        roadStyle.push(0, 0, 0, isMikolow ? 1.0 : 0.0);
      }
    }

    for (let s = 0; s < segs; s++) {
      for (let c = 0; c < 2; c++) {
        const i00 = baseV + s * 3 + c;
        const i01 = baseV + s * 3 + (c + 1);
        const i10 = baseV + (s + 1) * 3 + c;
        const i11 = baseV + (s + 1) * 3 + (c + 1);
        pushUpTri(indices, positions, i00, i11, i01);
        pushUpTri(indices, positions, i00, i10, i11);
      }
    }

    if (worn || isRepaved(cx, cz)) continue;

    // Central island: outer granite curb + brick/cobble apron + lush green lawn center
    const islandCenterIdx = islandPos.length / 3;
    islandPos.push(cx, hm.sample(cx, cz) + visualLift + 0.09, cz);
    islandCol.push(0.28, 0.49, 0.23);

    const ringStartIdx = islandPos.length / 3;
    for (let s = 0; s < segs; s++) {
      const ang = -Math.PI + (s / segs) * Math.PI * 2;
      const cosA = Math.cos(ang);
      const sinA = Math.sin(ang);
      const rIn = Math.max(1.5, sampleRadiusAtAngle(ang) - halfRing);
      const rApron = Math.max(0.9, rIn - Math.min(1.5, rIn * 0.28));
      const rGrass = Math.max(0.5, rApron - 0.35);

      const gx = cx + cosA * rGrass;
      const gz = cz + sinA * rGrass;
      islandPos.push(gx, hm.sample(gx, gz) + visualLift + 0.08, gz);
      islandCol.push(0.32, 0.54, 0.26);

      const ax = cx + cosA * rApron;
      const az = cz + sinA * rApron;
      islandPos.push(ax, hm.sample(ax, az) + visualLift + 0.05, az);
      islandCol.push(0.52, 0.48, 0.44);

      const ox = cx + cosA * rIn;
      const oz = cz + sinA * rIn;
      islandPos.push(ox, hm.sample(ox, oz) + visualLift + 0.02, oz);
      islandCol.push(0.38, 0.39, 0.41);
    }

    for (let s = 0; s < segs; s++) {
      const next = (s + 1) % segs;
      const c0 = ringStartIdx + s * 3;
      const n0 = ringStartIdx + next * 3;
      islandIdx.push(islandCenterIdx, n0, c0);
      islandIdx.push(c0, n0, n0 + 1, c0, n0 + 1, c0 + 1);
      islandIdx.push(c0 + 1, n0 + 1, n0 + 2, c0 + 1, n0 + 2, c0 + 2);
    }
  }

  // --- 2. Non-Overlapping Intersection Elements (Bend Bridges, Asphalt Hubs, Outward Curb Fillets, Cul-de-sacs) ---
  const hubPos: number[] = [];
  /** From which junction point on the asphalt has which age */
  const hubAges: Array<[number, number]> = [];
  const hubIdx: number[] = [];
  const filletPos: number[] = [];
  const filletStyle: number[] = [];
  const filletIdx: number[] = [];

  /** Asphalt just below the roads, so that it only shows where they leave a gap */
  const pushAsphalt = (corners: Array<[number, number]>): void => {
    const base = hubPos.length / 3;
    for (const [x, z] of corners) hubPos.push(x, hm.sample(x, z) + visualLift - 0.012, z);
    pushUpTri(hubIdx, hubPos, base, base + 1, base + 2);
    pushUpTri(hubIdx, hubPos, base, base + 2, base + 3);
  };
  for (const { corners, age } of wideAsphalt.values()) {
    hubAges.push([hubPos.length / 3, age]);
    pushAsphalt(corners);
  }

  for (const node of map.graph.nodes.values()) {
    if (roundaboutNodeIds.has(node.id)) continue;
    const arms = nodeArms.get(node.id) ?? [];
    if (arms.length === 0) continue;
    // A junction looks like the street that passes through it, or like the one that ends there
    const ages = arms.map((arm) => ageOf(arm.edge)).sort((p, q) => q - p);
    hubAges.push([hubPos.length / 3, ages[Math.min(1, ages.length - 1)]]);

    if (arms.length === 1) {
      // Dead-End / Cul-de-sac Cap
      const arm = arms[0];
      const hw = arm.halfW;
      const maxCurb = Math.max(arm.leftCurbW, arm.rightCurbW);
      const segs = 10;
      const cIdx = hubPos.length / 3;
      hubPos.push(node.x, hm.sample(node.x, node.z) + visualLift, node.z);
      const startAng = arm.angle + Math.PI * 0.5;
      for (let k = 0; k <= segs; k++) {
        const ang = startAng + (k / segs) * Math.PI;
        const vx = node.x + Math.cos(ang) * hw;
        const vz = node.z + Math.sin(ang) * hw;
        hubPos.push(vx, hm.sample(vx, vz) + visualLift, vz);
      }
      for (let k = 0; k < segs; k++) {
        pushUpTri(hubIdx, hubPos, cIdx, cIdx + 1 + k, cIdx + 1 + k + 1);
      }

      if (maxCurb > 0.05) {
        const fBase = filletPos.length / 3;
        for (let k = 0; k <= segs; k++) {
          const u = k / segs;
          const ang = startAng + u * Math.PI;
          const cosA = Math.cos(ang);
          const sinA = Math.sin(ang);
          const curbAtK = arm.rightCurbW + (arm.leftCurbW - arm.rightCurbW) * u;
          const tw = hw + curbAtK;
          const ix = node.x + cosA * hw;
          const iz = node.z + sinA * hw;
          const ox = node.x + cosA * tw;
          const oz = node.z + sinA * tw;
          const arcDist = u * Math.PI * hw;
          filletPos.push(ix, hm.sample(ix, iz) + visualLift, iz);
          filletStyle.push(0, curbAtK, arcDist, arm.styleCode);
          filletPos.push(ox, hm.sample(ox, oz) + visualLift, oz);
          filletStyle.push(curbAtK, curbAtK, arcDist, arm.styleCode);
        }
        for (let k = 0; k < segs; k++) {
          const i0 = fBase + k * 2;
          const i1 = fBase + (k + 1) * 2;
          pushUpTri(filletIdx, filletPos, i0, i1, i1 + 1);
          pushUpTri(filletIdx, filletPos, i0, i1 + 1, i0 + 1);
        }
      }
    } else if (arms.length === 2) {
      // Smooth 2-Arm Bezier Bend Bridge directly in roadMesh (zero circular blob, zero overlap!)
      const a0 = arms[0];
      const a1 = arms[1];
      if (a0.trim <= 0.01 && a1.trim <= 0.01) continue;

      const p0x = node.x + a0.ux * a0.trim;
      const p0z = node.z + a0.uz * a0.trim;
      const p1x = node.x + a1.ux * a1.trim;
      const p1z = node.z + a1.uz * a1.trim;
      const segs = 6;
      const arcSteps: Array<{ cx: number; cz: number; rx: number; rz: number; u: number }> = [];

      for (let s = 0; s <= segs; s++) {
        const u = s / segs;
        const omt = 1 - u;
        const cx = omt * omt * p0x + 2 * omt * u * node.x + u * u * p1x;
        const cz = omt * omt * p0z + 2 * omt * u * node.z + u * u * p1z;
        let tx: number;
        let tz: number;
        if (s === 0) {
          tx = -a0.ux;
          tz = -a0.uz;
        } else if (s === segs) {
          tx = a1.ux;
          tz = a1.uz;
        } else {
          tx = 2 * omt * (node.x - p0x) + 2 * u * (p1x - node.x);
          tz = 2 * omt * (node.z - p0z) + 2 * u * (p1z - node.z);
        }
        const tLen = Math.hypot(tx, tz);
        if (tLen < 1e-4) {
          tx = p1x - p0x;
          tz = p1z - p0z;
        }
        const inv = 1 / Math.max(1e-4, Math.hypot(tx, tz));
        const ux = tx * inv;
        const uz = tz * inv;
        arcSteps.push({ cx, cz, rx: -uz, rz: ux, u });
      }

      const startHalfW = a0.halfW;
      const endHalfW = a1.halfW;
      const startLeftCurb = a0.rightCurbW;
      const endLeftCurb = a1.leftCurbW;
      const startRightCurb = a0.leftCurbW;
      const endRightCurb = a1.rightCurbW;
      const maxLeftCurb = Math.max(startLeftCurb, endLeftCurb);
      const maxRightCurb = Math.max(startRightCurb, endRightCurb);
      const maxCurb = Math.max(maxLeftCurb, maxRightCurb);
      const styleCode = Math.max(a0.styleCode, a1.styleCode);
      const lanes = Math.max(getLanesMode(a0.edge), getLanesMode(a1.edge));

      // 5 lateral columns [-leftTotal, -halfW, 0, +halfW, +rightTotal] so both asphalt & asymmetric curbs blend cleanly
      const cols = 5;
      const baseV = positions.length / 3;
      let distAcc = 0;

      for (let s = 0; s <= segs; s++) {
        const st = arcSteps[s];
        if (s > 0) {
          const prev = arcSteps[s - 1];
          distAcc += Math.hypot(st.cx - prev.cx, st.cz - prev.cz);
        }
        const u = st.u;
        const hw = startHalfW + (endHalfW - startHalfW) * u;
        const lc = startLeftCurb + (endLeftCurb - startLeftCurb) * u;
        const rc = startRightCurb + (endRightCurb - startRightCurb) * u;
        const lats = [-(hw + lc), -hw, 0, hw, hw + rc];

        for (let c = 0; c < cols; c++) {
          const lat = lats[c];
          const vx = st.cx + st.rx * lat;
          const vz = st.cz + st.rz * lat;
          const vy = hm.sample(vx, vz) + visualLift;
          const vertCurbW = lat < 0 ? lc : lat > 0 ? rc : maxCurb;
          positions.push(vx, vy, vz);
          // Large distStart/distEnd prevents crosswalk/trim artifacts inside the bend bridge
          roadData.push(lat, 50.0 + distAcc, 50.0 + distAcc, hw * 2);
          roadFlags.push(lanes, 0, 0);
          roadStyle.push(vertCurbW, 0, 0, styleCode);
        }
      }

      for (let s = 0; s < segs; s++) {
        for (let c = 0; c < cols - 1; c++) {
          const i00 = baseV + s * cols + c;
          const i01 = baseV + s * cols + (c + 1);
          const i10 = baseV + (s + 1) * cols + c;
          const i11 = baseV + (s + 1) * cols + (c + 1);
          pushUpTri(indices, positions, i00, i01, i11);
          pushUpTri(indices, positions, i00, i11, i10);
        }
      }
    } else {
      // 3+ Way Intersection Polygon with Outward C1-Smooth Bezier Curb Fillets
      const boundaryAsphalt: Array<[number, number]> = [];
      const isCrowded = isMikolow && arms.some((arm) => arm.edgeLen < CROWDED);
      const cornerSteps = 6;
      let arcLenAcc = 0;

      for (let i = 0; i < arms.length; i++) {
        const a0 = arms[i];
        const a1 = arms[(i + 1) % arms.length];

        const r0x = -a0.uz;
        const r0z = a0.ux;
        const r1x = -a1.uz;
        const r1z = a1.ux;

        const cs0 = evalArmCrossSection(a0, node.id, a0.trim);
        const cs1 = evalArmCrossSection(a1, node.id, a1.trim);

        // Arm i mouth: Left corner -> Right corner (using exact bisector-clipped widths)
        const p0Lx = node.x + a0.ux * a0.trim - r0x * cs0.leftW;
        const p0Lz = node.z + a0.uz * a0.trim - r0z * cs0.leftW;
        const p0Rx = node.x + a0.ux * a0.trim + r0x * cs0.rightW;
        const p0Rz = node.z + a0.uz * a0.trim + r0z * cs0.rightW;

        // Next arm mouth Left corner
        const p1Lx = node.x + a1.ux * a1.trim - r1x * cs1.leftW;
        const p1Lz = node.z + a1.uz * a1.trim - r1z * cs1.leftW;

        boundaryAsphalt.push([p0Lx, p0Lz]);
        boundaryAsphalt.push([p0Rx, p0Rz]);

        // Merged acute Y-fork corner: p0R and p1L meet on the bisector ray — straight join, zero curb inside!
        const isMergedAcute = cs0.rightClipped || cs1.leftClipped;
        if (isMergedAcute) continue;

        // Compute tangent-aligned quadratic Bezier control point from arm edge ray intersection
        const midCornerX = (p0Rx + p1Lx) * 0.5;
        const midCornerZ = (p0Rz + p1Lz) * 0.5;
        let ctrlX = midCornerX;
        let ctrlZ = midCornerZ;

        const hit = rayRayIntersect2D(p0Rx, p0Rz, -a0.ux, -a0.uz, p1Lx, p1Lz, -a1.ux, -a1.uz);
        if (hit && hit.t > 0.05 && hit.s > 0.05) {
          const maxCtrlDist = Math.hypot(p1Lx - p0Rx, p1Lz - p0Rz) * 1.1;
          if (hit.t <= maxCtrlDist && hit.s <= maxCtrlDist) {
            ctrlX = hit.x;
            ctrlZ = hit.z;
          }
        }

        const c0 = cs0.rightCurb;
        const c1 = cs1.leftCurb;
        const hasCurb = Math.max(c0, c1) > 0.05;
        const cornerStyleCode = Math.max(a0.styleCode, a1.styleCode);
        const fBase = filletPos.length / 3;
        let prevBx = p0Rx;
        let prevBz = p0Rz;

        for (let s = 0; s <= cornerSteps; s++) {
          const u = s / cornerSteps;
          const omt = 1 - u;
          const bx = omt * omt * p0Rx + 2 * omt * u * ctrlX + u * u * p1Lx;
          const bz = omt * omt * p0Rz + 2 * omt * u * ctrlZ + u * u * p1Lz;
          if (s > 0) {
            arcLenAcc += Math.hypot(bx - prevBx, bz - prevBz);
            prevBx = bx;
            prevBz = bz;
          }
          if (s > 0 && s < cornerSteps) {
            boundaryAsphalt.push([bx, bz]);
          }

          if (hasCurb) {
            let outX: number;
            let outZ: number;
            if (s === 0) {
              outX = r0x;
              outZ = r0z;
            } else if (s === cornerSteps) {
              outX = -r1x;
              outZ = -r1z;
            } else {
              const tx = 2 * omt * (ctrlX - p0Rx) + 2 * u * (p1Lx - ctrlX);
              const tz = 2 * omt * (ctrlZ - p0Rz) + 2 * u * (p1Lz - ctrlZ);
              const tLen = Math.max(0.001, Math.hypot(tx, tz));
              // Clockwise sweep around node -> outward normal is (+tz, -tx)
              outX = tz / tLen;
              outZ = -tx / tLen;
              if (outX * (bx - node.x) + outZ * (bz - node.z) < 0) {
                outX = -outX;
                outZ = -outZ;
              }
            }

            const curbAtU = c0 + (c1 - c0) * u;
            const ox = bx + outX * curbAtU;
            const oz = bz + outZ * curbAtU;
            filletPos.push(bx, hm.sample(bx, bz) + visualLift, bz);
            filletStyle.push(0, curbAtU, arcLenAcc, cornerStyleCode);
            filletPos.push(ox, hm.sample(ox, oz) + visualLift, oz);
            filletStyle.push(curbAtU, curbAtU, arcLenAcc, cornerStyleCode);
          }
        }

        if (hasCurb) {
          for (let s = 0; s < cornerSteps; s++) {
            const i0 = fBase + s * 2;
            const i1 = fBase + (s + 1) * 2;
            if (isCrowded) {
              const at = [i0, i0 + 1, i1, i1 + 1];
              const corners = at.map((i): [number, number] => [filletPos[i * 3], filletPos[i * 3 + 2]]);
              const mx = corners.reduce((sum, corner) => sum + corner[0], 0) / 4;
              const mz = corners.reduce((sum, corner) => sum + corner[1], 0) / 4;
              if (onAsphalt(mx, mz, 0.25)) {
                pushAsphalt([corners[0], corners[2], corners[3], corners[1]]);
                continue;
              }
            }
            pushUpTri(filletIdx, filletPos, i0, i1, i1 + 1);
            pushUpTri(filletIdx, filletPos, i0, i1 + 1, i0 + 1);
          }
        }
      }

      // Deduplicate near-identical consecutive boundary points and triangulate with earcut (no folding!)
      const contourPts: Array<[number, number]> = [];
      for (const pt of boundaryAsphalt) {
        const prev = contourPts[contourPts.length - 1];
        if (!prev || Math.hypot(pt[0] - prev[0], pt[1] - prev[1]) > 0.02) {
          contourPts.push(pt);
        }
      }
      if (contourPts.length >= 3) {
        const first = contourPts[0];
        const last = contourPts[contourPts.length - 1];
        if (Math.hypot(first[0] - last[0], first[1] - last[1]) <= 0.02) {
          contourPts.pop();
        }
      }

      if (contourPts.length >= 3) {
        const contourVec = contourPts.map(([px, pz]) => new THREE.Vector2(px, pz));
        const faces = THREE.ShapeUtils.triangulateShape(contourVec, []);
        const baseHub = hubPos.length / 3;
        for (const [bx, bz] of contourPts) {
          hubPos.push(bx, hm.sample(bx, bz) + visualLift, bz);
        }
        if (faces.length > 0) {
          for (const [aIdx, bIdx, cIdx] of faces) {
            pushUpTri(hubIdx, hubPos, baseHub + aIdx, baseHub + bIdx, baseHub + cIdx);
          }
        } else {
          // Safe fallback if ShapeUtils returns empty
          const cIdx = hubPos.length / 3;
          hubPos.push(node.x, hm.sample(node.x, node.z) + visualLift, node.z);
          for (let k = 0; k < contourPts.length; k++) {
            const next = (k + 1) % contourPts.length;
            pushUpTri(hubIdx, hubPos, cIdx, baseHub + next, baseHub + k);
          }
        }
      }
    }
  }

  // --- 2b. Flared Roundabout Entrance Aprons & Outer Perimeter Sidewalk Collars ---
  const rayToOuterRingAngle = (
    rb: RoundaboutInfo,
    px: number,
    pz: number,
    dx: number,
    dz: number
  ): number => {
    let angGuess = Math.atan2(pz - rb.cz, px - rb.cx);
    for (let iter = 0; iter < 2; iter++) {
      const rOut = rb.sampleRadiusAtAngle(angGuess) + rb.halfRing;
      const ox = px - rb.cx;
      const oz = pz - rb.cz;
      const b = 2 * (ox * dx + oz * dz);
      const c = ox * ox + oz * oz - rOut * rOut;
      const disc = b * b - 4 * c;
      if (disc >= 0) {
        const t = (-b - Math.sqrt(disc)) * 0.5;
        if (t > 0 && t < 35) {
          angGuess = Math.atan2(oz + dz * t, ox + dx * t);
        }
      }
    }
    return angGuess;
  };

  const unwrapNear = (ang: number, ref: number): number => {
    let a = ang;
    while (a - ref > Math.PI) a -= Math.PI * 2;
    while (a - ref < -Math.PI) a += Math.PI * 2;
    return a;
  };

  for (const rb of roundaboutInfos) {
    hubAges.push([hubPos.length / 3, rb.worn ? 1 : 0]);
    interface RbApproach {
      nid: string;
      otherId: string;
      arm: NodeArm;
      pLx: number;
      pLz: number;
      pRx: number;
      pRz: number;
      midAng: number;
      leftCurb: number;
      rightCurb: number;
      leftClipped: boolean;
      rightClipped: boolean;
      angL: number;
      angR: number;
    }

    const aps: RbApproach[] = [];
    for (const nid of rb.nodeSet) {
      const rbNode = map.graph.getNode(nid);
      if (!rbNode) continue;
      const arms = nodeArms.get(nid) ?? [];
      for (const arm of arms) {
        const rx = -arm.uz;
        const rz = arm.ux;
        const cs = evalArmCrossSection(arm, nid, arm.trim);
        const mx = rbNode.x + arm.ux * arm.trim;
        const mz = rbNode.z + arm.uz * arm.trim;
        const pLx = mx - rx * cs.leftW;
        const pLz = mz - rz * cs.leftW;
        const pRx = mx + rx * cs.rightW;
        const pRz = mz + rz * cs.rightW;
        const midAng = Math.atan2(mz - rb.cz, mx - rb.cx);

        let rawAngL = unwrapNear(rayToOuterRingAngle(rb, pLx, pLz, -arm.ux, -arm.uz), midAng);
        let rawAngR = unwrapNear(rayToOuterRingAngle(rb, pRx, pRz, -arm.ux, -arm.uz), midAng);
        if (rawAngL > rawAngR) {
          const avg = (rawAngL + rawAngR) * 0.5;
          rawAngL = avg - 0.02;
          rawAngR = avg + 0.02;
        }
        const flareL = cs.leftClipped ? 0 : 0.1;
        const flareR = cs.rightClipped ? 0 : 0.1;
        const otherId = arm.edge.from === nid ? arm.edge.to : arm.edge.from;

        aps.push({
          nid,
          otherId,
          arm,
          pLx,
          pLz,
          pRx,
          pRz,
          midAng,
          leftCurb: cs.leftCurb,
          rightCurb: cs.rightCurb,
          leftClipped: cs.leftClipped,
          rightClipped: cs.rightClipped,
          angL: rawAngL - flareL,
          angR: rawAngR + flareR,
        });
      }
    }

    if (aps.length === 0) continue;
    aps.sort((a, b) => a.midAng - b.midAng);

    // Clamp adjacent approach angular extents so aprons never overlap on the ring,
    // and weld merged splitter-island pairs seamlessly along their shared bisector.
    for (let k = 0; k < aps.length; k++) {
      const cur = aps[k];
      const next = aps[(k + 1) % aps.length];
      const wrap = k + 1 === aps.length ? Math.PI * 2 : 0;
      const nextAngL = next.angL + wrap;
      const gap = nextAngL - cur.angR;
      const sameSplitter = cur.otherId === next.otherId && (cur.rightClipped || next.leftClipped);
      if (gap < 0.005 || (sameSplitter && gap < 0.22)) {
        const mid = cur.angR + gap * 0.5;
        cur.angR = mid;
        next.angL = mid - wrap;
      }
    }

    const flareSteps = 5;
    for (const ap of aps) {
      if (ap.angR <= ap.angL + 0.002) continue;
      const rOutL = rb.sampleRadiusAtAngle(ap.angL) + rb.halfRing;
      const rOutR = rb.sampleRadiusAtAngle(ap.angR) + rb.halfRing;
      const qLx = rb.cx + Math.cos(ap.angL) * rOutL;
      const qLz = rb.cz + Math.sin(ap.angL) * rOutL;
      const qRx = rb.cx + Math.cos(ap.angR) * rOutR;
      const qRz = rb.cz + Math.sin(ap.angR) * rOutR;

      const buildFlareCtrl = (
        px: number,
        pz: number,
        qx: number,
        qz: number,
        tanX: number,
        tanZ: number,
        isClipped: boolean
      ): [number, number] => {
        const mx = (px + qx) * 0.5;
        const mz = (pz + qz) * 0.5;
        if (isClipped) return [mx, mz];
        const hit = rayRayIntersect2D(px, pz, -ap.arm.ux, -ap.arm.uz, qx, qz, tanX, tanZ);
        const span = Math.hypot(qx - px, qz - pz);
        if (hit && hit.t > 0.05 && hit.t < span * 0.92 && Math.abs(hit.s) < span * 0.92) {
          return [hit.x, hit.z];
        }
        return [mx, mz];
      };

      const [ctrlRx, ctrlRz] = buildFlareCtrl(
        ap.pRx,
        ap.pRz,
        qRx,
        qRz,
        Math.sin(ap.angR),
        -Math.cos(ap.angR),
        ap.rightClipped
      );
      const [ctrlLx, ctrlLz] = buildFlareCtrl(
        ap.pLx,
        ap.pLz,
        qLx,
        qLz,
        -Math.sin(ap.angL),
        Math.cos(ap.angL),
        ap.leftClipped
      );

      const rightPts: Array<[number, number]> = [];
      for (let s = 0; s <= flareSteps; s++) {
        const u = s / flareSteps;
        const omt = 1 - u;
        rightPts.push([
          omt * omt * ap.pRx + 2 * omt * u * ctrlRx + u * u * qRx,
          omt * omt * ap.pRz + 2 * omt * u * ctrlRz + u * u * qRz,
        ]);
      }

      const leftPts: Array<[number, number]> = [];
      for (let s = 0; s <= flareSteps; s++) {
        const u = s / flareSteps;
        const omt = 1 - u;
        leftPts.push([
          omt * omt * ap.pLx + 2 * omt * u * ctrlLx + u * u * qLx,
          omt * omt * ap.pLz + 2 * omt * u * ctrlLz + u * u * qLz,
        ]);
      }

      const arcSteps = Math.max(2, Math.ceil((ap.angR - ap.angL) / ((Math.PI * 2) / 48)));
      const contourRaw: Array<[number, number]> = [
        [ap.pLx, ap.pLz],
        ...rightPts,
      ];
      for (let s = 1; s < arcSteps; s++) {
        const ang = ap.angR - (s / arcSteps) * (ap.angR - ap.angL);
        const rOut = rb.sampleRadiusAtAngle(ang) + rb.halfRing;
        contourRaw.push([rb.cx + Math.cos(ang) * rOut, rb.cz + Math.sin(ang) * rOut]);
      }
      for (let s = flareSteps; s >= 1; s--) {
        contourRaw.push(leftPts[s]);
      }

      const contourPts: Array<[number, number]> = [];
      for (const pt of contourRaw) {
        const prev = contourPts[contourPts.length - 1];
        if (!prev || Math.hypot(pt[0] - prev[0], pt[1] - prev[1]) > 0.02) {
          contourPts.push(pt);
        }
      }
      if (contourPts.length >= 3) {
        const first = contourPts[0];
        const last = contourPts[contourPts.length - 1];
        if (Math.hypot(first[0] - last[0], first[1] - last[1]) <= 0.02) {
          contourPts.pop();
        }
      }

      if (contourPts.length >= 3) {
        const contourVec = contourPts.map(([px, pz]) => new THREE.Vector2(px, pz));
        const faces = THREE.ShapeUtils.triangulateShape(contourVec, []);
        const baseHub = hubPos.length / 3;
        for (const [bx, bz] of contourPts) {
          hubPos.push(bx, hm.sample(bx, bz) + visualLift, bz);
        }
        for (const [aIdx, bIdx, cIdx] of faces) {
          pushUpTri(hubIdx, hubPos, baseHub + aIdx, baseHub + bIdx, baseHub + cIdx);
        }
      }

      // Emit smooth outward curb fillets along unclipped approach flare curves
      const emitFlareCurb = (
        pts: Array<[number, number]>,
        curbW: number,
        startOutX: number,
        startOutZ: number,
        endAng: number,
        flipTanSign: number
      ) => {
        if (curbW <= 0.05 || pts.length < 2) return;
        const fBase = filletPos.length / 3;
        let arcAcc = 0;
        for (let s = 0; s < pts.length; s++) {
          const [bx, bz] = pts[s];
          if (s > 0) {
            arcAcc += Math.hypot(bx - pts[s - 1][0], bz - pts[s - 1][1]);
          }
          let outX: number;
          let outZ: number;
          if (s === 0) {
            outX = startOutX;
            outZ = startOutZ;
          } else if (s === pts.length - 1) {
            outX = Math.cos(endAng);
            outZ = Math.sin(endAng);
          } else {
            const tx = pts[s + 1][0] - pts[s - 1][0];
            const tz = pts[s + 1][1] - pts[s - 1][1];
            const tLen = Math.max(0.001, Math.hypot(tx, tz));
            outX = (flipTanSign * tz) / tLen;
            outZ = (-flipTanSign * tx) / tLen;
            if (outX * (bx - rb.cx) + outZ * (bz - rb.cz) < 0) {
              outX = -outX;
              outZ = -outZ;
            }
          }
          const ox = bx + outX * curbW;
          const oz = bz + outZ * curbW;
          filletPos.push(bx, hm.sample(bx, bz) + visualLift, bz);
          filletStyle.push(0, curbW, arcAcc, ap.arm.styleCode);
          filletPos.push(ox, hm.sample(ox, oz) + visualLift, oz);
          filletStyle.push(curbW, curbW, arcAcc, ap.arm.styleCode);
        }
        for (let s = 0; s < pts.length - 1; s++) {
          const i0 = fBase + s * 2;
          const i1 = fBase + (s + 1) * 2;
          pushUpTri(filletIdx, filletPos, i0, i1, i1 + 1);
          pushUpTri(filletIdx, filletPos, i0, i1 + 1, i0 + 1);
        }
      };

      const rx = -ap.arm.uz;
      const rz = ap.arm.ux;
      if (!ap.rightClipped && ap.rightCurb > 0.05) {
        emitFlareCurb(rightPts, ap.rightCurb, rx, rz, ap.angR, -1);
      }
      if (!ap.leftClipped && ap.leftCurb > 0.05) {
        emitFlareCurb(leftPts, ap.leftCurb, -rx, -rz, ap.angL, 1);
      }
    }

    // Emit continuous outer sidewalk collar along unoccupied arcs between roundabout aprons
    for (let k = 0; k < aps.length; k++) {
      const cur = aps[k];
      const next = aps[(k + 1) % aps.length];
      const wrap = k + 1 === aps.length ? Math.PI * 2 : 0;
      const a0 = cur.angR;
      const a1 = next.angL + wrap;
      const gap = a1 - a0;
      const c0 = cur.rightClipped ? 0 : cur.rightCurb;
      const c1 = next.leftClipped ? 0 : next.leftCurb;
      if (gap < 0.03 || Math.max(c0, c1) <= 0.05) continue;

      const arcSteps = Math.max(2, Math.ceil(gap / ((Math.PI * 2) / 48)));
      const fBase = filletPos.length / 3;
      const styleC = Math.max(cur.arm.styleCode, next.arm.styleCode);
      let arcAcc = 0;
      let prevX = 0;
      let prevZ = 0;

      for (let s = 0; s <= arcSteps; s++) {
        const u = s / arcSteps;
        const ang = a0 + u * gap;
        const cosA = Math.cos(ang);
        const sinA = Math.sin(ang);
        const rOut = rb.sampleRadiusAtAngle(ang) + rb.halfRing;
        const curbAtU = c0 + (c1 - c0) * u;
        const ix = rb.cx + cosA * rOut;
        const iz = rb.cz + sinA * rOut;
        const ox = rb.cx + cosA * (rOut + curbAtU);
        const oz = rb.cz + sinA * (rOut + curbAtU);
        if (s > 0) arcAcc += Math.hypot(ix - prevX, iz - prevZ);
        prevX = ix;
        prevZ = iz;
        filletPos.push(ix, hm.sample(ix, iz) + visualLift, iz);
        filletStyle.push(0, curbAtU, arcAcc, styleC);
        filletPos.push(ox, hm.sample(ox, oz) + visualLift, oz);
        filletStyle.push(curbAtU, curbAtU, arcAcc, styleC);
      }

      for (let s = 0; s < arcSteps; s++) {
        const i0 = fBase + s * 2;
        const i1 = fBase + (s + 1) * 2;
        pushUpTri(filletIdx, filletPos, i0, i1, i1 + 1);
        pushUpTri(filletIdx, filletPos, i0, i1 + 1, i0 + 1);
      }
    }
  }

  const roadGeo = new THREE.BufferGeometry();
  roadGeo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  roadGeo.setAttribute('aRoadData', new THREE.Float32BufferAttribute(roadData, 4));
  roadGeo.setAttribute('aRoadFlags', new THREE.Float32BufferAttribute(roadFlags, 3));
  roadGeo.setAttribute('aRoadStyle', new THREE.Float32BufferAttribute(roadStyle, 4));
  roadGeo.setIndex(withoutRepaved(indices, positions));
  roadGeo.computeVertexNormals();

  const roadMesh = new THREE.Mesh(roadGeo, createVectorRoadMaterial());
  roadMesh.name = 'vectorRoads';
  roadMesh.receiveShadow = true;
  group.add(markPaved(roadMesh));

  if (islandPos.length > 0) {
    const islandGeo = new THREE.BufferGeometry();
    islandGeo.setAttribute('position', new THREE.Float32BufferAttribute(islandPos, 3));
    islandGeo.setAttribute('color', new THREE.Float32BufferAttribute(islandCol, 3));
    islandGeo.setIndex(islandIdx);
    islandGeo.computeVertexNormals();
    const islandMat = new THREE.MeshLambertMaterial({
      vertexColors: true,
      polygonOffset: true,
      polygonOffsetFactor: -3,
      polygonOffsetUnits: -3,
    });
    const islandMesh = new THREE.Mesh(islandGeo, islandMat);
    islandMesh.name = 'roundaboutIslands';
    islandMesh.receiveShadow = true;
    group.add(islandMesh);
  }

  if (hubPos.length > 0) {
    const hubGeo = new THREE.BufferGeometry();
    hubGeo.setAttribute('position', new THREE.Float32BufferAttribute(hubPos, 3));
    const ages = new Float32Array(hubPos.length / 3);
    hubAges.forEach(([from, age], k) => ages.fill(age, from, hubAges[k + 1]?.[0]));
    hubGeo.setAttribute('aAge', new THREE.BufferAttribute(ages, 1));
    hubGeo.setIndex(hubIdx);
    hubGeo.computeVertexNormals();
    const hubMesh = new THREE.Mesh(hubGeo, createIntersectionAsphaltMaterial());
    hubMesh.name = 'intersectionHubs';
    hubMesh.receiveShadow = true;
    group.add(markPaved(hubMesh));
  }

  if (filletPos.length > 0) {
    const filletGeo = new THREE.BufferGeometry();
    filletGeo.setAttribute('position', new THREE.Float32BufferAttribute(filletPos, 3));
    filletGeo.setAttribute('aFilletStyle', new THREE.Float32BufferAttribute(filletStyle, 4));
    filletGeo.setIndex(withoutRepaved(filletIdx, filletPos));
    filletGeo.computeVertexNormals();
    const filletMesh = new THREE.Mesh(filletGeo, createSidewalkFilletMaterial());
    filletMesh.name = 'intersectionFillets';
    filletMesh.receiveShadow = true;
    group.add(markPaved(filletMesh));
  }

  // --- 3. Conforming Gravel Shortcut Paths (1 draw call!) ---
  const pathPos: number[] = [];
  const pathLat: number[] = [];
  const pathIdx: number[] = [];

  for (const e of edges) {
    if (!e.isShortcut) continue;
    const a = map.graph.getNode(e.from)!;
    const b = map.graph.getNode(e.to)!;
    const dx = b.x - a.x;
    const dz = b.z - a.z;
    const len = Math.hypot(dx, dz);
    if (len < 0.5) continue;

    const rx = -dz / len;
    const rz = dx / len;
    const halfW = e.width * 0.5;
    const steps = Math.max(2, Math.ceil(len / 6.0));
    const baseV = pathPos.length / 3;

    for (let s = 0; s <= steps; s++) {
      const t = s / steps;
      const cx = a.x + dx * t;
      const cz = a.z + dz * t;
      for (const lat of [-halfW, 0, halfW]) {
        const vx = cx + rx * lat;
        const vz = cz + rz * lat;
        pathPos.push(vx, hm.sample(vx, vz) + visualLift - 0.012, vz);
        pathLat.push(lat, halfW);
      }
    }
    for (let s = 0; s < steps; s++) {
      for (let c = 0; c < 2; c++) {
        const i00 = baseV + s * 3 + c;
        const i01 = baseV + s * 3 + (c + 1);
        const i10 = baseV + (s + 1) * 3 + c;
        const i11 = baseV + (s + 1) * 3 + (c + 1);
        pathIdx.push(i00, i01, i11, i00, i11, i10);
      }
    }
  }

  if (pathPos.length > 0) {
    const pathGeo = new THREE.BufferGeometry();
    pathGeo.setAttribute('position', new THREE.Float32BufferAttribute(pathPos, 3));
    pathGeo.setAttribute('aPathLat', new THREE.Float32BufferAttribute(pathLat, 2));
    pathGeo.setIndex(pathIdx);
    pathGeo.computeVertexNormals();
    const pathMesh = new THREE.Mesh(pathGeo, createShortcutPathMaterial());
    pathMesh.name = 'shortcutPaths';
    pathMesh.receiveShadow = true;
    group.add(markPaved(pathMesh));
  }

  // --- 4. Conforming Railway Ballast + Twin Steel Rail Strips (1 merged draw call, purely visual!) ---
  if (map.railLines && map.railLines.length > 0) {
    const railPos: number[] = [];
    const railUV: number[] = [];
    const railIdx: number[] = [];
    const halfBallast = 2.6;
    const railLift = visualLift - 0.01;
    /** The ground, or the embankment or bridge where the line lies on one: that of the nearest raised stretch */
    const railbed = (x: number, z: number): number => {
      let nearest = 5;
      let y = -Infinity;
      for (const stretch of map.raisedRails ?? []) {
        for (let i = 1; i < stretch.length; i++) {
          const [ax, ay, az] = stretch[i - 1];
          const [bx, by, bz] = stretch[i];
          const along = ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2);
          const t = Math.min(1, Math.max(0, along));
          const away = Math.hypot(ax + (bx - ax) * t - x, az + (bz - az) * t - z);
          if (away < nearest) {
            nearest = away;
            y = ay + (by - ay) * t;
          }
        }
      }
      return Math.max(hm.sample(x, z), y);
    };

    for (const line of map.railLines) {
      const pts = line.points;
      if (pts.length < 2) continue;
      let distAcc = 0;

      for (let p = 0; p < pts.length - 1; p++) {
        const [x0, z0] = pts[p];
        const [x1, z1] = pts[p + 1];
        const dx = x1 - x0;
        const dz = z1 - z0;
        const len = Math.hypot(dx, dz);
        if (len < 0.5) continue;

        const rx = -dz / len;
        const rz = dx / len;
        const steps = Math.max(2, Math.ceil(len / 7.5));

        for (let s = 0; s < steps; s++) {
          const t0 = s / steps;
          const t1 = (s + 1) / steps;
          const baseV = railPos.length / 3;
          for (const t of [t0, t1]) {
            const cx = x0 + dx * t;
            const cz = z0 + dz * t;
            const distAlong = distAcc + t * len;
            for (const lat of [-halfBallast, 0, halfBallast]) {
              const vx = cx + rx * lat;
              const vz = cz + rz * lat;
              railPos.push(vx, railbed(vx, vz) + railLift, vz);
              railUV.push(lat, distAlong);
            }
          }
          for (let c = 0; c < 2; c++) {
            const i00 = baseV + c;
            const i01 = baseV + (c + 1);
            const i10 = baseV + 3 + c;
            const i11 = baseV + 3 + (c + 1);
            railIdx.push(i00, i01, i11, i00, i11, i10);
          }
        }

        distAcc += len;
      }
    }

    if (railPos.length > 0) {
      const railGeo = new THREE.BufferGeometry();
      railGeo.setAttribute('position', new THREE.Float32BufferAttribute(railPos, 3));
      railGeo.setAttribute('aRailUV', new THREE.Float32BufferAttribute(railUV, 2));
      railGeo.setIndex(railIdx);
      railGeo.computeVertexNormals();
      const railMesh = new THREE.Mesh(railGeo, createRailLineMaterial());
      railMesh.name = 'railLines';
      railMesh.receiveShadow = true;
      group.add(railMesh);
    }
  }

  return group;
}
