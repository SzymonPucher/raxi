import * as THREE from 'three';

/** Cheap value noise for flames, dust and fog inside the shaders below. */
const NOISE = /* glsl */ `
float hash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
    mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}
float fbm(vec2 p) {
  return 0.55 * noise(p) + 0.3 * noise(p * 2.1 + 7.3) + 0.15 * noise(p * 4.3 + 1.7);
}`;

/**
 * For light on the ground: draws a point where it is, but as if it were some metres closer to the camera.
 * The drawn roads lie a little above the ground and would swallow it here and there.
 */
const NEARER = /* glsl */ `
vec4 nearer(vec4 eye, float metres) {
  return vec4(eye.xyz * max(0.1, 1.0 - metres / length(eye.xyz)), 1.0);
}`;

const plainVertex = (metresNearer: number) => /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * nearer(modelViewMatrix * vec4(position, 1.0), ${metresNearer.toFixed(2)});
}`;

/**
 * Material for light, fire and dust. `fragment` defines `vec4 shade()`, which returns a colour and
 * how much of it there is. `glow` says how it goes onto the picture: 0 covers what is behind it
 * like paint, 1 only adds light. In between it shows on bright asphalt as well as in the shade.
 */
export function effectMaterial<U extends Record<string, THREE.IUniform>>(options: {
  vertex?: string;
  fragment: string;
  uniforms: U;
  glow: number;
  side?: THREE.Side;
  /** Lies on the ground: see `nearer` above */
  onGround?: boolean;
}): THREE.ShaderMaterial & { uniforms: U } {
  return new THREE.ShaderMaterial({
    vertexShader: NEARER + (options.vertex ?? plainVertex(options.onGround ? 0.5 : 0)),
    fragmentShader: /* glsl */ `
${NOISE}
${options.fragment}
void main() {
  vec4 c = shade();
  if (c.a < 0.004) discard;
  gl_FragColor = vec4(c.rgb, 1.0);
  #include <colorspace_fragment>
  float a = min(c.a, 1.0);
  gl_FragColor = vec4(gl_FragColor.rgb * a, a * ${(1 - options.glow).toFixed(2)});
}`,
    uniforms: options.uniforms,
    transparent: true,
    premultipliedAlpha: true,
    depthWrite: false,
    side: options.side ?? THREE.FrontSide,
  }) as THREE.ShaderMaterial & { uniforms: U };
}
