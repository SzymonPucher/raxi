/**
 * Shared look of blood. `bloodied` covers a colour with it: `amount` is 1 in the middle of a stain and 0
 * at its rim, and `at` is a place on the surface in metres, which gives the stain its ragged edge.
 */
export const BLOOD_GLSL = /* glsl */ `
float bloodHash(vec3 p) {
  p = fract(p * vec3(0.1031, 0.1030, 0.0973));
  p += dot(p, p.yxz + 33.33);
  return fract((p.x + p.y) * p.z);
}
float bloodNoise(vec3 p) {
  vec3 cell = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(
      mix(bloodHash(cell), bloodHash(cell + vec3(1.0, 0.0, 0.0)), f.x),
      mix(bloodHash(cell + vec3(0.0, 1.0, 0.0)), bloodHash(cell + vec3(1.0, 1.0, 0.0)), f.x),
      f.y),
    mix(
      mix(bloodHash(cell + vec3(0.0, 0.0, 1.0)), bloodHash(cell + vec3(1.0, 0.0, 1.0)), f.x),
      mix(bloodHash(cell + vec3(0.0, 1.0, 1.0)), bloodHash(cell + vec3(1.0, 1.0, 1.0)), f.x),
      f.y),
    f.z);
}
vec3 bloodied(vec3 base, float amount, vec3 at) {
  float grain = bloodNoise(at * 24.0) * 0.62 + bloodNoise(at * 67.0) * 0.38;
  float cover = smoothstep(0.34, 0.5, amount + (grain - 0.5) * 0.9);
  vec3 blood = mix(vec3(0.075, 0.0015, 0.002), vec3(0.23, 0.006, 0.006), grain);
  return mix(base, blood, cover * 0.96);
}
`;
