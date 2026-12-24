import * as THREE from 'three';
import layers from '../../assets/mikolow/streetLayers.json';
import { CUTOUT_SAMPLE, FRAGMENT_HEAD, NORMAL_TWO_SIDED, PLAIN_SHADOWS, WIRE_VEIL, patched } from '../town/townMaterials';
import type { StreetAssets } from './streetAssets';

export interface StreetMaterials {
  /** Houses, paving, tree crowns: everything without holes. */
  solid: THREE.Material;
  /** Markings that lie on top of the road. */
  paint: THREE.Material;
  /** Fences and leaves. */
  cutout: THREE.Material;
}

const UV_STEPS = 256;
/**
 * Lifts the game's light to that of a sunny day in a photograph. Walls get less of it from the sun and more from the
 * sky, without the green cast of the lawns, so that the side of a street that lies in the shade keeps its colours.
 * Paving and lawns are lifted evenly, like the ground around them.
 */
const SUNLIT = /* glsl */ `
  float wall = 1.0 - abs( dot( normal, viewMatrix[ 1 ].xyz ) );
  outgoingLight = reflectedLight.directDiffuse * ( 1.3 - 0.35 * wall ) + reflectedLight.indirectDiffuse * mix( vec3( 1.3 ), vec3( 3.0, 2.55, 2.65 ), wall );
`;

/**
 * Car paint and car windows mirror a bright horizon below a blue sky and the dark ground, the more the flatter one looks
 * at them, and the sun. The sky is worked out here, because a picture of it would cost a look-up for every wall.
 */
const MIRRORED_SKY = /* glsl */ `
  if ( vGain > 2.5 ) {
    vec3 toEye = normalize( vViewPosition );
    float facing = max( dot( normal, toEye ), 0.0 );
    vec3 mirrored = 2.0 * facing * normal - toEye;
    float up = dot( mirrored, viewMatrix[ 1 ].xyz );
    vec3 around = mix( vec3( 0.07, 0.075, 0.07 ), vec3( 0.18, 0.21, 0.18 ), smoothstep( - 0.3, 0.02, up ) );
    around = mix( around, vec3( 0.32, 0.63, 0.95 ), smoothstep( 0.06, 0.18, up ) );
    around = mix( around, vec3( 0.07, 0.29, 0.78 ), smoothstep( 0.18, 0.65, up ) );
    float grazing = pow( 1.0 - facing, 4.0 );
    // A window in a wall is a better mirror than the sloping one of a car, through which one sees the dark inside.
    float upright = 1.0 - smoothstep( 0.05, 0.45, dot( normal, viewMatrix[ 1 ].xyz ) );
    outgoingLight = mix( outgoingLight, around, vGain > 3.5 ? 0.14 + 0.28 * upright + 0.5 * grazing : 0.06 + 0.35 * grazing );
    float sunlit = clamp( reflectedLight.directDiffuse.g / max( diffuseColor.g, 0.001 ), 0.0, 1.0 );
    outgoingLight += 0.9 * sunlit * pow( max( dot( mirrored, directionalLights[ 0 ].direction ), 0.0 ), 160.0 );
  }
`;

const VERTEX_HEAD = /* glsl */ `
varying vec2 vTile;
varying float vLayer;
varying float vGain;
`;
/**
 * The fourth colour byte is the number of the picture. Repeating pictures average to half brightness, so they are drawn
 * with a gain of 2. Shiny things show the plain first picture, and their gain says which kind they are: 3 for paint, 4 for glass.
 */
