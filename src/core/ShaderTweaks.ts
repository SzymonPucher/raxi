import * as THREE from 'three';

let applied = false;

/**
 * Pixel-cost tweaks to three.js' built-in shader chunks that do not change the rendered image.
 *
 * Directional shadow lookups: PCF-soft shadows take 16 shadow-map fetches per pixel, and they
 * were evaluated even for surfaces facing away from the sun. Every built-in lighting model used
 * here (Lambert, Phong) multiplies the direct light by `saturate(dot(geometryNormal, L))`, so for
 * those pixels the shadow term is multiplied by zero anyway. Skipping the lookup there is
 * bit-for-bit identical and saves the fetches on every sun-averted wall, roof slope and car side.
 */
export function applyShaderTweaks(): void {
  if (applied) return;
  applied = true;

  const chunk = THREE.ShaderChunk.lights_fragment_begin;
  const from = 'directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ]';
  const to =
    'directLight.color *= ( directLight.visible && receiveShadow && dot( geometryNormal, directLight.direction ) > 0.0 ) ? getShadow( directionalShadowMap[ i ]';
  if (chunk.includes(from)) {
    THREE.ShaderChunk.lights_fragment_begin = chunk.replace(from, to);
  } else {
    console.warn('[Raxi] ShaderTweaks: three.js lights_fragment_begin changed; shadow skip not applied');
  }
}
