import * as THREE from 'three';
import { TownAssets, UV_STEPS } from './townAssets';

/**
 * Materials of a modelled town. Every solid thing shares one material: the vertex attribute
 * `surface` holds the number of its texture in an array texture, and whether it takes the colour of
 * the placed copy. That keeps a street with twenty materials to one draw call per map square.
 */
export interface TownMaterials {
  /** Walls, roofs, streets: whatever is drawn once. */
  solid: THREE.Material;
  /** The same for placed parts, which are too small for the soft shadow edges to be worth their price. */
  part: THREE.Material;
  /** Road paint and repairs, drawn over the asphalt. */
  paint: THREE.Material;
  cutout: THREE.Material;
  cutoutDepth: THREE.Material;
  /** Trees: their light and shade is painted on, so they take no shadows. */
  crown: { solid: THREE.Material; cutout: THREE.Material };
  sign: THREE.Material;
  terrain: THREE.Material;
  water: THREE.Material;
  sky: THREE.Material;
  dispose(): void;
}

/** Colour of the air near the horizon; the bottom row of the sky picture and the fog share it. */
export const SKY_HAZE = 0xbcd9ea;

const VERTEX_HEAD = /* glsl */ `
attribute vec2 surface;
varying vec2 vTile;
varying float vLayer;
`;
const VERTEX_TILE = /* glsl */ `
  vTile = uv / ${UV_STEPS.toFixed(1)};
  vLayer = surface.x;
`;
/** Replaces three's colour chunk: undoes the square root (see COLOUR_GAMMA) and tints only the parts marked for it. */
const VERTEX_COLOUR = /* glsl */ `
  vColor = vec4( color.rgb * color.rgb, 1.0 );
  #ifdef USE_INSTANCING_COLOR
    vColor.rgb *= mix( vec3( 1.0 ), instanceColor * instanceColor, surface.y );
  #endif
`;
/** One shadow sample instead of a blurred edge. */
export const PLAIN_SHADOWS = '#undef SHADOWMAP_TYPE_PCF_SOFT\n#undef SHADOWMAP_TYPE_PCF';
const NO_SHADOWS = '#undef USE_SHADOWMAP';
export const FRAGMENT_HEAD = /* glsl */ `
uniform mediump sampler2DArray layers;
varying vec2 vTile;
varying float vLayer;
`;
/** Skips the flip for back faces: a leaf is lit the same from both sides. */
export const NORMAL_TWO_SIDED = /* glsl */ `
  vec3 normal = normalize( vNormal );
  vec3 nonPerturbedNormal = normal;
`;
/** Mipmaps thin out leaves and wire; raising the opacity with the mip level keeps crowns full. */
export const CUTOUT_SAMPLE = /* glsl */ `
  vec4 leaf = texture( layers, vec3( vTile, floor( vLayer + 0.5 ) ) );
  vec2 texel = vTile * float( textureSize( layers, 0 ).x );
  vec2 dx = dFdx( texel ), dy = dFdy( texel );
  float mip = max( 0.0, 0.5 * log2( max( dot( dx, dx ), dot( dy, dy ) ) ) );
  bool wire = vLayer < WIRE_LAYERS;
  if ( ! wire ) leaf.a *= 1.0 + mip * 0.28;
`;
/** Seen from the side, a leaf picture is only a smear. The other pictures around it fill the gap. */
const LEAF_SAMPLE = CUTOUT_SAMPLE.replace(
  /bool wire[\s\S]*/,
  /* glsl */ `
  vec3 flatNormal = normalize( cross( dFdx( vViewPosition ), dFdy( vViewPosition ) ) );
  leaf.a *= ( 1.0 + mip * 0.28 ) * smoothstep( 0.08, 0.38, abs( dot( flatNormal, normalize( vViewPosition ) ) ) );
`
);
/** From a few metres on, wire is finer than a pixel: draw it as a thin veil instead of losing or thickening it. */
export const WIRE_VEIL = /* glsl */ `
  if ( wire ) {
    float finest = max( 0.0, 0.5 * log2( max( min( dot( dx, dx ), dot( dy, dy ) ), max( dot( dx, dx ), dot( dy, dy ) ) / 64.0 ) ) );
    float veil = smoothstep( 2.4, 3.8, finest );
    #ifdef ALPHA_TO_COVERAGE
      diffuseColor.a = mix( smoothstep( 0.3, 0.6, diffuseColor.a ), 0.3, veil );
      if ( diffuseColor.a < 0.02 ) discard;
    #else
      vec2 cell = mod( floor( gl_FragCoord.xy ), 2.0 );
      if ( veil > 0.5 ? cell.x + cell.y > 0.5 : diffuseColor.a < 0.45 ) discard;
      diffuseColor.a = 1.0;
    #endif
  } else {
    #include <alphatest_fragment>
  }
`;
/** Window panes mirror the sky, more so at a flat angle. */
const GLASS_SHINE = /* glsl */ `
  if ( abs( vLayer - GLASS_LAYER ) < 0.5 ) {
    vec3 toEye = normalize( vViewPosition );
    vec3 upward = normalize( ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz );
    float height = dot( reflect( - toEye, normal ), upward );
    vec3 mirrored = mix( vec3( 0.10, 0.12, 0.09 ), vec3( 0.36, 0.55, 0.78 ), smoothstep( -0.08, 0.35, height ) );
    float grazing = pow( 1.0 - saturate( dot( toEye, normal ) ), 3.0 );
    outgoingLight = mix( outgoingLight, mirrored, 0.22 + 0.6 * grazing );
  }
  #include <opaque_fragment>
`;