const VERTEX_COLOUR = /* glsl */ `
  vColor = vec4( color.rgb * color.rgb, 1.0 );
  vTile = uv / ${UV_STEPS.toFixed(1)};
  vLayer = floor( color.a * 255.0 + 0.5 );
  vGain = vLayer < ${layers.firstShown.toFixed(1)} ? 2.0 : 1.0;
  if ( vLayer > ${(layers.glossy - 0.5).toFixed(1)} ) {
    vGain = vLayer - ${(layers.glossy - 3).toFixed(1)};
    vLayer = 0.0;
  }
`;
/** Seen edge on, the picture of a twig is only a spike. The other twigs of the crown fill the gap. */
const TWIGS_EDGE_ON = /* glsl */ `
  vec3 twig = normalize( cross( dFdx( vViewPosition ), dFdy( vViewPosition ) ) );
  if ( vLayer > ${(layers.twigs - 0.5).toFixed(1)} ) leaf.a *= smoothstep( 0.08, 0.38, abs( dot( twig, normalize( vViewPosition ) ) ) );
`;
/** Windows and signs lie only centimetres in front of their wall. This keeps them in front at any distance. */
const VERTEX_SHOWN_FIRST = /* glsl */ `
  #include <project_vertex>
  if ( vGain < 1.5 ) gl_Position.z -= 0.00025;
`;

/**
 * Shadow edges blurred between the four nearest texels instead of nine. Paving and walls fill most of the picture,
 * and on a laptop's graphics chip the wide blur alone costs a millisecond per frame.
 */
const FOUR_TAP_SHADOWS = `${PLAIN_SHADOWS}\n${THREE.ShaderChunk.shadowmap_pars_fragment.replace(
  'shadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );',
  /* glsl */ `
    vec2 texel = 1.0 / shadowMapSize;
    vec2 grid = shadowCoord.xy * shadowMapSize - 0.5;
    vec2 near = ( floor( grid ) + 0.5 ) * texel;
    vec2 part = fract( grid );
    shadow = mix(
      mix( texture2DCompare( shadowMap, near, shadowCoord.z ), texture2DCompare( shadowMap, near + vec2( texel.x, 0.0 ), shadowCoord.z ), part.x ),
      mix( texture2DCompare( shadowMap, near + vec2( 0.0, texel.y ), shadowCoord.z ), texture2DCompare( shadowMap, near + texel, shadowCoord.z ), part.x ),
      part.y
    );`
)}`;

export function createStreetMaterials(assets: StreetAssets): StreetMaterials {
  const textured = (material: THREE.MeshLambertMaterial) =>
    patched(material, 'street-solid', (shader) => {
      shader.uniforms.layers = { value: assets.surfaces };
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${VERTEX_HEAD}`)
        .replace('#include <color_vertex>', VERTEX_COLOUR)
        .replace('#include <project_vertex>', VERTEX_SHOWN_FIRST);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${FRAGMENT_HEAD}\nvarying float vGain;`)
        .replace('#include <shadowmap_pars_fragment>', FOUR_TAP_SHADOWS)
        .replace('#include <map_fragment>', 'diffuseColor.rgb *= min( vGain, 2.0 ) * texture( layers, vec3( vTile, floor( vLayer + 0.5 ) ) ).rgb;')
        .replace('#include <opaque_fragment>', `${SUNLIT}\n${MIRRORED_SKY}\n#include <opaque_fragment>`);
    });
  return {
    solid: textured(new THREE.MeshLambertMaterial({ vertexColors: true })),
    paint: textured(new THREE.MeshLambertMaterial({ vertexColors: true, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -6 })),
    cutout: patched(
      new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, alphaTest: 0.45, alphaToCoverage: true }),
      'street-cutout',
      (shader) => {
        shader.uniforms.layers = { value: assets.cutouts };
        shader.vertexShader = shader.vertexShader
          .replace('#include <common>', `#include <common>\n${VERTEX_HEAD}`)
          .replace('#include <color_vertex>', VERTEX_COLOUR);
        shader.fragmentShader = shader.fragmentShader
          .replace('#include <common>', `${PLAIN_SHADOWS}\n#include <common>\n#define WIRE_LAYERS ${(layers.fences - 0.5).toFixed(1)}\n${FRAGMENT_HEAD}`)
          .replace('#include <map_fragment>', `${CUTOUT_SAMPLE}\n${TWIGS_EDGE_ON}\n  diffuseColor *= vec4( 2.0 * leaf.rgb, leaf.a );`)
          .replace('#include <alphatest_fragment>', WIRE_VEIL)
          .replace('#include <normal_fragment_begin>', NORMAL_TWO_SIDED)
          .replace('#include <opaque_fragment>', `${SUNLIT}\n#include <opaque_fragment>`);
      }
    ),
  };
}
