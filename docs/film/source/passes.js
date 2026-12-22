import { head } from './glsl.js'

const full = `${head}
out vec2 uv;
void main() {
  uv = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0;
  gl_Position = vec4(uv * 2.0 - 1.0, 0.0, 1.0);
}`

export const add = {
  vertex: full,
  fragment: `${head}
uniform sampler2D images[4];
uniform vec4 gains;
out vec4 ink;
void main() {
  ivec2 at = ivec2(gl_FragCoord.xy);
  ink = texelFetch(images[0], at, 0) * gains.x + texelFetch(images[1], at, 0) * gains.y + texelFetch(images[2], at, 0) * gains.z + texelFetch(images[3], at, 0) * gains.w;
}`,
}

export const down = {
  vertex: full,
  fragment: `${head}
uniform sampler2D images[1];
in vec2 uv;
out vec4 ink;
void main() {
  vec2 p = 1.0 / vec2(textureSize(images[0], 0));
  vec3 s = texture(images[0], uv).rgb * 4.0;
  s += texture(images[0], uv + p).rgb + texture(images[0], uv - p).rgb;
  s += texture(images[0], uv + p * vec2(1.0, -1.0)).rgb + texture(images[0], uv + p * vec2(-1.0, 1.0)).rgb;
  ink = vec4(s * 0.125, 1.0);
}`,
}

export const up = {
  vertex: full,
  fragment: `${head}
uniform sampler2D images[1];
uniform vec4 gains;
in vec2 uv;
out vec4 ink;
void main() {
  vec2 p = 0.5 / vec2(textureSize(images[0], 0));
  vec3 s = texture(images[0], uv + p).rgb + texture(images[0], uv - p).rgb;
  s += texture(images[0], uv + p * vec2(1.0, -1.0)).rgb + texture(images[0], uv + p * vec2(-1.0, 1.0)).rgb;
  ink = vec4(s * gains.x * 0.25, 0.0);
}`,
}

export const print = {
  vertex: full,
  fragment: `${head}
uniform sampler2D images[2];
uniform vec4 gains;
in vec2 uv;
out vec4 ink;
float grain(vec2 p, float k) {
  uvec2 q = uvec2(p) * uvec2(1597334677u, 3812015801u) + uint(k) * 2798796415u;
  uint n = (q.x ^ q.y) * 1597334677u;
  n ^= n >> 15;
  n *= 2246822519u;
  n ^= n >> 13;
  return float(n) * (1.0 / 4294967295.0);
}
vec3 shoulder(vec3 x) {
  float peak = max(max(x.r, x.g), max(x.b, 1e-6));
  float held = min(peak, 0.7) + 0.3 * tanh(clamp((peak - 0.7) / 0.3, 0.0, 9.0));
  vec3 tone = x * held / peak;
  return mix(tone, vec3(held), 0.92 * (1.0 - exp(-0.16 * max(peak - 0.9, 0.0))));
}
vec3 display(vec3 x) { return mix(x * 12.92, 1.055 * pow(max(x, 0.0031308), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, x)); }
void main() {
  vec3 color = (texelFetch(images[0], ivec2(gl_FragCoord.xy), 0).rgb + texture(images[1], uv).rgb * gains.x);
  color = display(shoulder(color));
  float n = grain(gl_FragCoord.xy, gains.y) + grain(gl_FragCoord.yx + 71.0, gains.y + 9.0) - 1.0;
  ink = vec4(color + n * gains.z, 1.0);
}`,
}