/** Woven sheets let the daylight through: they never get darker than this, from inside or away from the sun. */
const CLOTH_GLOW = /* glsl */ `
  if ( abs( vLayer - CLOTH_LAYER ) < 0.5 ) outgoingLight = max( outgoingLight, diffuseColor.rgb * 0.5 );
`;

/** The survey photos were taken in bright sun; this lifts the game's light to match them. */
const SUNLIT = 'outgoingLight *= 1.22;';

type Patch = (shader: THREE.WebGLProgramParametersWithUniforms) => void;

export function patched<T extends THREE.Material>(material: T, key: string, patch: Patch): T {
  material.onBeforeCompile = patch;
  material.customProgramCacheKey = () => key;
  return material;
}

export function createTownMaterials(assets: TownAssets, layerOf: (surface: string) => number, firstCutout: number): TownMaterials {
  const layerNumbers = `#define GLASS_LAYER ${layerOf('Glass').toFixed(1)}\n#define CLOTH_LAYER ${layerOf('Cloth').toFixed(1)}`;
  // The wire pictures come first among the cut-outs.
  const wireLayers = `#define WIRE_LAYERS ${(Math.max(layerOf('ChainLink'), layerOf('WeldedMesh')) - firstCutout + 0.5).toFixed(1)}`;

  const inTown = (shader: THREE.WebGLProgramParametersWithUniforms, shadows: string): void => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `${shadows}\n#include <common>\n${VERTEX_HEAD}`)
      .replace('#include <color_vertex>', VERTEX_COLOUR)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERTEX_TILE}`);
  };
  const textured = (name: string, shadows = '', options: THREE.MeshLambertMaterialParameters = {}) =>
    patched(new THREE.MeshLambertMaterial({ vertexColors: true, ...options }), name, (shader) => {
      shader.uniforms.layers = { value: assets.surfaces };
      inTown(shader, shadows);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `${shadows}\n#include <common>\n${layerNumbers}\n${FRAGMENT_HEAD}`)
        .replace('#include <map_fragment>', 'diffuseColor.rgb *= 2.0 * texture( layers, vec3( vTile, floor( vLayer + 0.5 ) ) ).rgb;')
        .replace('#include <opaque_fragment>', `${SUNLIT}\n${CLOTH_GLOW}\n${GLASS_SHINE}`);
    });
  const solid = textured('town-solid');
  const part = textured('town-solid-plain', PLAIN_SHADOWS);
  const paint = textured('town-solid', '', { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });

  const withHoles = (name: string, shadows: string, sample: string, test: string) =>
    patched(new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, alphaTest: 0.45, alphaToCoverage: true }), name, (shader) => {
      shader.uniforms.layers = { value: assets.cutouts };
      inTown(shader, shadows);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `${shadows}\n#include <common>\n${wireLayers}\n${FRAGMENT_HEAD}`)
        .replace('#include <map_fragment>', `${sample}\n  diffuseColor *= vec4( 2.0 * leaf.rgb, leaf.a );`)
        .replace('#include <alphatest_fragment>', test)
        .replace('#include <normal_fragment_begin>', NORMAL_TWO_SIDED)
        .replace('#include <opaque_fragment>', `${SUNLIT}\n#include <opaque_fragment>`);
    });
  const cutout = withHoles('town-cutout', PLAIN_SHADOWS, CUTOUT_SAMPLE, WIRE_VEIL);
  const crown = {
    solid: textured('town-crown', NO_SHADOWS),
    cutout: withHoles('town-crown-cutout', NO_SHADOWS, LEAF_SAMPLE, '#include <alphatest_fragment>'),
  };
  const cutoutDepth = patched(
    new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, alphaTest: 0.45, side: THREE.DoubleSide }),
    'town-cutout-depth',
    (shader) => {
      shader.uniforms.layers = { value: assets.cutouts };
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${VERTEX_HEAD}`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERTEX_TILE}`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${wireLayers}\n${FRAGMENT_HEAD}`)
        .replace('#include <map_fragment>', `${CUTOUT_SAMPLE}\n  diffuseColor.a *= leaf.a;`);
    }
  );

  const sign = patched(new THREE.MeshLambertMaterial({ vertexColors: true }), 'town-sign', (shader) => {
    shader.uniforms.lettering = { value: assets.signs };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${VERTEX_HEAD}`)
      .replace('#include <color_vertex>', VERTEX_COLOUR)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERTEX_TILE}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D lettering;\nvarying vec2 vTile;')
      .replace('#include <map_fragment>', 'diffuseColor.rgb *= texture2D( lettering, vTile ).rgb;')
      .replace('#include <opaque_fragment>', `${SUNLIT}\n#include <opaque_fragment>`);
  });

  const terrain = patched(
    // Pushed back a little, because streets lie only centimetres above the ground.
    new THREE.MeshLambertMaterial({ map: assets.ground, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 12 }),
    'town-terrain',
    (shader) => {
      shader.uniforms.layers = { value: assets.surfaces };
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec2 vPlace;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vPlace = position.xz;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform mediump sampler2DArray layers;\nvarying vec2 vPlace;')
        .replace(
          '#include <map_fragment>',
          /* glsl */ `
          #include <map_fragment>
          // Grass close up, bare soil where the survey shows it; a second, larger repeat hides the tiling.
          float soil = smoothstep( 0.0, 0.05, diffuseColor.r - diffuseColor.g );
          vec3 near = mix( texture( layers, vec3( vPlace / 2.6, ${layerOf('Grass').toFixed(1)} ) ).rgb,
                           texture( layers, vec3( vPlace / 3.0, ${layerOf('Soil').toFixed(1)} ) ).rgb, soil );
          vec3 wide = texture( layers, vec3( vPlace.yx / 23.0, ${layerOf('Grass').toFixed(1)} ) ).rgb;
          diffuseColor.rgb *= 4.0 * near * mix( vec3( 0.5 ), wide, 0.3 );
          `
        )
        .replace('#include <opaque_fragment>', `${SUNLIT}\n#include <opaque_fragment>`);
    }
  );

  const water = patched(
    new THREE.MeshLambertMaterial({ vertexColors: true }),
    'town-water',
    (shader) => {
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vPlace;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vPlace = ( modelMatrix * vec4( position, 1.0 ) ).xyz;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vPlace;')
        .replace(
          '#include <opaque_fragment>',
          /* glsl */ `
          vec3 toEye = normalize( cameraPosition - vPlace );
          float ripple = sin( vPlace.x * 0.9 + sin( vPlace.z * 0.35 ) * 2.0 ) * sin( vPlace.z * 1.3 + sin( vPlace.x * 0.21 ) * 3.0 );
          float grazing = pow( 1.0 - saturate( toEye.y ), 2.5 );
          outgoingLight = mix( outgoingLight, vec3( 0.30, 0.47, 0.62 ), saturate( grazing * ( 0.8 + 0.12 * ripple ) ) );
          #include <opaque_fragment>
          `
        );
    }
  );

  const sky = new THREE.ShaderMaterial({
    uniforms: { clouds: { value: assets.sky }, haze: { value: new THREE.Color(SKY_HAZE) } },
    // Centred on the camera and at the far end of the depth range, so it fills only what is still empty.
    vertexShader: /* glsl */ `
      varying vec3 vRay;
      void main() {
        vRay = position;
        gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1.0 );
        gl_Position.z = gl_Position.w * 0.999999;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D clouds;
      uniform vec3 haze;
      varying vec3 vRay;
      void main() {
        vec3 ray = normalize( vRay );
        float height = asin( clamp( ray.y, -1.0, 1.0 ) ) / 1.5707963;
        float turn = atan( ray.z, ray.x ) / 6.2831853;
        gl_FragColor = vec4( height > 0.0 ? texture2D( clouds, vec2( turn, 1.0 - height ) ).rgb : haze, 1.0 );
        #include <colorspace_fragment>
      }
    `,
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
  });

  const all = { solid, part, paint, cutout, cutoutDepth, sign, terrain, water, sky };
  return {
    ...all,
    crown,
    dispose() {
      for (const material of [...Object.values(all), ...Object.values(crown)]) material.dispose();
    },
  };
}
